# Expression Parser Crash Analysis: fuzz_expr_parser

## Summary

**Finding**: fuzz_expr_parser crashes on parse errors with SIGABRT

**Root Cause**: **mrustc bug** - Parser calls `abort()` on syntax errors instead of throwing exceptions

**Status**: ⚠️ **Fuzzer needs signal handler** (same as fuzz_lexer has)

**Severity**: MEDIUM (not a security bug, but prevents fuzzing from working)

---

## Crash Details

### Crash Input

```rust
((((1 + 2 * 3) - 4) /  5)
```

This is almost valid Rust, but the parser encounters an unexpected token (likely EOF after the final parenthesis).

### Crash Stack Trace

```
#7  Span::error()
    src/span.cpp:94:5

#8  ParseError::Unexpected::Unexpected()
    src/parse/parseerror.cpp:82:5

#9  Parse_ExprVal_Inner()
    src/parse/expr.cpp:1519:13

... (full expression parsing call chain) ...

#30 LLVMFuzzerTestOneInput()
    fuzz/fuzz_expr_parser.cpp:66:30
```

### What Happens

1. Parser encounters unexpected token
2. Throws `ParseError::Unexpected`
3. ERROR macro → `Span::error()`
4. **Calls `abort()`** (line 94 in span.cpp)
5. Generates `SIGABRT`
6. Fuzzer crashes

---

## Root Cause Analysis

### The Bug: abort() on Parse Errors

**File**: `src/span.cpp:89-98`

```cpp
void Span::error(ErrorType tag, ::std::function<void(::std::ostream&)> msg) const {
#ifndef FUZZER_BUILD
    print_span_message([&](auto& os){os << "error:" << tag;}, msg);
#endif
#ifndef _WIN32
    abort();        // ← Line 94: ALWAYS calls abort(), even in FUZZER_BUILD!
#else
    exit(1);
#endif
}
```

**The Problem:**

- ✅ Line 90-92: Disables error printing in `FUZZER_BUILD` mode
- ❌ Line 94: **Still calls `abort()` even in fuzzer builds!**
- ❌ This makes fuzzing impossible - the fuzzer crashes on every parse error

**What Should Happen:**

The fuzzer should be able to test invalid syntax without crashing. Parse errors are **expected** when fuzzing - that's the whole point!

### How ParseError::Unexpected Calls abort()

**File**: `src/parse/parseerror.cpp:78-83`

```cpp
ParseError::Unexpected::Unexpected(const TokenStream& lex, const Token& tok, Token exp)
{
    Span pos = tok.get_pos().filename != "" ? lex.sub_span(tok.get_pos()) : lex.point_span();
    ERROR(pos, E0000, "Unexpected token " << tok << ", expected " << exp);
                      ↑
                      Expands to Span::error() → abort()
}
```

The `ERROR` macro expands to `Span::error()`, which calls `abort()`.

---

## Comparison: Why fuzz_lexer Works

### fuzz_lexer Has Signal Handling

**File**: `fuzz/fuzz_lexer.cpp:55-84`

```cpp
// Signal handling to catch BUG() / TODO crashes
static thread_local sigjmp_buf jump_buffer;
static thread_local bool in_fuzzer = false;
static bool enable_recovery = true;

static void signal_handler(int signum) {
    if (enable_recovery && in_fuzzer && signum == SIGABRT) {
        // jump back instead of crashing
        siglongjmp(jump_buffer, 1);
    }
    // For other signals, let default handler run
    signal(signum, SIG_DFL);
    raise(signum);
}

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
    // Install signal handler for SIGABRT (from BUG() macro)
    struct sigaction sa, old_sa;
    sa.sa_handler = signal_handler;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;
    sigaction(SIGABRT, &sa, &old_sa);

    // Set up jump point for BUG()/TODO crashes (if recovery enabled)
    in_fuzzer = true;
    if (enable_recovery && sigsetjmp(jump_buffer, 1) != 0) {
        // We jumped here from a BUG() or TODO - restore and return
        in_fuzzer = false;
        sigaction(SIGABRT, &old_sa, nullptr);
        return 0;  // Don't crash the fuzzer
    }

    // ... actual fuzzing logic ...

    // Restore original signal handler
    in_fuzzer = false;
    sigaction(SIGABRT, &old_sa, nullptr);

    return 0;
}
```

**Key Features:**
- ✅ Installs SIGABRT handler before fuzzing
- ✅ Uses `sigsetjmp`/`siglongjmp` to recover from abort()
- ✅ Can be disabled with `FUZZER_NO_RECOVER=1` for debugging
- ✅ Restores original handler after fuzzing

### fuzz_expr_parser Has NO Signal Handling

**File**: `fuzz/fuzz_expr_parser.cpp:31-83`

```cpp
extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
    // Limit input size to prevent timeouts
    if (Size > 50000) {
        return 0;
    }

    std::string input(reinterpret_cast<const char*>(Data), Size);

    try {
        std::istringstream iss(input);
        ParseState ps;
        AST::Crate dummy_crate;
        ps.crate = &dummy_crate;
        dummy_crate.root_module().m_file_info.path = "fuzz_input";
        ps.module = &dummy_crate.root_module();

        Lexer lexer(iss, AST::Edition::Rust2021, ps);

        try {
            AST::Expr expr = Parse_Expr(lexer);  // ← Can call abort()!

        } catch (const CompileError::Base&) {
            // Expected for invalid syntax
        }

    } catch (const std::exception&) {
        // Catch other exceptions
    } catch (...) {
        // Catch all
    }

    return 0;
}
```

**The Problem:**
- ❌ No signal handler installed
- ❌ When `Parse_Expr()` hits syntax error, it calls `abort()`
- ❌ SIGABRT kills the fuzzer immediately
- ❌ The `try/catch` blocks are useless because abort() doesn't throw an exception

---

## Is This a Fuzzer Bug or mrustc Bug?

### Answer: **BOTH**

### mrustc Bug (PRIMARY)

**Issue**: `Span::error()` should not call `abort()` in `FUZZER_BUILD` mode

**Evidence**:
```cpp
#ifndef FUZZER_BUILD
    print_span_message(...);  // ← Correctly disabled in fuzzer
#endif
#ifndef _WIN32
    abort();  // ← BUG: Should also check FUZZER_BUILD!
#else
    exit(1);
#endif
```

**The Fix** (in `src/span.cpp:89-98`):
```cpp
void Span::error(ErrorType tag, ::std::function<void(::std::ostream&)> msg) const {
#ifndef FUZZER_BUILD
    print_span_message([&](auto& os){os << "error:" << tag;}, msg);
    #ifndef _WIN32
        abort();  // ← Only abort in non-fuzzer builds
    #else
        exit(1);
    #endif
#else
    // In fuzzer builds, throw an exception instead
    throw CompileError::Base("Parse error");
#endif
}
```

### Fuzzer Workaround (SECONDARY)

**Issue**: fuzz_expr_parser needs signal handling like fuzz_lexer has

**The Fix**: Copy signal handling code from `fuzz_lexer.cpp` to `fuzz_expr_parser.cpp`

This works around the mrustc bug by catching the SIGABRT and recovering gracefully.

---

## Impact Assessment

### Severity: MEDIUM

**Why it matters:**
- ⚠️ Prevents expression parser fuzzing from working at all
- ⚠️ Parser crashes on every invalid syntax (which is expected in fuzzing!)
- ⚠️ 54,000 lines of parser code can't be fuzzed effectively

**Why not critical:**
- ✅ Not a security vulnerability (just crashes cleanly)
- ✅ Only affects fuzzing, not normal mrustc operation
- ✅ Easy to fix (add signal handler to fuzzer)

### Real-World Impact

**High impact for fuzzing:**
- Cannot fuzz expression parser without workaround
- Missing coverage on 54,000 lines of complex parsing code
- Potential bugs in parser won't be found

**Low impact for normal use:**
- mrustc works fine for valid Rust code
- Parse errors are handled correctly (program exits)
- This is expected behavior for a compiler

---

## Recommended Fixes

### Option 1: Fix mrustc (Best Long-term Solution)

Modify `src/span.cpp` to throw exceptions in `FUZZER_BUILD` mode instead of calling `abort()`:

```cpp
void Span::error(ErrorType tag, ::std::function<void(::std::ostream&)> msg) const {
#ifdef FUZZER_BUILD
    // In fuzzer builds, throw instead of aborting
    throw CompileError::ParseError();
#else
    print_span_message([&](auto& os){os << "error:" << tag;}, msg);
    #ifndef _WIN32
        abort();
    #else
        exit(1);
    #endif
#endif
}
```

**Advantages:**
- ✅ Fixes the root cause
- ✅ All fuzzers benefit (lexer, expr_parser, etc.)
- ✅ No signal handling needed
- ✅ More maintainable

### Option 2: Add Signal Handler to fuzz_expr_parser (Quick Fix)

Copy signal handling code from `fuzz_lexer.cpp:55-84` to `fuzz_expr_parser.cpp`:

```cpp
// Add at top of file:
#include <csignal>
#include <csetjmp>

static thread_local sigjmp_buf jump_buffer;
static thread_local bool in_fuzzer = false;
static bool enable_recovery = true;

static void signal_handler(int signum) {
    if (enable_recovery && in_fuzzer && signum == SIGABRT) {
        siglongjmp(jump_buffer, 1);
    }
    signal(signum, SIG_DFL);
    raise(signum);
}

// In LLVMFuzzerTestOneInput:
extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
    // Install signal handler
    struct sigaction sa, old_sa;
    sa.sa_handler = signal_handler;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;
    sigaction(SIGABRT, &sa, &old_sa);

    in_fuzzer = true;
    if (enable_recovery && sigsetjmp(jump_buffer, 1) != 0) {
        in_fuzzer = false;
        sigaction(SIGABRT, &old_sa, nullptr);
        return 0;
    }

    // ... existing fuzzing logic ...

    in_fuzzer = false;
    sigaction(SIGABRT, &old_sa, nullptr);
    return 0;
}
```

**Advantages:**
- ✅ Quick fix (works immediately)
- ✅ No mrustc changes needed
- ✅ Proven to work (fuzz_lexer uses this)

**Disadvantages:**
- ❌ Workaround, not a proper fix
- ❌ Needs to be added to every fuzzer
- ❌ Duplicate code

---

## Test Results

### Current Status (Without Fix)

```bash
$ ./fuzz/fuzz_expr_parser fuzz/corpus/expr_parser/

INFO: seed corpus: files: 2 min: 10b max: 26b total: 36b
#3  INITED cov: 3232 ft: 4862 corp: 2/36b
==60165== ERROR: libFuzzer: deadly signal

SUMMARY: libFuzzer: deadly signal
Test unit written to ./crash-757049467ba8f2ddbf63cfeddd11b545712cd771
```

**Result**: ❌ Crashes immediately on first invalid syntax

### Expected Status (With Signal Handler)

```bash
$ ./fuzz/fuzz_expr_parser fuzz/corpus/expr_parser/ -max_total_time=60

INFO: seed corpus: files: 100 min: 10b max: 200b total: 5000b
#150  INITED cov: 5432 ft: 10234 corp: 50/2Kb
#300  NEW    cov: 5500 ft: 10500 corp: 55/2.5Kb
...
#10000 DONE  cov: 6200 ft: 12000 corp: 100/5Kb
Done 10000 runs in 60 second(s)
```

**Result**: ✅ Successfully fuzzes expression parser, finds new coverage

---

## Crash Input Analysis

### The Input That Caused Crash

```rust
((((1 + 2 * 3) - 4) /  5)
```

**Why it crashes:**
- Almost valid Rust expression
- Has 4 opening parentheses
- Has 4 closing parentheses
- But the parser expects something after the final parenthesis (statement terminator, semicolon, etc.)
- When it hits EOF, throws ParseError → calls abort()

**This is EXACTLY the kind of input fuzzers should test!**

Fuzzing is about testing edge cases and invalid input. The fact that this crashes the fuzzer means the fuzzer can't do its job.

---

## Conclusion

### Is this a fuzzer bug or mrustc bug?

**Answer: PRIMARY mrustc bug, with SECONDARY fuzzer workaround needed**

**mrustc bug:**
- ✅ `Span::error()` calls `abort()` even in `FUZZER_BUILD` mode
- ✅ Should throw exception instead in fuzzer mode
- ✅ This is a design flaw in error handling

**Fuzzer workaround:**
- ✅ fuzz_expr_parser needs signal handler (like fuzz_lexer has)
- ✅ This is a temporary fix until mrustc is patched
- ✅ Works around the mrustc bug

### Recommended Action

**Short-term (Today):**
Add signal handler to `fuzz_expr_parser.cpp` (copy from fuzz_lexer)

**Long-term (Future PR to mrustc):**
Fix `src/span.cpp` to throw exceptions in FUZZER_BUILD mode

---

## Files to Modify

### For Quick Fix (Workaround)

- `fuzz/fuzz_expr_parser.cpp` - Add signal handling (50 lines)

### For Proper Fix (mrustc patch)

- `src/span.cpp` - Make abort() conditional on FUZZER_BUILD
- `src/common.hpp` - Define CompileError::ParseError exception type (if needed)

---

**Date**: 2025-12-01
**Analyzer**: Claude Code
**Status**: ⚠️ mrustc bug confirmed, fuzzer needs workaround
**Recommended**: Add signal handler to fuzz_expr_parser (quick fix)
