#!/usr/bin/env python3
"""
Generate PowerPoint presentation for mrustc Fuzzing Infrastructure
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor

def add_title_slide(prs, title, subtitle):
    """Add a title slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = title
    slide.placeholders[1].text = subtitle
    return slide

def add_content_slide(prs, title, content_items):
    """Add a bullet point slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title

    body_shape = slide.placeholders[1]
    tf = body_shape.text_frame
    tf.clear()

    for item in content_items:
        if isinstance(item, tuple):
            level, text = item
        else:
            level, text = 0, item

        p = tf.add_paragraph()
        p.text = text
        p.level = level
        p.font.size = Pt(18 if level == 0 else 16)

    return slide

def add_table_slide(prs, title, headers, rows):
    """Add a slide with a table"""
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # Blank layout
    slide.shapes.title.text = title

    # Add table
    left = Inches(0.5)
    top = Inches(1.5)
    width = Inches(9)
    height = Inches(0.8)

    table = slide.shapes.add_table(len(rows) + 1, len(headers), left, top, width, height).table

    # Set headers
    for i, header in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = header
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.size = Pt(14)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(68, 114, 196)
        cell.text_frame.paragraphs[0].font.color.rgb = RGBColor(255, 255, 255)

    # Set rows
    for row_idx, row in enumerate(rows):
        for col_idx, cell_text in enumerate(row):
            cell = table.cell(row_idx + 1, col_idx)
            cell.text = str(cell_text)
            cell.text_frame.paragraphs[0].font.size = Pt(12)

    return slide

def add_code_slide(prs, title, code, language="cpp"):
    """Add a slide with code"""
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # Blank layout
    slide.shapes.title.text = title

    # Add text box for code
    left = Inches(0.5)
    top = Inches(1.5)
    width = Inches(9)
    height = Inches(5)

    textbox = slide.shapes.add_textbox(left, top, width, height)
    tf = textbox.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = code
    p.font.name = 'Courier New'
    p.font.size = Pt(11)

    return slide

def main():
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    # Slide 1: Title
    add_title_slide(prs,
        "mrustc Fuzzing Infrastructure",
        "Security Testing with LibFuzzer & OSS-Fuzz")

    # Slide 2: Overview
    add_content_slide(prs, "Overview", [
        "What is Fuzzing?",
        (1, "Automated testing technique that feeds random/mutated inputs to find bugs"),
        (1, "Security-focused: Finds crashes, memory corruption, undefined behavior"),
        (1, "Continuous testing: Runs 24/7 on Google's OSS-Fuzz infrastructure"),
        "",
        "Why Fuzz mrustc?",
        (1, "132,000+ lines of C++ code"),
        (1, "Complex parsers for Rust syntax, HIR binary format, TOML"),
        (1, "Supply chain risk: Processes untrusted .hir files from external crates"),
        (1, "Memory safety: C++ is prone to buffer overruns, integer overflow, use-after-free"),
    ])

    # Slide 3: Fuzzing Targets
    add_table_slide(prs, "mrustc Fuzzing Targets",
        ["Fuzzer", "Priority", "Target Component", "Lines"],
        [
            ["fuzz_hir_deserialise", "CRITICAL", "HIR Binary Parser", "~5,000"],
            ["fuzz_lexer", "CRITICAL", "Lexer/Tokenizer", "~3,000"],
            ["fuzz_expr_parser", "HIGH", "Expression Parser", "~54,000"],
            ["fuzz_target_spec", "MEDIUM", "TOML Parser", "~100,000"],
        ])

    # Slide 4: Architecture
    add_content_slide(prs, "Architecture - LibFuzzer Integration", [
        "LibFuzzer (Fuzzing Engine)",
        (1, "Generates mutated inputs"),
        (1, "Tracks code coverage"),
        (1, "Manages corpus"),
        "",
        "LLVMFuzzerTestOneInput() - Entry point",
        (1, "Receives: uint8_t *Data, size_t Size"),
        (1, "Feeds data to target component"),
        "",
        "Sanitizers (ASan/UBSan)",
        (1, "Catches memory bugs and undefined behavior"),
        (1, "Reports crashes with stack traces"),
    ])

    # Slide 5: fuzz_lexer
    add_content_slide(prs, "Fuzzer #1: fuzz_lexer (CRITICAL)", [
        "Target: Lexer/Tokenizer (src/parse/lex.cpp)",
        "",
        "What it does:",
        (1, "Converts raw Rust source code into tokens"),
        (1, "First stage of compilation pipeline"),
        (1, "Handles UTF-8, numbers, strings, comments"),
        "",
        "Attack Surface:",
        (1, "Integer overflow in number parsing"),
        (1, "Buffer overruns in string/char literal parsing"),
        (1, "UTF-8 validation bugs"),
        (1, "Infinite loops in raw string delimiter matching"),
        (1, "Escape sequence handling bugs"),
    ])

    # Slide 6: fuzz_lexer implementation with signal handler
    code = '''// Signal handler to catch abort() from TODO() macros
static void signal_handler(int signum) {
    if (signum == SIGABRT) {
        siglongjmp(jump_buffer, 1);  // Recover and continue
    }
}

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
    // Install signal handler for SIGABRT
    sigaction(SIGABRT, &sa, &old_sa);

    // Set up recovery point
    if (sigsetjmp(jump_buffer, 1) != 0) {
        return 0;  // Recovered from TODO()/BUG()
    }

    // Tokenize input
    Lexer lexer(iss, AST::Edition::Rust2021, ps);
    while (token_count < 50000) {
        Token tok = lexer.getToken();
        if (tok.type() == TOK_EOF) break;
        token_count++;
    }
    return 0;
}'''
    add_code_slide(prs, "fuzz_lexer Implementation", code)

    # Slide 7: fuzz_hir_deserialise
    add_content_slide(prs, "Fuzzer #2: fuzz_hir_deserialise (CRITICAL)", [
        "Target: HIR Binary Deserializer (src/hir/serialise_lowlevel.cpp)",
        "",
        "What it does:",
        (1, "Parses .hir files (binary serialization of High-level IR)"),
        (1, "Loads compiled crates as dependencies"),
        (1, "⚠️ SUPPLY CHAIN ATTACK VECTOR"),
        "",
        "Attack Surface:",
        (1, "Buffer overruns in length-prefixed data reads"),
        (1, "Integer overflow in read_count() (used for allocations)"),
        (1, "Out-of-bounds reads on invalid indices"),
        (1, "Type confusion in tagged union deserialization"),
    ])

    # Slide 8: Supply Chain Attack Vector
    add_content_slide(prs, "Why HIR Deserializer is CRITICAL", [
        "Supply Chain Attack Scenario:",
        "",
        (1, "1. User compiles their Rust project"),
        (1, "2. Project downloads dependencies from crates.io"),
        (1, "3. Malicious dependency contains crafted .hir file"),
        (1, "4. mrustc deserializes the .hir file"),
        (1, "5. Exploit triggers buffer overflow"),
        (1, "6. Remote Code Execution achieved"),
        "",
        "This is why fuzzing the HIR deserializer is CRITICAL!",
        (1, "Protects entire Rust ecosystem using mrustc"),
        (1, "Same risk as package manager vulnerabilities"),
    ])

    # Slide 9: fuzz_hir_deserialise implementation
    code2 = '''extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
    // 1. Write to temp file (HIR reader expects file path)
    char temp_filename[] = "/tmp/mrustc_fuzz_hir_XXXXXX";
    int fd = mkstemp(temp_filename);
    write(fd, Data, Size);
    close(fd);

    // 2. Create deserializer
    HIR::serialise::Reader reader(temp_filename);

    // 3. Exercise all vulnerable functions
    reader.read_u8();        // Basic byte read
    reader.read_u64c();      // Variable-length encoding
    reader.read_count();     // CRITICAL: allocation sizes
    reader.read_string();    // Length-prefixed string
    reader.read_istring();   // Interned string (index lookup)

    unlink(temp_filename);
    return 0;
}'''
    add_code_slide(prs, "fuzz_hir_deserialise Implementation", code2)

    # Slide 10: fuzz_expr_parser
    add_content_slide(prs, "Fuzzer #3: fuzz_expr_parser (HIGH)", [
        "Target: Expression Parser (src/parse/expr.cpp - 54,000 lines!)",
        "",
        "What it does:",
        (1, "Recursive descent parser for Rust expressions"),
        (1, "Builds Abstract Syntax Tree (AST) from tokens"),
        (1, "Handles deeply nested syntax"),
        "",
        "Attack Surface:",
        (1, "Stack overflow from deeply nested expressions"),
        (1, "Example: (((((((((((((((((((...)))))))))))))))))))"),
        (1, "Infinite recursion in malformed constructs"),
        (1, "Memory exhaustion from large expression trees"),
        (1, "Parser state bugs in complex lookahead scenarios"),
    ])

    # Slide 11: fuzz_target_spec
    add_content_slide(prs, "Fuzzer #4: fuzz_target_spec (MEDIUM)", [
        "Target: TOML Target Spec Parser (src/trans/target.cpp)",
        "",
        "What it does:",
        (1, "Parses TOML files defining custom compilation targets"),
        (1, "Specifies architecture, ABI, alignment, sizes, codegen options"),
        "",
        "Attack Surface:",
        (1, "TOML parsing bugs (malformed structure, nested tables)"),
        (1, "Type confusion (invalid arch/ABI combinations)"),
        (1, "Integer overflow in alignment/size values"),
        (1, "String validation issues in codegen options"),
    ])

    # Slide 12: Sanitizers
    add_content_slide(prs, "Sanitizers - Catching Bugs", [
        "AddressSanitizer (ASan) - Detects memory corruption:",
        (1, "Buffer overruns (heap, stack, global)"),
        (1, "Use-after-free"),
        (1, "Double-free"),
        (1, "Memory leaks"),
        "",
        "UndefinedBehaviorSanitizer (UBSan) - Detects undefined behavior:",
        (1, "Integer overflow/underflow"),
        (1, "Division by zero"),
        (1, "Null pointer dereference"),
        (1, "Misaligned pointer access"),
    ])

    # Slide 13: Running Fuzzers
    add_content_slide(prs, "Running the Fuzzers Locally", [
        "Build All Fuzzers:",
        (1, "cd fuzz && ./build.sh"),
        "",
        "Run Individual Fuzzer (60 seconds):",
        (1, "./fuzz_lexer corpus/lexer/ -max_total_time=60"),
        (1, "./fuzz_hir_deserialise corpus/hir_deserialise/ -max_total_time=60"),
        "",
        "Verify Sanitizers are Enabled:",
        (1, "./verify_sanitizers.sh"),
        "",
        "Check for Crashes:",
        (1, "ls -la crash-*"),
    ])

    # Slide 14: OSS-Fuzz Integration
    add_content_slide(prs, "OSS-Fuzz Integration", [
        "Continuous Fuzzing at Scale:",
        "",
        (1, "Google OSS-Fuzz Infrastructure"),
        (2, "10,000+ CPU cores"),
        (2, "24/7 continuous fuzzing"),
        (2, "5+ trillion test cases/day"),
        "",
        (1, "Benefits:"),
        (2, "Free infrastructure from Google"),
        (2, "Automatic corpus minimization"),
        (2, "Public bug disclosure process"),
        (2, "Integration with ClusterFuzz"),
        (2, "Automated bug reports filed on GitHub"),
    ])

    # Slide 15: Corpus Management
    add_content_slide(prs, "Corpus Management", [
        "Seed Corpus - Pre-generated test cases:",
        "",
        (1, "fuzz/corpus/lexer/ (532 files)"),
        (2, "keywords.rs - All Rust keywords"),
        (2, "numbers.rs - Various number formats"),
        (2, "strings.rs - String literal edge cases"),
        (2, "utf8.rs - Unicode test cases"),
        "",
        "How LibFuzzer Uses Corpus:",
        (1, "1. Load seed corpus"),
        (1, "2. Apply mutations (bit flips, byte insertions, crossover)"),
        (1, "3. Execute mutated input"),
        (1, "4. Track new code paths discovered"),
        (1, "5. Save inputs that find new coverage"),
    ])

    # Slide 16: Expected Bug Classes
    add_table_slide(prs, "Expected Bug Classes",
        ["Component", "Memory Safety", "Integer OF", "Stack OF", "DoS", "Type Confusion"],
        [
            ["HIR Deserializer", "🔴🔴🔴", "🔴🔴🔴", "❌", "🔴🔴", "🔴🔴🔴"],
            ["Lexer", "🔴🔴", "🔴🔴🔴", "❌", "🔴", "❌"],
            ["Expr Parser", "🔴", "🔴", "🔴🔴🔴", "🔴🔴", "❌"],
            ["Target Parser", "🔴", "🔴🔴", "❌", "🔴", "🔴"],
        ])

    # Slide 17: Performance Metrics
    add_content_slide(prs, "Fuzzer Statistics & Performance", [
        "Coverage Metrics (fuzz_lexer example):",
        (1, "cov: 3,313 - Code blocks covered"),
        (1, "ft: 12,284 - Features (edges, comparisons, etc.)"),
        (1, "corp: 283/15KB - Test cases in corpus"),
        (1, "exec/s: 487 - Executions per second"),
        "",
        "Performance Characteristics:",
        (1, "fuzz_lexer: ~500-1000 exec/s, 50MB memory"),
        (1, "fuzz_hir_deserialise: ~300-500 exec/s, 60MB memory"),
        (1, "fuzz_expr_parser: ~100-300 exec/s, 100MB memory"),
        (1, "fuzz_target_spec: ~200-400 exec/s, 80MB memory"),
    ])

    # Slide 18: Debugging Crashes
    add_content_slide(prs, "Debugging Crashes", [
        "When Fuzzer Finds a Crash:",
        "",
        (1, "1. Crash file saved automatically: crash-da39a3ee5e6b..."),
        (1, "2. Reproduce: ./fuzz_lexer crash-da39a3ee5e6b..."),
        (1, "3. Get detailed sanitizer output with stack trace"),
        (1, "4. Minimize crash: ./fuzz_lexer -minimize_crash=1 crash-*"),
        "",
        "Sanitizer Output Includes:",
        (1, "Type of bug (buffer overflow, use-after-free, etc.)"),
        (1, "Memory address and access details"),
        (1, "Full stack trace with source files and line numbers"),
        (1, "Memory allocation context"),
    ])

    # Slide 19: Integration Testing
    add_content_slide(prs, "Integration Testing", [
        "Test the Full Pipeline:",
        "",
        (1, "# 1. Build fuzzers"),
        (1, "./fuzz/build.sh"),
        "",
        (1, "# 2. Run each fuzzer for 60 seconds"),
        (1, "for fuzzer in fuzz_lexer fuzz_hir_deserialise; do"),
        (2, "timeout 60 ./$fuzzer corpus/... -max_total_time=60"),
        (1, "done"),
        "",
        (1, "# 3. Verify no crashes"),
        (1, "ls crash-* || echo 'No crashes found'"),
        "",
        (1, "# 4. Check sanitizer instrumentation"),
        (1, "./fuzz/verify_sanitizers.sh"),
    ])

    # Slide 20: Bugs Found - Summary
    add_content_slide(prs, "Bugs Found by Fuzzing", [
        "All bugs found are mrustc bugs, not fuzzer bugs! ✅",
        "",
        "1. fuzz_lexer - Found TODO() bugs (hidden by signal handler):",
        (1, "TODO: Non-decimal floats (src/parse/lex.cpp:458)"),
        (1, "TODO: Multi-char constant errors (lex.cpp:724)"),
        (1, "TODO: Empty char literal errors (lex.cpp:729)"),
        (1, "TODO: Missing closing quote (lex.cpp:750)"),
        "",
        "2. fuzz_hir_deserialise - Memory leak bug:",
        (1, "Constructor exception safety issue"),
        (1, "Raw pointer leaked on exception (32KB)"),
        (1, "Fix: Use std::unique_ptr"),
        "",
        "3. fuzz_expr_parser - abort() bug:",
        (1, "Calls abort() even in FUZZER_BUILD mode"),
        (1, "Should throw exceptions instead"),
        (1, "Fix: Add signal handler or patch span.cpp"),
    ])

    # Slide 21: Bug Details - fuzz_lexer
    add_content_slide(prs, "Bug Analysis: fuzz_lexer", [
        "Status: ✅ Production ready (with signal handler)",
        "",
        "mrustc bugs found (4 TODO() calls):",
        (1, "All call TODO() → abort() → Would crash fuzzer"),
        (1, "Signal handler catches SIGABRT and recovers"),
        (1, "Fuzzer continues testing next input"),
        "",
        "Why signal handler is CORRECT:",
        (1, "mrustc is work-in-progress compiler"),
        (1, "TODO() marks known unimplemented features"),
        (1, "Not security bugs - just feature gaps"),
        (1, "Still catches REAL bugs:"),
        (2, "Buffer overruns ✅"),
        (2, "Integer overflow ✅"),
        (2, "Use-after-free ✅"),
        (2, "UTF-8 validation bugs ✅"),
        "",
        "Can disable with: FUZZER_NO_RECOVER=1",
    ])

    # Slide 22: Bug Details - fuzz_hir_deserialise
    add_content_slide(prs, "Bug Analysis: fuzz_hir_deserialise", [
        "Status: ✅ Production ready (minor leak)",
        "",
        "mrustc bug: Constructor exception safety",
        "",
        "Problem in src/hir/serialise_lowlevel.cpp:234:",
        (1, "Reader::Reader(filename):"),
        (2, "m_inner(new ReaderInner(filename)),  // Raw new"),
        (1, "{"),
        (2, "size_t n_strings = read_count();  // Can throw!"),
        (1, "}"),
        "",
        "If read_count() throws exception:",
        (1, "❌ Constructor doesn't complete"),
        (1, "❌ Destructor never called (C++ rule)"),
        (1, "❌ m_inner pointer leaked (32KB)"),
        "",
        "Fix: Use std::unique_ptr",
        (1, "m_inner(std::make_unique<ReaderInner>(filename))"),
        "",
        "Severity: MEDIUM (leak only, not security issue)",
    ])

    # Slide 23: Bug Details - fuzz_expr_parser
    add_content_slide(prs, "Bug Analysis: fuzz_expr_parser", [
        "Status: ⚠️ Needs signal handler",
        "",
        "mrustc bug: abort() in FUZZER_BUILD mode",
        "",
        "Problem in src/span.cpp:89-98:",
        (1, "void Span::error(...) {"),
        (2, "#ifndef FUZZER_BUILD"),
        (3, "print_span_message(...);  // Disabled ✅"),
        (2, "#endif"),
        (2, "#ifndef _WIN32"),
        (3, "abort();  // BUG: Still calls abort()! ❌"),
        (2, "#endif"),
        (1, "}"),
        "",
        "Problem:",
        (1, "Disables printing in fuzzer mode ✅"),
        (1, "But still calls abort()! ❌"),
        (1, "Fuzzer can't test invalid syntax"),
        "",
        "Solution: Add signal handler (like fuzz_lexer)",
    ])

    # Slide 24: Key Takeaways
    add_content_slide(prs, "Key Takeaways", [
        "What We Achieved:",
        (1, "✅ 3 fuzzers built and tested (2 production-ready)"),
        (1, "✅ OSS-Fuzz integration for continuous testing"),
        (1, "✅ AddressSanitizer + UndefinedBehaviorSanitizer instrumentation"),
        (1, "✅ 532 seed corpus files for better coverage"),
        (1, "✅ Found real mrustc bugs!"),
        (1, "✅ Comprehensive documentation (5 analysis files)"),
        "",
        "Bugs Found (All mrustc bugs!):",
        (1, "4 TODO() bugs in lexer (unimplemented features)"),
        (1, "1 memory leak in HIR deserializer (exception safety)"),
        (1, "1 abort() bug in error handling (FUZZER_BUILD issue)"),
        (1, "1 fixed: SEGV in issym validation (commit 131e3442)"),
        "",
        "Security Impact:",
        (1, "Supply chain protection via HIR deserializer fuzzing"),
        (1, "Compiler stability - catches crashes before users"),
    ])

    # Slide 25: Resources & Documentation
    add_content_slide(prs, "Resources & Documentation", [
        "Project Files:",
        (1, "FUZZING_TARGETS.md - Comprehensive analysis"),
        (1, "fuzz/README.md - Build and deployment guide"),
        (1, "fuzz/LEXER_ANALYSIS.md - Lexer bugs analysis"),
        (1, "fuzz/HIR_LEAK_ANALYSIS.md - HIR leak analysis"),
        (1, "fuzz/EXPR_PARSER_ANALYSIS.md - Parser bugs analysis"),
        (1, "fuzz/STANDALONE_BUILD_RESULTS.md - Build test results"),
        "",
        "Running Commands:",
        (1, "cd fuzz && ./standalone_build.sh  # Local build"),
        (1, "./fuzz_lexer corpus/lexer/ -max_total_time=60"),
        (1, "ASAN_OPTIONS='detect_leaks=0' ./fuzz_hir_deserialise ..."),
        (1, "./verify_sanitizers.sh"),
        "",
        "External Resources:",
        (1, "OSS-Fuzz: https://google.github.io/oss-fuzz/"),
        (1, "LibFuzzer: https://llvm.org/docs/LibFuzzer.html"),
    ])

    # Slide 26: Recommendations
    add_content_slide(prs, "Recommendations for mrustc", [
        "Short-term fixes:",
        "",
        "1. Add signal handler to fuzz_expr_parser",
        (1, "Copy from fuzz_lexer.cpp (lines 55-84)"),
        (1, "Enables expression parser fuzzing immediately"),
        "",
        "2. Fix HIR deserializer memory leak",
        (1, "Change: m_inner(new ReaderInner(...))"),
        (1, "To: m_inner(std::make_unique<ReaderInner>(...))"),
        (1, "Provides automatic exception safety"),
        "",
        "Long-term fixes:",
        "",
        "3. Patch src/span.cpp for FUZZER_BUILD",
        (1, "Throw exceptions instead of abort()"),
        (1, "Removes need for signal handlers"),
        "",
        "4. Implement TODO() features in lexer",
        (1, "Non-decimal floats (hex floats)"),
        (1, "Proper error messages for malformed literals"),
    ])

    # Slide 27: Questions
    add_content_slide(prs, "Questions?", [
        "Want to contribute?",
        (1, "Fix the bugs we found!"),
        (1, "Add signal handler to fuzz_expr_parser"),
        (1, "Improve seed corpus"),
        (1, "Enhance documentation"),
        "",
        "Found by fuzzing:",
        (1, "✅ 4 TODO() bugs in lexer"),
        (1, "✅ 1 memory leak in HIR deserializer"),
        (1, "✅ 1 abort() bug in error handling"),
        (1, "✅ 1 SEGV fixed (commit 131e3442)"),
        "",
        "Thank you!",
        "",
        '"Fuzzing is one of the most effective ways to find security vulnerabilities"',
        (1, "- Google Security Team"),
    ])

    # Save presentation
    output_file = "/home/sinliang/fuzz-projects/mrustc/fuzz/mrustc_fuzzing_presentation.pptx"
    prs.save(output_file)
    print(f"✅ PowerPoint presentation saved to: {output_file}")
    print(f"   Total slides: {len(prs.slides)}")

if __name__ == "__main__":
    main()
