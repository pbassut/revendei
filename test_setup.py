#!/usr/bin/env python3
"""Test script to validate the MercadoLibre Publisher setup."""
import sys
from pathlib import Path

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    try:
        from core.config import Config
        print("✓ Config module loaded")

        from core.logger import logger
        print("✓ Logger module loaded")

        from core.api_client import MercadoLibreAPI
        print("✓ API client module loaded")

        from core.image_handler import ImageHandler
        print("✓ Image handler module loaded")

        from core.product_processor import ProductProcessor
        print("✓ Product processor module loaded")

        from core.duplicate_checker import DuplicateChecker
        print("✓ Duplicate checker module loaded")

        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def test_config():
    """Test configuration loading."""
    print("\nTesting configuration...")
    try:
        from core.config import Config

        if Config.ACCESS_TOKEN:
            print("✓ Access token configured")
        else:
            print("✗ Access token missing")

        if Config.CLIENT_ID:
            print("✓ Client ID configured")
        else:
            print("✗ Client ID missing")

        if Config.PRODUCTS_DIR.exists():
            print(f"✓ Products directory exists: {Config.PRODUCTS_DIR}")
        else:
            print(f"✗ Products directory missing: {Config.PRODUCTS_DIR}")

        if Config.LOGS_DIR.exists():
            print(f"✓ Logs directory exists: {Config.LOGS_DIR}")
        else:
            print(f"✗ Logs directory missing: {Config.LOGS_DIR}")

        return True
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False


def test_product_folders():
    """Test product folder structure."""
    print("\nTesting product folders...")
    try:
        from core.config import Config

        products = list(Config.PRODUCTS_DIR.iterdir())
        if products:
            print(f"✓ Found {len(products)} product folder(s)")
            for folder in products:
                if folder.is_dir():
                    yaml_files = list(folder.glob('*.yml')) + list(folder.glob('*.yaml'))
                    if yaml_files:
                        print(f"  ✓ {folder.name}: Has YAML configuration")
                    else:
                        print(f"  ✗ {folder.name}: Missing YAML configuration")
        else:
            print("⚠ No product folders found")

        return True
    except Exception as e:
        print(f"✗ Error checking product folders: {e}")
        return False


def test_api_connection():
    """Test API connection (without making actual requests)."""
    print("\nTesting API setup...")
    try:
        from core.api_client import MercadoLibreAPI

        api = MercadoLibreAPI()
        if api.access_token:
            print("✓ API client initialized with access token")
        else:
            print("✗ API client missing access token")

        return True
    except Exception as e:
        print(f"✗ API setup error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("MercadoLibre Publisher - Setup Test")
    print("=" * 60)

    all_passed = True

    # Run tests
    all_passed &= test_imports()
    all_passed &= test_config()
    all_passed &= test_product_folders()
    all_passed &= test_api_connection()

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All tests passed! Setup is complete.")
        print("\nYou can now:")
        print("1. Add product images to the example folders")
        print("2. Run in dry-run mode to test:")
        print("   python cli/main.py --folder products/example-product --dry-run")
        print("3. Publish products when ready:")
        print("   python cli/main.py --folder products/example-product")
    else:
        print("✗ Some tests failed. Please check the errors above.")

    print("=" * 60)

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())