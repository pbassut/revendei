#!/bin/bash

# HEIC to PNG/JPG Converter for Product Images
# Maintains high quality while targeting <2MB file size

# Configuration
TARGET_SIZE_KB=2000  # Target size in KB (2MB)
PNG_QUALITY=100      # PNG compression quality (0-100)
JPG_QUALITY=92       # JPG quality if PNG is too large
JPG_FALLBACK_QUALITY=85  # Lower JPG quality for second attempt

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to convert bytes to human readable format
human_readable() {
    local bytes=$1
    if [[ $bytes -lt 1024 ]]; then
        echo "${bytes}B"
    elif [[ $bytes -lt 1048576 ]]; then
        echo "$((bytes / 1024))KB"
    else
        echo "$((bytes / 1024 / 1024))MB"
    fi
}

# Function to get file size in KB
get_size_kb() {
    local file=$1
    if [[ -f "$file" ]]; then
        stat -f%z "$file" 2>/dev/null | awk '{print int($1/1024)}'
    else
        echo "0"
    fi
}

# Function to compress PNG using ImageMagick (if available)
compress_png_magick() {
    local input=$1
    local output=$2
    local quality=$3

    if command -v magick &> /dev/null; then
        magick "$input" -strip -quality "$quality" "$output"
    elif command -v convert &> /dev/null; then
        convert "$input" -strip -quality "$quality" "$output"
    else
        return 1
    fi
}

# Function to optimize PNG using pngquant (if available)
optimize_png_quant() {
    local file=$1
    local quality=$2

    if command -v pngquant &> /dev/null; then
        pngquant --quality="$quality-100" --speed 1 --force --output "$file" "$file"
        return $?
    else
        return 1
    fi
}

# Function to convert and compress a single HEIC file
convert_heic() {
    local heic_file=$1
    local dir=$(dirname "$heic_file")
    local filename=$(basename "$heic_file" .heic)
    local filename_upper=$(basename "$heic_file" .HEIC)

    # Handle both .heic and .HEIC extensions
    if [[ "$filename" == "$heic_file" ]]; then
        filename="$filename_upper"
    fi

    local png_file="$dir/${filename}.png"
    local jpg_file="$dir/${filename}.jpg"
    local temp_png="$dir/.temp_${filename}.png"

    echo -e "${BLUE}Converting:${NC} $(basename "$heic_file")"

    # Create originals directory if it doesn't exist
    mkdir -p "$dir/originals"

    # Backup original HEIC file
    cp "$heic_file" "$dir/originals/" 2>/dev/null

    # Step 1: Convert HEIC to PNG using sips (macOS built-in)
    sips -s format png "$heic_file" --out "$temp_png" &>/dev/null

    if [[ ! -f "$temp_png" ]]; then
        echo -e "  ${RED}✗ Failed to convert${NC}"
        return 1
    fi

    # Get initial size
    initial_size_kb=$(get_size_kb "$temp_png")
    echo -e "  Initial PNG size: ${YELLOW}$(human_readable $((initial_size_kb * 1024)))${NC}"

    # Step 2: Try PNG compression if file is too large
    if [[ $initial_size_kb -gt $TARGET_SIZE_KB ]]; then
        echo -e "  Attempting PNG compression..."

        # Try ImageMagick compression first
        if compress_png_magick "$temp_png" "$png_file" "$PNG_QUALITY"; then
            compressed_size_kb=$(get_size_kb "$png_file")
            echo -e "  Compressed PNG: ${YELLOW}$(human_readable $((compressed_size_kb * 1024)))${NC}"

            # If still too large, try pngquant
            if [[ $compressed_size_kb -gt $TARGET_SIZE_KB ]]; then
                echo -e "  Trying pngquant optimization..."
                optimize_png_quant "$png_file" "70"
                compressed_size_kb=$(get_size_kb "$png_file")
                echo -e "  Optimized PNG: ${YELLOW}$(human_readable $((compressed_size_kb * 1024)))${NC}"
            fi
        else
            # No ImageMagick, use sips compression
            cp "$temp_png" "$png_file"
            compressed_size_kb=$initial_size_kb
        fi

        # Step 3: If PNG is still too large, convert to high-quality JPG
        if [[ $compressed_size_kb -gt $TARGET_SIZE_KB ]]; then
            echo -e "  PNG too large, converting to high-quality JPG..."

            # Convert to JPG with high quality
            sips -s format jpeg -s formatOptions "$JPG_QUALITY" "$temp_png" --out "$jpg_file" &>/dev/null
            jpg_size_kb=$(get_size_kb "$jpg_file")
            echo -e "  JPG size (Q$JPG_QUALITY): ${YELLOW}$(human_readable $((jpg_size_kb * 1024)))${NC}"

            # If still too large, reduce quality slightly
            if [[ $jpg_size_kb -gt $TARGET_SIZE_KB ]]; then
                echo -e "  Reducing JPG quality to $JPG_FALLBACK_QUALITY..."
                sips -s format jpeg -s formatOptions "$JPG_FALLBACK_QUALITY" "$temp_png" --out "$jpg_file" &>/dev/null
                jpg_size_kb=$(get_size_kb "$jpg_file")
                echo -e "  JPG size (Q$JPG_FALLBACK_QUALITY): ${YELLOW}$(human_readable $((jpg_size_kb * 1024)))${NC}"
            fi

            # Remove PNG since we're using JPG
            rm -f "$png_file"
            echo -e "  ${GREEN}✓ Converted to JPG:${NC} ${jpg_file##*/}"

            # Remove original HEIC after successful conversion
            rm -f "$heic_file"
        else
            echo -e "  ${GREEN}✓ Converted to PNG:${NC} ${png_file##*/}"
            # Remove original HEIC after successful conversion
            rm -f "$heic_file"
        fi
    else
        # File is already small enough, just move it
        mv "$temp_png" "$png_file"
        echo -e "  ${GREEN}✓ Converted to PNG:${NC} ${png_file##*/} (already under 2MB)"
        # Remove original HEIC after successful conversion
        rm -f "$heic_file"
    fi

    # Cleanup temp file
    rm -f "$temp_png"
    echo ""
}

# Main script
echo -e "${GREEN}=== HEIC to PNG/JPG Converter ===${NC}"
echo -e "Target size: <${TARGET_SIZE_KB}KB ($(human_readable $((TARGET_SIZE_KB * 1024))))"
echo ""

# Check for optional tools
echo "Checking available tools:"
echo -n "  sips (built-in): "
command -v sips &> /dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"
echo -n "  ImageMagick: "
command -v magick &> /dev/null || command -v convert &> /dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${YELLOW}✗ (optional)${NC}"
echo -n "  pngquant: "
command -v pngquant &> /dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${YELLOW}✗ (optional)${NC}"
echo ""

# Find all HEIC files in products subdirectories
heic_files=$(find products -type f \( -name "*.heic" -o -name "*.HEIC" \) 2>/dev/null)

if [[ -z "$heic_files" ]]; then
    echo -e "${YELLOW}No HEIC files found in products/ directory${NC}"
    echo ""
    echo "Looking for existing large PNG files that might need compression..."

    # Find large PNG files
    large_pngs=$(find products -type f -name "*.png" -size +2048k 2>/dev/null)
    if [[ ! -z "$large_pngs" ]]; then
        echo -e "${YELLOW}Found large PNG files (>2MB):${NC}"
        while IFS= read -r png; do
            size_kb=$(get_size_kb "$png")
            echo "  - $png ($(human_readable $((size_kb * 1024))))"
        done <<< "$large_pngs"
        echo ""
        echo "Run './compress_existing_pngs.sh' to compress these files"
    fi
    exit 0
fi

# Count files
total_files=$(echo "$heic_files" | wc -l | tr -d ' ')
echo -e "${BLUE}Found $total_files HEIC file(s) to convert${NC}"
echo ""

# Process each HEIC file
converted=0
failed=0

while IFS= read -r heic_file; do
    if [[ -f "$heic_file" ]]; then
        convert_heic "$heic_file"
        if [[ $? -eq 0 ]]; then
            ((converted++))
        else
            ((failed++))
        fi
    fi
done <<< "$heic_files"

# Summary
echo -e "${GREEN}=== Conversion Complete ===${NC}"
echo -e "  Converted: ${GREEN}$converted${NC}"
if [[ $failed -gt 0 ]]; then
    echo -e "  Failed: ${RED}$failed${NC}"
fi

# Show final file listing
echo ""
echo "Final images in products directory:"
find products -type f \( -name "*.png" -o -name "*.jpg" -o -name "*.jpeg" \) -not -path "*/originals/*" 2>/dev/null | while read -r img; do
    size_kb=$(get_size_kb "$img")
    if [[ $size_kb -gt $TARGET_SIZE_KB ]]; then
        echo -e "  ${YELLOW}! $(human_readable $((size_kb * 1024)))${NC} - $img"
    else
        echo -e "  ${GREEN}✓ $(human_readable $((size_kb * 1024)))${NC} - $img"
    fi
done