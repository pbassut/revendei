#!/usr/bin/env python3
"""Test item publishing with debug output."""
import sys
import json
from pathlib import Path

from core.api_client import MercadoLibreAPI
from core.product_processor import ProductProcessor
from core.image_handler import ImageHandler


def test_publish():
    """Test publishing an item with detailed debug output."""
    print("Testing item publishing...")
    print("-" * 50)

    # Initialize components
    api_client = MercadoLibreAPI()
    product_processor = ProductProcessor(api_client)
    image_handler = ImageHandler(api_client)

    # Load product configuration
    product_dir = Path(__file__).parent / 'products' / 'example-product'
    result = product_processor.process_product_folder(product_dir)

    if not result['valid']:
        print(f"Invalid configuration: {result['errors']}")
        return

    config = result['config']

    # Prepare mock pictures (use IDs from previous uploads)
    pictures = [
        {'id': '892276-MLB95656087107_102025'},  # From our test upload
        {'id': '702067-MLB95655919941_102025'},  # From earlier upload
    ]

    # Get or predict category
    category_id = product_processor.get_category_from_config(config)
    if not category_id:
        category_id = "MLB1051"  # Default category

    # Prepare item data
    item_data = product_processor.prepare_item_data(config, category_id, pictures)

    # Print the data that would be sent
    print("\nItem data to be sent to API:")
    print(json.dumps(item_data, indent=2, ensure_ascii=False))

    print("\n" + "-" * 50)

    # Ask for confirmation
    response = input("\nSend this data to create item? (y/n): ")
    if response.lower() != 'y':
        print("Cancelled by user")
        return

    # Try to create the item
    print("\nCreating item...")
    try:
        result = api_client.create_item(item_data)

        if result.get('id'):
            print(f"✓ Item created successfully!")
            print(f"  Item ID: {result['id']}")
            print(f"  URL: {result.get('permalink', 'N/A')}")
        else:
            print(f"✗ Failed to create item")
            print(f"  Error: {result.get('message', 'Unknown error')}")
            if result.get('cause'):
                print(f"  Cause: {json.dumps(result['cause'], indent=2)}")

    except Exception as e:
        print(f"✗ Error: {str(e)}")

    print("-" * 50)


if __name__ == '__main__':
    test_publish()