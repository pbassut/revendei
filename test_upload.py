#!/usr/bin/env python3
"""Test image upload functionality."""
import sys
from pathlib import Path

from core.api_client import MercadoLibreAPI
from core.image_handler import ImageHandler


def test_image_upload():
    """Test uploading a single image to MercadoLibre."""
    print("Testing image upload to MercadoLibre...")
    print("-" * 50)

    # Initialize API client and image handler
    api_client = MercadoLibreAPI()
    image_handler = ImageHandler(api_client)

    # Find an image to test with
    product_dir = Path(__file__).parent / 'products' / 'example-product'
    images = image_handler.find_images(product_dir)

    if not images:
        print("No images found to test with!")
        return

    # Test with the first image
    test_image = images[0]
    print(f"\n1. Testing with image: {test_image.name}")

    # Validate the image
    is_valid, error_msg = image_handler.validate_image(test_image)
    if is_valid:
        print(f"   ✓ Image is valid")
    else:
        print(f"   ✗ Image validation failed: {error_msg}")
        return

    # Get user confirmation
    print(f"\n2. Ready to upload image to MercadoLibre")
    print(f"   File: {test_image.name}")
    print(f"   Size: {test_image.stat().st_size / 1024:.1f} KB")

    response = input("\n   Proceed with upload? (y/n): ")
    if response.lower() != 'y':
        print("   Upload cancelled by user")
        return

    # Try to upload the image
    print(f"\n3. Uploading image...")
    try:
        result = api_client.upload_image(test_image)

        if result.get('id'):
            print(f"   ✓ Upload successful!")
            print(f"   Image ID: {result['id']}")
            print(f"   Max size: {result.get('max_size', 'N/A')}")
            if result.get('variations'):
                print(f"   Variations: {len(result['variations'])} available")
        else:
            print(f"   ✗ Upload failed: {result.get('message', 'Unknown error')}")
            print(f"   Response: {result}")

    except Exception as e:
        print(f"   ✗ Upload error: {str(e)}")

    print("\n" + "-" * 50)
    print("Upload test complete!")


if __name__ == '__main__':
    test_image_upload()