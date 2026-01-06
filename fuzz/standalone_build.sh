#!/bin/bash
# Standalone build script for mrustc fuzzers (local testing without OSS-Fuzz)

set -e

# Change to project root directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

echo "[*] Working directory: $PROJECT_ROOT"

CXX=${CXX:-clang++}
CXXFLAGS="-g -O1 -fsanitize=address,fuzzer,undefined -std=c++14"
VERSION_FLAGS="-DMRUSTC_VERSION=\"fuzz\" -DVERSION_GIT_ISDIRTY=0 -DVERSION_GIT_FULLHASH=\"fuzz\" -DVERSION_GIT_SHORTHASH=\"fuzz\" -DVERSION_BUILDTIME=\"fuzz\" -DVERSION_GIT_BRANCH=\"fuzz\""
INCLUDES="-Isrc/include -Isrc -Itools/common"
# Disable debug token tracing and all DEBUG() output to clean up fuzzer output
FUZZER_FLAGS="-DFUZZER_BUILD=1 -DDISABLE_DEBUG"

echo "[*] Building fuzz_lexer (minimal dependencies)..."

# Build the lexer fuzzer
$CXX $CXXFLAGS $INCLUDES $VERSION_FLAGS $FUZZER_FLAGS \
    fuzz/fuzz_lexer.cpp \
    fuzz/fuzzer_stubs.cpp \
    src/span.cpp src/rc_string.cpp src/debug.cpp src/ident.cpp src/version.cpp \
    src/parse/lex.cpp src/parse/parseerror.cpp src/parse/token.cpp \
    src/parse/tokentree.cpp src/parse/tokenstream.cpp src/parse/ttstream.cpp \
    src/parse/interpolated_fragment.cpp \
    src/ast/ast.cpp src/ast/path.cpp src/ast/types.cpp src/ast/pattern.cpp src/ast/expr.cpp \
    src/macro_rules/mod.cpp \
    -o fuzz/fuzz_lexer || {
    echo "[!] Build failed - see errors above"
    echo "[!] Note: The lexer fuzzer has complex dependencies due to token interpolation"
    echo "[!] Additional dependencies may be required from expand/, resolve/, etc."
    exit 1
}

echo "[*] Successfully built fuzz/fuzz_lexer"
echo ""

# ============================================================================
# 2. Build fuzz_hir_deserialise - HIR Binary Deserializer fuzzer (CRITICAL)
# ============================================================================
echo "[*] Building fuzz_hir_deserialise (HIR deserializer)..."

$CXX $CXXFLAGS $INCLUDES $VERSION_FLAGS $FUZZER_FLAGS \
    fuzz/fuzz_hir_deserialise.cpp \
    src/hir/serialise_lowlevel.cpp \
    src/span.cpp src/rc_string.cpp src/debug.cpp \
    -lz \
    -o fuzz/fuzz_hir_deserialise || {
    echo "[!] Build failed - see errors above"
    exit 1
}

echo "[*] Successfully built fuzz/fuzz_hir_deserialise"
echo ""

# ============================================================================
# 3. Build fuzz_expr_parser - Expression Parser fuzzer (HIGH)
# ============================================================================
echo "[*] Building fuzz_expr_parser (expression parser)..."

$CXX $CXXFLAGS $INCLUDES $VERSION_FLAGS $FUZZER_FLAGS \
    fuzz/fuzz_expr_parser.cpp \
    fuzz/fuzzer_stubs_expr_parser.cpp \
    src/span.cpp src/rc_string.cpp src/debug.cpp src/ident.cpp \
    src/parse/lex.cpp src/parse/parseerror.cpp src/parse/token.cpp \
    src/parse/tokentree.cpp src/parse/tokenstream.cpp src/parse/ttstream.cpp \
    src/parse/interpolated_fragment.cpp \
    src/parse/expr.cpp src/parse/pattern.cpp src/parse/types.cpp src/parse/paths.cpp \
    src/parse/root.cpp \
    src/ast/ast.cpp src/ast/path.cpp src/ast/types.cpp src/ast/pattern.cpp src/ast/expr.cpp \
    src/ast/crate.cpp \
    src/macro_rules/mod.cpp \
    -o fuzz/fuzz_expr_parser || {
    echo "[!] Build failed - see errors above"
    echo "[!] Note: Expression parser has complex dependencies"
    exit 1
}

echo "[*] Successfully built fuzz/fuzz_expr_parser"
echo ""

# ============================================================================
# Summary
# ============================================================================
echo "=========================================="
echo "Build Summary"
echo "=========================================="
echo ""
echo "Successfully built fuzzers:"
ls -lh fuzz/fuzz_lexer fuzz/fuzz_hir_deserialise fuzz/fuzz_expr_parser 2>/dev/null || true
echo ""
echo "How to run:"
echo "  ./fuzz/fuzz_lexer fuzz/corpus/lexer/ -max_total_time=60"
echo "  ./fuzz/fuzz_hir_deserialise fuzz/corpus/hir_deserialise/ -max_total_time=60"
echo "  ./fuzz/fuzz_expr_parser fuzz/corpus/expr_parser/ -max_total_time=60"
echo ""
echo "Verify sanitizers:"
echo "  ./fuzz/verify_sanitizers.sh"
