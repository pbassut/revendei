"""Logging module for MercadoLibre Publisher."""

import logging
from datetime import datetime
from colorama import init, Fore, Style

# Initialize colorama for cross-platform colored terminal output
init(autoreset=True)

from core.config import Config


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color output."""

    COLORS = {
        "DEBUG": Fore.CYAN,
        "INFO": Fore.GREEN,
        "WARNING": Fore.YELLOW,
        "ERROR": Fore.RED,
        "CRITICAL": Fore.RED + Style.BRIGHT,
    }

    def format(self, record):
        """Format the log record with colors."""
        log_color = self.COLORS.get(record.levelname, "")
        record.levelname = f"{log_color}{record.levelname}{Style.RESET_ALL}"
        return super().format(record)


class PublishLogger:
    """Logger for product publishing activities."""

    def __init__(self, name="mercadolibre-publisher"):
        """Initialize the logger."""
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        # Clear existing handlers
        self.logger.handlers = []

        # File handler for detailed logs
        log_filename = f"publish_{datetime.now().strftime('%Y-%m-%d')}.log"
        log_path = Config.LOGS_DIR / log_filename

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(file_format)

        # Console handler with colors
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = ColoredFormatter("%(levelname)s: %(message)s")
        console_handler.setFormatter(console_format)

        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

        # Track statistics
        self.stats = {
            "products_processed": 0,
            "products_published": 0,
            "products_failed": 0,
            "products_skipped": 0,
            "images_uploaded": 0,
            "duplicates_found": 0,
        }

        # Track errors for summary
        self.errors = []

    def debug(self, message):
        """Log debug message."""
        self.logger.debug(message)

    def info(self, message):
        """Log info message."""
        self.logger.info(message)

    def warning(self, message):
        """Log warning message."""
        self.logger.warning(message)

    def error(self, message, product_name=None):
        """Log error message and track it."""
        self.logger.error(message)
        self.errors.append({"product": product_name, "error": message, "timestamp": datetime.now()})

    def critical(self, message):
        """Log critical message."""
        self.logger.critical(message)

    def log_product_start(self, product_name):
        """Log start of product processing."""
        self.info(f"{'=' * 50}")
        self.info(f"Processing product: {product_name}")
        self.stats["products_processed"] += 1

    def log_product_success(self, product_name, item_id):
        """Log successful product publication."""
        self.info(f"✓ Product published successfully!")
        self.info(f"  Item ID: {item_id}")
        self.info(f"  URL: https://www.mercadolivre.com.br/p/{item_id}")
        self.stats["products_published"] += 1

    def log_product_failed(self, product_name, error):
        """Log failed product publication."""
        self.error(f"✗ Failed to publish product: {error}", product_name)
        self.stats["products_failed"] += 1

    def log_product_skipped(self, product_name, reason):
        """Log skipped product."""
        self.warning(f"⊘ Product skipped: {reason}")
        self.stats["products_skipped"] += 1

    def log_duplicate_found(self, product_name, existing_id):
        """Log duplicate product found."""
        self.warning(f"Duplicate found: {product_name}")
        self.info(f"  Existing item ID: {existing_id}")
        self.stats["duplicates_found"] += 1

    def log_image_uploaded(self, image_name, image_id):
        """Log successful image upload."""
        self.debug(f"Image uploaded: {image_name} -> {image_id}")
        self.stats["images_uploaded"] += 1

    def log_dry_run(self, product_name, data):
        """Log dry run information."""
        self.info(f"[DRY RUN] Would publish: {product_name}")
        self.debug(f"Product data: {data}")

    def print_summary(self):
        """Print summary of the publishing session."""
        self.info("\n" + "=" * 60)
        self.info("PUBLISHING SUMMARY")
        self.info("=" * 60)
        self.info(f"Products processed: {self.stats['products_processed']}")
        self.info(f"  ✓ Published: {self.stats['products_published']}")
        self.info(f"  ✗ Failed: {self.stats['products_failed']}")
        self.info(f"  ⊘ Skipped: {self.stats['products_skipped']}")
        self.info(f"Images uploaded: {self.stats['images_uploaded']}")
        self.info(f"Duplicates found: {self.stats['duplicates_found']}")

        if self.errors:
            self.info("\nErrors encountered:")
            for error_info in self.errors[:5]:  # Show first 5 errors
                product = error_info["product"] or "Unknown"
                self.info(f"  - {product}: {error_info['error']}")

            if len(self.errors) > 5:
                self.info(f"  ... and {len(self.errors) - 5} more errors")
                self.info(f"Check log file for complete details")

        self.info("=" * 60)

    def save_error_report(self):
        """Save detailed error report to file."""
        if not self.errors:
            return

        report_filename = f"error_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        report_path = Config.LOGS_DIR / report_filename

        with open(report_path, "w", encoding="utf-8") as f:
            f.write("MercadoLibre Publisher - Error Report\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")

            for error_info in self.errors:
                f.write(f"Product: {error_info['product'] or 'Unknown'}\n")
                f.write(f"Time: {error_info['timestamp'].strftime('%H:%M:%S')}\n")
                f.write(f"Error: {error_info['error']}\n")
                f.write("-" * 40 + "\n")

        self.info(f"Error report saved: {report_path}")


# Create global logger instance
logger = PublishLogger()
