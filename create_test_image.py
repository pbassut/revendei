#!/usr/bin/env python3
"""Create test images for product folders."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path


def create_test_image(output_path, text="Product Image", color=(100, 150, 200)):
    """Create a test image with text."""
    # Create a 800x800 image
    img = Image.new('RGB', (800, 800), color=color)
    draw = ImageDraw.Draw(img)

    # Add text
    text_color = (255, 255, 255)
    # Try to use a basic font, fallback to default if not available
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 48)
    except:
        font = ImageFont.load_default()

    # Get text size and position
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    position = ((800 - text_width) / 2, (800 - text_height) / 2)
    draw.text(position, text, fill=text_color, font=font)

    # Save image
    img.save(output_path, 'JPEG', quality=95)
    print(f"Created: {output_path}")


def main():
    """Create test images for example products."""
    base_dir = Path(__file__).parent

    # Create images for example-product
    product_dir = base_dir / "products" / "example-product"
    create_test_image(product_dir / "image1.jpg", "iPhone Front", (50, 50, 50))
    create_test_image(product_dir / "image2.jpg", "iPhone Back", (70, 70, 70))
    create_test_image(product_dir / "image3.jpg", "iPhone Side", (90, 90, 90))

    # Create images for notebook-dell
    product_dir = base_dir / "products" / "notebook-dell"
    create_test_image(product_dir / "image1.jpg", "Notebook Open", (30, 60, 120))
    create_test_image(product_dir / "image2.jpg", "Notebook Closed", (40, 70, 130))
    create_test_image(product_dir / "image3.jpg", "Notebook Keyboard", (50, 80, 140))

    print("\nTest images created successfully!")
    print("You can now run:")
    print("  python src/main.py --folder products/example-product --dry-run")


if __name__ == '__main__':
    main()