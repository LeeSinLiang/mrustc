#!/bin/bash
# Script to copy mrustc fuzzer files to OSS-Fuzz projects directory
# Usage: ./copy_to_ossfuzz.sh

set -e  # Exit on error

# Define paths
OSS_FUZZ_PROJECT_DIR="$HOME/oss-fuzz/projects/mrustc"
MRUSTC_FUZZ_DIR="/home/sinliang/fuzz-projects/mrustc/fuzz"

echo "========================================="
echo "mrustc → OSS-Fuzz File Copy Script"
echo "========================================="
echo ""
echo "Source:      $MRUSTC_FUZZ_DIR"
echo "Destination: $OSS_FUZZ_PROJECT_DIR"
echo ""
echo "NOTE: Files are copied to projects/mrustc/"
echo "      The Dockerfile will organize them into fuzz/ during build"
echo ""

# Check if source directory exists
if [ ! -d "$MRUSTC_FUZZ_DIR" ]; then
    echo "ERROR: Source directory does not exist: $MRUSTC_FUZZ_DIR"
    exit 1
fi

# Create destination directory if it doesn't exist
echo "[1/3] Creating destination directory..."
mkdir -p "$OSS_FUZZ_PROJECT_DIR"
echo "✓ Directory created/verified: $OSS_FUZZ_PROJECT_DIR"
echo ""

# List of files to copy
FILES=(
    "Dockerfile"
    "build.sh"
    "project.yaml"
    "fuzz_lexer.cpp"
    "fuzzer_stubs.cpp"
    "fuzz_lexer_seed_corpus.zip"
    "fuzz_lexer.dict"
    "fuzz_lexer.options"
)

# Copy files
echo "[2/3] Copying files..."
COPIED=0
SKIPPED=0

for file in "${FILES[@]}"; do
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
echo "[3/3] Verifying files..."
echo ""
echo "Contents of $OSS_FUZZ_PROJECT_DIR:"
ls -lh "$OSS_FUZZ_PROJECT_DIR/"

echo ""
echo "========================================="
echo "Summary:"
echo "  ✓ Copied:  $COPIED files"
echo "  ⚠ Skipped: $SKIPPED files"
echo "========================================="
echo ""

if [ $COPIED -ge 5 ]; then
    echo "✅ SUCCESS! All essential files copied."
    echo ""
    echo "Next steps:"
    echo "  cd ~/oss-fuzz"
    echo "  python3 infra/helper.py build_image mrustc"
    echo "  python3 infra/helper.py build_fuzzers --sanitizer address mrustc"
else
    echo "⚠️  WARNING: Some files were not copied. Check the source directory."
    exit 1
fi
