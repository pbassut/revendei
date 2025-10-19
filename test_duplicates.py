#!/usr/bin/env python3
"""Test the duplicate detection functionality."""
import sys
from pathlib import Path

from core.api_client import MercadoLibreAPI
from core.duplicate_checker import DuplicateChecker


def test_duplicate_detection():
    """Test duplicate detection against existing items."""
    print("Testing duplicate detection...")
    print("-" * 50)

    # Initialize API client and duplicate checker
    api_client = MercadoLibreAPI()
    duplicate_checker = DuplicateChecker(api_client)

    # Get user's existing items
    print("\n1. Fetching user's existing items...")
    items = duplicate_checker._get_user_items(force_refresh=True)
    print(f"   Found {len(items)} item(s) in your account")

    if items:
        print("\n   Existing items:")
        for item in items:
            print(f"   - {item.get('title', 'Unknown')} (ID: {item.get('id')})")
            print(f"     Status: {item.get('status', 'Unknown')}")
            print(f"     Price: R$ {item.get('price', 0):.2f}")

    # Test duplicate checking with different titles
    test_titles = [
        "iPhone 5s 16gb Space Gray",  # Should match existing item
        "iPhone 12 64GB Preto - Seminovo com Garantia",  # Should not match
        "Notebook Dell Inspiron 15 3000",  # Should not match
    ]

    print("\n2. Testing duplicate detection for sample titles...")
    for title in test_titles:
        print(f"\n   Checking: '{title}'")
        is_duplicate, duplicate_item = duplicate_checker.check_duplicate(title, fuzzy_match=True)

        if is_duplicate:
            print(f"   ✓ DUPLICATE FOUND!")
            print(f"     Existing item: {duplicate_item.get('title')}")
            print(f"     Item ID: {duplicate_item.get('id')}")
        else:
            print(f"   ✗ No duplicate found")

    # Test fuzzy matching
    print("\n3. Testing fuzzy matching...")
    similar_titles = [
        "iPhone 5S 16 GB",  # Similar to existing
        "Apple iPhone 5s",  # Similar to existing
        "iPhone 5s",  # Similar to existing
    ]

    for title in similar_titles:
        print(f"\n   Checking: '{title}'")
        similar = duplicate_checker.find_similar_products(title, limit=3)

        if similar:
            print(f"   Found {len(similar)} similar product(s):")
            for prod in similar:
                print(f"     - {prod['title']} (similarity: {prod['similarity']:.1%})")
        else:
            print(f"   No similar products found")

    print("\n" + "-" * 50)
    print("Duplicate detection test complete!")


if __name__ == '__main__':
    test_duplicate_detection()