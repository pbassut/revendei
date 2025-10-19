#!/bin/bash

# PNG Compression Script for Existing Product Images
# Compresses PNG files over 2MB while maintaining quality

# Configuration
TARGET_SIZE_KB=2000  # Target size in KB (2MB)
PNG_QUALITY=95       # PNG compression quality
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

# Function to compress PNG
compress_png() {
    local png_file=$1
    local dir=$(dirname "$png_file")
    local filename=$(basename "$png_file" .png)
    local temp_file="$dir/.temp_${filename}.png"
    local jpg_file="$dir/${filename}.jpg"

    echo -e "${BLUE}Processing:${NC} $png_file"

    # Get initial size
    initial_size_kb=$(get_size_kb "$png_file")
    echo -e "  Current size: ${YELLOW}$(human_readable $((initial_size_kb * 1024)))${NC}"

    if [[ $initial_size_kb -le $TARGET_SIZE_KB ]]; then
        echo -e "  ${GREEN}✓ Already under target size${NC}"
        echo ""
        return 0
    fi

    # Create backup directory
    mkdir -p "$dir/originals"

    # Backup original PNG
    if [[ ! -f "$dir/originals/$(basename "$png_file")" ]]; then
        cp "$png_file" "$dir/originals/"
        echo -e "  Backed up to: originals/$(basename "$png_file")"
    fi

    # Try pngquant first (lossy but often very effective)
    if command -v pngquant &> /dev/null; then
        echo -e "  Trying pngquant compression..."
        pngquant --quality=70-95 --speed 1 --force --output "$temp_file" "$png_file" 2>/dev/null

        if [[ -f "$temp_file" ]]; then
            compressed_size_kb=$(get_size_kb "$temp_file")
            echo -e "  Compressed size: ${YELLOW}$(human_readable $((compressed_size_kb * 1024)))${NC}"

            if [[ $compressed_size_kb -le $TARGET_SIZE_KB ]]; then
                mv "$temp_file" "$png_file"
                echo -e "  ${GREEN}✓ Successfully compressed PNG${NC}"
                echo ""
                return 0
            fi
            rm -f "$temp_file"
        fi
    fi

    # Try ImageMagick compression
    if command -v magick &> /dev/null; then
        echo -e "  Trying ImageMagick compression..."
        magick "$png_file" -strip -quality "$PNG_QUALITY" "$temp_file" 2>/dev/null
    elif command -v convert &> /dev/null; then
        echo -e "  Trying ImageMagick compression..."
        convert "$png_file" -strip -quality "$PNG_QUALITY" "$temp_file" 2>/dev/null
    fi

    if [[ -f "$temp_file" ]]; then
        compressed_size_kb=$(get_size_kb "$temp_file")
        echo -e "  Compressed size: ${YELLOW}$(human_readable $((compressed_size_kb * 1024)))${NC}"

        if [[ $compressed_size_kb -le $TARGET_SIZE_KB ]]; then
            mv "$temp_file" "$png_file"
            echo -e "  ${GREEN}✓ Successfully compressed PNG${NC}"
            echo ""
            return 0
        fi
        rm -f "$temp_file"
    fi

    # If PNG compression doesn't work, convert to high-quality JPG
    echo -e "  ${YELLOW}PNG compression insufficient, converting to high-quality JPG...${NC}"

    # Convert to JPG with high quality
    sips -s format jpeg -s formatOptions "$JPG_QUALITY" "$png_file" --out "$jpg_file" &>/dev/null
    jpg_size_kb=$(get_size_kb "$jpg_file")
    echo -e "  JPG size (Q$JPG_QUALITY): ${YELLOW}$(human_readable $((jpg_size_kb * 1024)))${NC}"

    # If still too large, reduce quality slightly
    if [[ $jpg_size_kb -gt $TARGET_SIZE_KB ]]; then
        echo -e "  Adjusting JPG quality to $JPG_FALLBACK_QUALITY..."
        sips -s format jpeg -s formatOptions "$JPG_FALLBACK_QUALITY" "$png_file" --out "$jpg_file" &>/dev/null
        jpg_size_kb=$(get_size_kb "$jpg_file")
        echo -e "  JPG size (Q$JPG_FALLBACK_QUALITY): ${YELLOW}$(human_readable $((jpg_size_kb * 1024)))${NC}"
    fi

    # Remove original PNG and use JPG
    rm -f "$png_file"
    echo -e "  ${GREEN}✓ Converted to JPG:${NC} $(basename "$jpg_file")"
    echo ""
}

# Main script
echo -e "${GREEN}=== PNG Compression Tool ===${NC}"
echo -e "Target size: <${TARGET_SIZE_KB}KB ($(human_readable $((TARGET_SIZE_KB * 1024))))"
echo ""

# Check for optional tools
echo "Checking available tools:"
echo -n "  sips (built-in): "
command -v sips &> /dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"
echo -n "  ImageMagick: "
command -v magick &> /dev/null || command -v convert &> /dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${YELLOW}✗ (optional)${NC}"
echo -n "  pngquant: "
command -v pngquant &> /dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${YELLOW}✗ (recommended)${NC}"
echo ""

# Offer to install missing tools
if ! command -v pngquant &> /dev/null; then
    echo -e "${YELLOW}Tip:${NC} Install pngquant for better compression:"
    echo "  brew install pngquant"
    echo ""
fi

# Find large PNG files in products directory
large_pngs=$(find products -type f -name "*.png" -not -path "*/originals/*" -size +${TARGET_SIZE_KB}k 2>/dev/null | sort)

if [[ -z "$large_pngs" ]]; then
    echo -e "${GREEN}No PNG files larger than 2MB found!${NC}"

    # Show current PNG files
    echo ""
    echo "Current PNG files in products directory:"
    find products -type f -name "*.png" -not -path "*/originals/*" 2>/dev/null | while read -r img; do
        size_kb=$(get_size_kb "$img")
        echo -e "  ${GREEN}✓ $(human_readable $((size_kb * 1024)))${NC} - $img"
    done
    exit 0
fi

# Count files
total_files=$(echo "$large_pngs" | wc -l | tr -d ' ')
echo -e "${BLUE}Found $total_files PNG file(s) over 2MB${NC}"
echo ""

# Ask for confirmation
echo -e "${YELLOW}Files to compress:${NC}"
while IFS= read -r png; do
    size_kb=$(get_size_kb "$png")
    echo "  - $png ($(human_readable $((size_kb * 1024))))"
done <<< "$large_pngs"

echo ""
read -p "Do you want to compress these files? (y/n): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Compression cancelled."
    exit 0
fi

echo ""

# Process each PNG file
compressed=0
converted=0
failed=0

while IFS= read -r png_file; do
    if [[ -f "$png_file" ]]; then
        original_ext=$(basename "$png_file")
        compress_png "$png_file"

        # Check if file was converted to JPG
        if [[ ! -f "$png_file" ]] && [[ -f "${png_file%.png}.jpg" ]]; then
            ((converted++))
        elif [[ -f "$png_file" ]]; then
            new_size=$(get_size_kb "$png_file")
            if [[ $new_size -le $TARGET_SIZE_KB ]]; then
                ((compressed++))
            else
                ((failed++))
            fi
        else
            ((failed++))
        fi
    fi
done <<< "$large_pngs"

# Summary
echo -e "${GREEN}=== Compression Complete ===${NC}"
echo -e "  Compressed PNGs: ${GREEN}$compressed${NC}"
echo -e "  Converted to JPG: ${GREEN}$converted${NC}"
if [[ $failed -gt 0 ]]; then
    echo -e "  Failed: ${RED}$failed${NC}"
fi

# Show final status
echo ""
echo "Final image status:"
find products -type f \( -name "*.png" -o -name "*.jpg" \) -not -path "*/originals/*" 2>/dev/null | sort | while read -r img; do
    size_kb=$(get_size_kb "$img")
    if [[ $size_kb -gt $TARGET_SIZE_KB ]]; then
        echo -e "  ${YELLOW}! $(human_readable $((size_kb * 1024)))${NC} - $img"
    else
        echo -e "  ${GREEN}✓ $(human_readable $((size_kb * 1024)))${NC} - $img"
    fi
done