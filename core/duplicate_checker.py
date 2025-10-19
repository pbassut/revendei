"""Duplicate checking module for MercadoLibre Publisher."""
from typing import List, Dict, Optional, Tuple
from difflib import SequenceMatcher

from core.logger import logger


class DuplicateChecker:
    """Check for duplicate products before publishing."""

    def __init__(self, api_client):
        """
        Initialize the duplicate checker.

        Args:
            api_client: MercadoLibre API client instance
        """
        self.api_client = api_client
        self.user_items_cache = None

    def check_duplicate(
        self,
        title: str,
        fuzzy_match: bool = True,
        similarity_threshold: float = 0.85
    ) -> Tuple[bool, Optional[Dict]]:
        """
        Check if a product already exists.

        Args:
            title: Product title to check
            fuzzy_match: Enable fuzzy matching for similar titles
            similarity_threshold: Minimum similarity score (0-1) for fuzzy matching

        Returns:
            Tuple of (is_duplicate, matching_item)
        """
        # Get user's active items
        user_items = self._get_user_items()

        # Check exact match first
        for item in user_items:
            if item.get('title', '').lower() == title.lower():
                logger.log_duplicate_found(title, item['id'])
                return True, item

        # Check fuzzy match if enabled
        if fuzzy_match:
            for item in user_items:
                similarity = self._calculate_similarity(title, item.get('title', ''))
                if similarity >= similarity_threshold:
                    logger.info(f"Found similar product (similarity: {similarity:.1%})")
                    logger.log_duplicate_found(title, item['id'])
                    return True, item

        # Note: Marketplace search removed due to permission issues (403)
        # The user's own items check above is sufficient for duplicate detection

        return False, None

    def check_duplicates_batch(
        self,
        products: List[Dict],
        fuzzy_match: bool = True
    ) -> Dict[str, Dict]:
        """
        Check multiple products for duplicates.

        Args:
            products: List of product configurations
            fuzzy_match: Enable fuzzy matching

        Returns:
            Dictionary mapping product titles to duplicate info
        """
        duplicates = {}

        # Cache user items for batch processing
        self._get_user_items(force_refresh=True)

        for product in products:
            title = product.get('title', '')
            if title:
                is_duplicate, matching_item = self.check_duplicate(title, fuzzy_match)
                if is_duplicate:
                    duplicates[title] = {
                        'is_duplicate': True,
                        'matching_item_id': matching_item.get('id'),
                        'matching_item_title': matching_item.get('title'),
                        'matching_item_price': matching_item.get('price'),
                        'matching_item_url': matching_item.get('permalink')
                    }

        if duplicates:
            logger.warning(f"Found {len(duplicates)} potential duplicate(s)")

        return duplicates

    def _get_user_items(self, force_refresh: bool = False) -> List[Dict]:
        """
        Get user's items with caching (all statuses).

        Args:
            force_refresh: Force refresh of cached items

        Returns:
            List of user's items
        """
        if self.user_items_cache is None or force_refresh:
            logger.debug("Fetching user's items...")
            # Get all items regardless of status to check against all existing products
            self.user_items_cache = self.api_client.get_my_items(status=None, limit=1000)
            logger.debug(f"Found {len(self.user_items_cache)} items")

        return self.user_items_cache

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two strings.

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score between 0 and 1
        """
        # Normalize texts
        text1 = text1.lower().strip()
        text2 = text2.lower().strip()

        # Use SequenceMatcher for similarity
        return SequenceMatcher(None, text1, text2).ratio()

    def find_similar_products(
        self,
        title: str,
        limit: int = 5
    ) -> List[Dict]:
        """
        Find products with similar titles.

        Args:
            title: Product title to search for
            limit: Maximum number of similar products to return

        Returns:
            List of similar products with similarity scores
        """
        similar_products = []

        # Get user's items
        user_items = self._get_user_items()

        # Calculate similarity for each item
        for item in user_items:
            item_title = item.get('title', '')
            similarity = self._calculate_similarity(title, item_title)

            if similarity > 0.5:  # Only include somewhat similar items
                similar_products.append({
                    'id': item['id'],
                    'title': item_title,
                    'price': item.get('price'),
                    'similarity': similarity,
                    'url': item.get('permalink')
                })

        # Sort by similarity and return top matches
        similar_products.sort(key=lambda x: x['similarity'], reverse=True)
        return similar_products[:limit]

    def suggest_action(
        self,
        product_title: str,
        duplicate_item: Dict
    ) -> str:
        """
        Suggest action for handling duplicate.

        Args:
            product_title: New product title
            duplicate_item: Existing duplicate item

        Returns:
            Suggested action string
        """
        # Compare titles
        similarity = self._calculate_similarity(
            product_title,
            duplicate_item.get('title', '')
        )

        if similarity >= 0.95:
            # Almost exact match
            return "SKIP - Product already exists with nearly identical title"
        elif similarity >= 0.85:
            # Very similar
            return "REVIEW - Similar product exists, consider updating existing listing"
        else:
            # Somewhat similar
            return "REVIEW - Potentially related product exists"

    def generate_duplicate_report(self, duplicates: Dict[str, Dict]) -> str:
        """
        Generate a formatted duplicate report.

        Args:
            duplicates: Dictionary of duplicate findings

        Returns:
            Formatted report string
        """
        if not duplicates:
            return "No duplicates found."

        report = ["DUPLICATE CHECK REPORT", "=" * 50, ""]

        for title, info in duplicates.items():
            report.append(f"Product: {title}")
            report.append(f"  Matching Item ID: {info['matching_item_id']}")
            report.append(f"  Existing Title: {info['matching_item_title']}")
            report.append(f"  Existing Price: R$ {info['matching_item_price']:.2f}")

            if info.get('matching_item_url'):
                report.append(f"  URL: {info['matching_item_url']}")

            report.append("")

        report.append(f"Total duplicates found: {len(duplicates)}")
        return "\n".join(report)