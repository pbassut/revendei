#!/usr/bin/env python3
"""
MercadoLibre Product Publisher
Main script for publishing products to MercadoLibre from local folders.
"""

import argparse
import sys
from pathlib import Path
from typing import List, Dict

# Add parent directory to path to find core module
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.config import Config
from core.logger import logger
from core.api_client import MercadoLibreAPI, MercadoLibreAPIError
from core.image_handler import ImageHandler
from core.product_processor import ProductProcessor
from core.duplicate_checker import DuplicateChecker


class ProductPublisher:
    """Main class for publishing products to MercadoLibre."""

    def __init__(self, dry_run: bool = False, check_duplicates: bool = True):
        """
        Initialize the product publisher.

        Args:
            dry_run: If True, simulate publishing without actual API calls
            check_duplicates: If True, check for duplicates before publishing
        """
        self.dry_run = dry_run or Config.DRY_RUN
        self.check_duplicates = check_duplicates and Config.CHECK_DUPLICATES

        # Initialize components
        try:
            self.api_client = MercadoLibreAPI()
            self.image_handler = ImageHandler(self.api_client)
            self.product_processor = ProductProcessor(self.api_client)
            self.duplicate_checker = DuplicateChecker(self.api_client)
        except Exception as e:
            logger.critical(f"Failed to initialize components: {str(e)}")
            sys.exit(1)

        if self.dry_run:
            logger.info("Running in DRY RUN mode - no items will be published")

    def publish_product(self, product_dir: Path) -> bool:
        """
        Publish a single product from a directory.

        Args:
            product_dir: Path to product directory

        Returns:
            True if successful, False otherwise
        """
        logger.log_product_start(product_dir.name)

        try:
            # 1. Load and validate product configuration
            logger.info("Loading product configuration...")
            result = self.product_processor.process_product_folder(product_dir)

            if not result["valid"]:
                errors = "\n  ".join(result["errors"])
                logger.log_product_failed(product_dir.name, f"Invalid configuration:\n  {errors}")
                return False

            config = result["config"]

            # 2. Check for duplicates if enabled
            if self.check_duplicates:
                logger.info("Checking for duplicates...")
                is_duplicate, duplicate_item = self.duplicate_checker.check_duplicate(config["title"])

                if is_duplicate:
                    action = self.duplicate_checker.suggest_action(config["title"], duplicate_item)
                    logger.log_product_skipped(product_dir.name, action)

                    if not self._confirm_duplicate_action(config["title"], duplicate_item):
                        return False

            # 3. Validate and prepare images
            logger.info("Validating product images...")
            is_valid, validation_msg = self.image_handler.validate_product_images(product_dir)

            if not is_valid:
                logger.log_product_failed(product_dir.name, validation_msg)
                return False

            logger.info(validation_msg)

            # 4. Upload images
            logger.info("Uploading product images...")
            image_paths = self.image_handler.find_images(product_dir)
            uploaded_images = self.image_handler.upload_images(image_paths, self.dry_run)

            if not uploaded_images and not self.dry_run:
                logger.log_product_failed(product_dir.name, "No images were uploaded successfully")
                return False

            # 5. Prepare pictures data for API
            pictures = self.image_handler.prepare_pictures_data(uploaded_images)

            # 6. Predict or get category
            category_id = self.product_processor.get_category_from_config(config)

            if not category_id:
                raise ValueError("Category ID is required but not found in product configuration")

            # 7. Prepare final item data
            logger.info("Preparing item data...")
            item_data = self.product_processor.prepare_item_data(config, category_id, pictures)

            # 8. Enrich with category attributes if needed
            item_data = self.product_processor.enrich_with_category_attributes(item_data, category_id)

            # 9. Publish or simulate
            if self.dry_run:
                logger.log_dry_run(product_dir.name, item_data)
                logger.info(f"[DRY RUN] Product data prepared successfully")
                logger.info(f"  Title: {item_data['title']}")
                logger.info(f"  Price: {self.product_processor.format_price_brl(item_data['price'])}")
                logger.info(f"  Category: {category_id}")
                logger.info(f"  Images: {len(pictures)}")
                return True
            else:
                logger.info("Publishing product...")
                response = self.api_client.create_item(item_data)

                if response.get("id"):
                    return True
                else:
                    error_msg = response.get("message", "Unknown error")
                    logger.log_product_failed(product_dir.name, error_msg)
                    return False

        except MercadoLibreAPIError as e:
            logger.log_product_failed(product_dir.name, str(e))
            return False
        except Exception as e:
            logger.log_product_failed(product_dir.name, f"Unexpected error: {str(e)}")
            logger.debug(f"Error details: {e.__class__.__name__}: {e}")
            return False

    def publish_batch(self, folders: List[Path]) -> Dict[str, List[str]]:
        """
        Publish multiple products in batch.

        Args:
            folders: List of product folder paths

        Returns:
            Dictionary with results (successful, failed, skipped)
        """
        results = {"successful": [], "failed": [], "skipped": []}

        total = len(folders)
        logger.info(f"Starting batch processing of {total} product(s)")

        for idx, folder in enumerate(folders, 1):
            logger.info(f"\n[{idx}/{total}] Processing: {folder.name}")

            success = self.publish_product(folder)

            if success:
                results["successful"].append(folder.name)
            else:
                # Check if it was skipped or failed
                if logger.stats["products_skipped"] > len(results["skipped"]):
                    results["skipped"].append(folder.name)
                else:
                    results["failed"].append(folder.name)

        return results

    def _confirm_duplicate_action(self, title: str, duplicate_item: Dict) -> bool:
        """
        Confirm action for duplicate product (in non-interactive mode, skip duplicates).

        Args:
            title: Product title
            duplicate_item: Existing duplicate item

        Returns:
            True to continue, False to skip
        """
        # In non-interactive or batch mode, skip duplicates
        logger.info("Duplicate found - skipping in batch mode")
        return False

    def find_product_folders(self, path: Path) -> List[Path]:
        """
        Find all valid product folders.

        Args:
            path: Base path to search

        Returns:
            List of product folder paths
        """
        folders = []

        if path.is_dir():
            # Check if this is a product folder (has YAML config)
            yaml_files = list(path.glob("*.yml")) + list(path.glob("*.yaml"))
            if yaml_files:
                folders.append(path)
            else:
                # Search subdirectories
                for subdir in path.iterdir():
                    if subdir.is_dir() and not subdir.name.startswith("."):
                        yaml_files = list(subdir.glob("*.yml")) + list(subdir.glob("*.yaml"))
                        if yaml_files:
                            folders.append(subdir)

        return sorted(folders)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Publish products to MercadoLibre from local folders")

    parser.add_argument("--folder", type=str, help="Process a single product folder")

    parser.add_argument("--batch", action="store_true", help="Process all folders in the products directory")

    parser.add_argument("--dry-run", action="store_true", help="Preview without actually publishing")

    parser.add_argument("--no-duplicate-check", action="store_true", help="Skip duplicate checking")

    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        import logging

        logging.getLogger().setLevel(logging.DEBUG)

    # Initialize publisher
    publisher = ProductPublisher(dry_run=args.dry_run, check_duplicates=not args.no_duplicate_check)

    try:
        if args.folder:
            # Process single folder
            folder_path = Path(args.folder).resolve()
            if not folder_path.exists():
                logger.error(f"Folder not found: {folder_path}")
                sys.exit(1)

            success = publisher.publish_product(folder_path)
            sys.exit(0 if success else 1)

        elif args.batch:
            # Process all product folders
            folders = publisher.find_product_folders(Config.PRODUCTS_DIR)

            if not folders:
                logger.error(f"No product folders found in {Config.PRODUCTS_DIR}")
                sys.exit(1)

            results = publisher.publish_batch(folders)

            # Print summary
            logger.print_summary()

            # Save error report if there were errors
            if logger.errors:
                logger.save_error_report()

            # Exit with appropriate code
            sys.exit(0 if not results["failed"] else 1)

        else:
            # Interactive mode - list available products
            folders = publisher.find_product_folders(Config.PRODUCTS_DIR)

            if folders:
                print("\nAvailable product folders:")
                for i, folder in enumerate(folders, 1):
                    print(f"  {i}. {folder.name}")

                print("\nTo publish a product, use:")
                print(f"  python {sys.argv[0]} --folder <folder_path>")
                print("\nTo publish all products, use:")
                print(f"  python {sys.argv[0]} --batch")
            else:
                print(f"\nNo product folders found in {Config.PRODUCTS_DIR}")
                print("\nCreate a product folder with:")
                print("  - A YAML configuration file (product.yml)")
                print("  - Product images (JPG, PNG)")

    except KeyboardInterrupt:
        logger.warning("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.critical(f"Unexpected error: {str(e)}")
        sys.exit(1)
    finally:
        # Always print summary if any products were processed
        if logger.stats["products_processed"] > 0:
            logger.print_summary()


if __name__ == "__main__":
    main()
