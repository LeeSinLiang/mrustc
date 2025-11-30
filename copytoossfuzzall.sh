#!/bin/bash
# Script to copy ALL mrustc fuzzer files to OSS-Fuzz projects directory
# Usage: ./copytoossfuzzall.sh

set -e  # Exit on error

# Define paths
OSS_FUZZ_PROJECT_DIR="$HOME/oss-fuzz/projects/mrustc"
MRUSTC_FUZZ_DIR="/home/sinliang/fuzz-projects/mrustc/fuzz"

echo "========================================="
echo "mrustc → OSS-Fuzz Complete Copy Script"
echo "========================================="
echo ""
echo "Source:      $MRUSTC_FUZZ_DIR"
echo "Destination: $OSS_FUZZ_PROJECT_DIR"
echo ""
echo "This script copies ALL fuzzing targets:"
echo "  • fuzz_lexer (CRITICAL)"
echo "  • fuzz_hir_deserialise (CRITICAL)"
echo "  • fuzz_expr_parser (HIGH)"
echo "  • fuzz_target_spec (MEDIUM)"
echo ""

# Check if source directory exists
if [ ! -d "$MRUSTC_FUZZ_DIR" ]; then
    echo "ERROR: Source directory does not exist: $MRUSTC_FUZZ_DIR"
    exit 1
fi

# Create destination directory if it doesn't exist
echo "[1/4] Creating destination directory..."
mkdir -p "$OSS_FUZZ_PROJECT_DIR"
echo "✓ Directory created/verified: $OSS_FUZZ_PROJECT_DIR"
echo ""

# Create seed corpus zip files if they don't exist
echo "[2/4] Creating seed corpus archives..."
cd "$MRUSTC_FUZZ_DIR"

CORPUS_TARGETS=("lexer" "hir_deserialise" "expr_parser" "target_spec")
for target in "${CORPUS_TARGETS[@]}"; do
    CORPUS_DIR="corpus/$target"
    ZIP_FILE="fuzz_${target}_seed_corpus.zip"

    if [ -d "$CORPUS_DIR" ]; then
        # Always recreate zip to ensure it's up to date
        if [ -f "$ZIP_FILE" ]; then
            echo "  ↻ Recreating: $ZIP_FILE"
            rm -f "$ZIP_FILE"
        else
            echo "  + Creating: $ZIP_FILE"
        fi

        # Create zip from corpus directory
        (cd "$CORPUS_DIR" && zip -q -r "../../$ZIP_FILE" . -i \* 2>/dev/null) || {
            echo "    ⚠ Warning: Could not create $ZIP_FILE (directory may be empty)"
        }

        if [ -f "$ZIP_FILE" ]; then
            FILE_SIZE=$(stat -c%s "$ZIP_FILE" 2>/dev/null || stat -f%z "$ZIP_FILE" 2>/dev/null)
            echo "    ✓ Created: $ZIP_FILE ($FILE_SIZE bytes)"
        fi
    else
        echo "  ⚠ Skipped: $CORPUS_DIR (directory not found)"
    fi
done

echo ""

# List of common files to copy (required for all fuzzers)
COMMON_FILES=(
    "Dockerfile"
    "build.sh"
    "project.yaml"
    "fuzzer_stubs.cpp"
    "fuzzer_stubs_expr_parser.cpp"
)

# List of fuzzer-specific files to copy
# Format: "fuzzer_name:file1:file2:..."
FUZZER_FILES=(
    "fuzz_lexer.cpp"
    "fuzz_lexer.dict"
    "fuzz_lexer.options"
    "fuzz_lexer_seed_corpus.zip"
    "fuzz_hir_deserialise.cpp"
    "fuzz_hir_deserialise_seed_corpus.zip"
    "fuzz_expr_parser.cpp"
    "fuzz_expr_parser_seed_corpus.zip"
    "fuzz_target_spec.cpp"
    "fuzz_target_spec_seed_corpus.zip"
)

# Copy common files
echo "[3/4] Copying common infrastructure files..."
COPIED=0
SKIPPED=0

for file in "${COMMON_FILES[@]}"; do
    SOURCE="$MRUSTC_FUZZ_DIR/$file"
    DEST="$OSS_FUZZ_PROJECT_DIR/$file"

    if [ -f "$SOURCE" ]; then
        cp "$SOURCE" "$DEST"
        echo "✓ Copied: $file"
        COPIED=$((COPIED + 1))
    else
        echo "⚠ Skipped (not found): $file"
        SKIPPED=$((SKIPPED + 1))
    fi
done

echo ""

# Copy fuzzer-specific files
echo "[4/4] Copying fuzzer-specific files..."
echo ""

for file in "${FUZZER_FILES[@]}"; do
    SOURCE="$MRUSTC_FUZZ_DIR/$file"
    DEST="$OSS_FUZZ_PROJECT_DIR/$file"

    if [ -f "$SOURCE" ]; then
        cp "$SOURCE" "$DEST"

        # Show file size for corpus files
        if [[ "$file" == *"_seed_corpus.zip" ]]; then
            FILE_SIZE=$(stat -c%s "$SOURCE" 2>/dev/null || stat -f%z "$SOURCE" 2>/dev/null)
            echo "✓ Copied: $file ($FILE_SIZE bytes)"
        else
            echo "✓ Copied: $file"
        fi
        COPIED=$((COPIED + 1))
    else
        # Only warn for non-optional files
        if [[ "$file" == *.cpp || "$file" == *"_seed_corpus.zip" ]]; then
            echo "⚠ Skipped (not found): $file"
            SKIPPED=$((SKIPPED + 1))
        fi
    fi
done

echo ""
echo "Verifying destination directory..."
echo ""
echo "Contents of $OSS_FUZZ_PROJECT_DIR:"
ls -lh "$OSS_FUZZ_PROJECT_DIR/" | grep -E '\.(cpp|sh|yaml|zip|dict|options)$|Dockerfile' || echo "(No fuzzing files found)"

echo ""
echo "========================================="
echo "Summary:"
echo "  ✓ Copied:  $COPIED files"
echo "  ⚠ Skipped: $SKIPPED files"
echo "========================================="
echo ""

# Count how many fuzzer .cpp files were copied
FUZZER_COUNT=$(ls -1 "$OSS_FUZZ_PROJECT_DIR"/fuzz_*.cpp 2>/dev/null | wc -l)
echo "Fuzzer targets copied: $FUZZER_COUNT"
echo ""

if [ "$FUZZER_COUNT" -ge 3 ]; then
    echo "✅ SUCCESS! All essential fuzzing files copied."
    echo ""
    echo "Fuzzers included:"
    ls -1 "$OSS_FUZZ_PROJECT_DIR"/fuzz_*.cpp 2>/dev/null | sed 's|.*/||' | sed 's/\.cpp$//' | sed 's/^/  • /'
    echo ""
    echo "Next steps:"
    echo "  cd ~/oss-fuzz"
    echo "  python3 infra/helper.py build_image mrustc"
    echo "  python3 infra/helper.py build_fuzzers --sanitizer address mrustc"
    echo "  python3 infra/helper.py run_fuzzer mrustc fuzz_lexer"
    echo ""
    echo "To test all fuzzers:"
    echo "  for fuzzer in fuzz_lexer fuzz_hir_deserialise fuzz_expr_parser fuzz_target_spec; do"
    echo "    python3 infra/helper.py run_fuzzer mrustc \$fuzzer -- -max_total_time=60"
    echo "  done"
else
    echo "⚠️  WARNING: Expected at least 3 fuzzers, but only copied $FUZZER_COUNT."
    echo "Check the source directory for missing files."
    exit 1
fi
