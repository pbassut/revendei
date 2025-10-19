"""MercadoLibre API client module."""

import time
import json
import requests
from typing import Dict, List, Optional, Any
from pathlib import Path

from core.config import Config
from core.logger import logger


class MercadoLibreAPIError(Exception):
    """Custom exception for MercadoLibre API errors."""

    pass


class MercadoLibreAPI:
    """MercadoLibre API client."""

    def __init__(self):
        """Initialize the API client."""
        self.access_token = Config.ACCESS_TOKEN
        self.refresh_token = Config.REFRESH_TOKEN
        self.user_id = Config.USER_ID
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def _make_request(
        self,
        method: str,
        url: str,
        data: Optional[Dict] = None,
        files: Optional[Dict] = None,
        retry_count: int = 0,
    ) -> Dict:
        """
        Make an API request with retry logic.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            url: API endpoint URL
            data: JSON data for request body
            files: Files for multipart upload
            retry_count: Current retry attempt

        Returns:
            API response as dictionary

        Raises:
            MercadoLibreAPIError: If request fails after retries
        """
        # Remove Content-Type for multipart requests
        headers = self.headers.copy()
        if files:
            headers.pop("Content-Type", None)

        try:
            # Rate limiting
            time.sleep(Config.RATE_LIMIT_DELAY)

            # Make request
            if files:
                response = self.session.request(method=method, url=url, files=files, headers=headers)
            else:
                response = self.session.request(method=method, url=url, json=data, headers=headers)

            # Check for token expiration
            if response.status_code == 401 and retry_count == 0:
                logger.info("Access token expired, refreshing...")
                self._refresh_access_token()
                return self._make_request(method, url, data, files, retry_count + 1)

            # Rate limit handling
            if response.status_code == 429:
                wait_time = int(response.headers.get("Retry-After", 60))
                logger.warning(f"Rate limit hit. Waiting {wait_time} seconds...")
                time.sleep(wait_time)
                return self._make_request(method, url, data, files, retry_count + 1)

            # Check for client errors (4xx) - these should NOT be retried
            if 400 <= response.status_code < 500:
                error_msg = f"{response.status_code} Client Error: {response.reason} for url: {url}"
                logger.error(error_msg)

                # Try to get error details from response
                try:
                    error_details = response.json()
                    if error_details:
                        logger.error(f"Error details: {json.dumps(error_details, indent=2)}")
                except:
                    pass

                # Don't retry client errors - raise immediately
                response.raise_for_status()

            # For server errors (5xx) or other errors, raise and allow retry
            response.raise_for_status()

            # Return JSON response
            return response.json() if response.text else {}

        except requests.exceptions.HTTPError as e:
            # Check if it's a client error (4xx) - don't retry these
            if e.response and 400 <= e.response.status_code < 500:
                logger.error(f"Client error (not retrying): {str(e)}")
                raise MercadoLibreAPIError(str(e))

            # For server errors or other HTTP errors, continue with retry logic
            if retry_count < Config.MAX_RETRIES:
                wait_time = 2**retry_count  # Exponential backoff
                logger.warning(f"Request failed, retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                return self._make_request(method, url, data, files, retry_count + 1)

            error_msg = f"API request failed after {Config.MAX_RETRIES} retries: {str(e)}"
            logger.error(error_msg)
            raise MercadoLibreAPIError(error_msg)

        except requests.exceptions.RequestException as e:
            if retry_count < Config.MAX_RETRIES:
                logger.error(e)
                wait_time = 2**retry_count  # Exponential backoff
                logger.warning(f"Request failed, retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                return self._make_request(method, url, data, files, retry_count + 1)

            error_msg = f"API request failed after {Config.MAX_RETRIES} retries: {str(e)}"
            logger.error(error_msg)
            raise MercadoLibreAPIError(error_msg)

    def _refresh_access_token(self):
        """Refresh the access token using refresh token."""
        data = {
            "grant_type": "refresh_token",
            "client_id": Config.CLIENT_ID,
            "client_secret": Config.CLIENT_SECRET,
            "refresh_token": self.refresh_token,
        }

        try:
            response = requests.post(Config.AUTH_URL, data=data)
            response.raise_for_status()
            token_data = response.json()

            # Update tokens
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token", self.refresh_token)

            # Update headers
            self.headers["Authorization"] = f"Bearer {self.access_token}"
            self.session.headers.update(self.headers)

            logger.info("Access token refreshed successfully")

            # Optionally update .env file with new tokens
            self._update_env_tokens()

        except requests.exceptions.RequestException as e:
            error_msg = f"Failed to refresh access token: {str(e)}"
            logger.error(error_msg)
            raise MercadoLibreAPIError(error_msg)

    def _update_env_tokens(self):
        """Update tokens in .env file."""
        env_path = Config.BASE_DIR / ".env"
        if env_path.exists():
            with open(env_path, "r") as f:
                lines = f.readlines()

            with open(env_path, "w") as f:
                for line in lines:
                    if line.startswith("ACCESS_TOKEN="):
                        f.write(f"ACCESS_TOKEN={self.access_token}\n")
                    elif line.startswith("REFRESH_TOKEN="):
                        f.write(f"REFRESH_TOKEN={self.refresh_token}\n")
                    else:
                        f.write(line)

    def upload_image(self, image_path: Path) -> Dict:
        """
        Upload an image to MercadoLibre.

        Args:
            image_path: Path to the image file

        Returns:
            Upload response with image ID
        """
        url = Config.ENDPOINTS["pictures_upload"]

        # Determine content type based on file extension
        content_type = "image/jpeg"
        if image_path.suffix.lower() in [".png"]:
            content_type = "image/png"

        # Read file content into memory to allow retries
        with open(image_path, "rb") as image_file:
            file_content = image_file.read()

        # Make the upload request directly without using _make_request
        # to avoid issues with file handles and retries
        try:
            headers = {"Authorization": f"Bearer {self.access_token}"}
            files = {"file": (image_path.name, file_content, content_type)}

            response = requests.post(url, files=files, headers=headers)
            response.raise_for_status()
            result = response.json()

            if result.get("id"):
                logger.log_image_uploaded(image_path.name, result["id"])
            else:
                logger.error(f"Failed to upload image: {image_path.name}")

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Image upload failed: {str(e)}")
            raise MercadoLibreAPIError(f"Failed to upload image: {str(e)}")

    def create_item(self, item_data: Dict) -> Dict:
        """
        Create a new item listing.

        Args:
            item_data: Item data dictionary

        Returns:
            Created item response
        """
        url = Config.ENDPOINTS["items"]

        try:
            response = self._make_request("POST", url, data=item_data)

            if response.get("id"):
                logger.log_product_success(item_data.get("title"), response["id"])
            else:
                error_msg = response.get("message", "Unknown error")
                logger.log_product_failed(item_data.get("title"), error_msg)

            return response

        except MercadoLibreAPIError as e:
            # Try to get more details about the error
            try:
                headers = {"Authorization": f"Bearer {self.access_token}"}
                raw_response = requests.post(url, json=item_data, headers=headers)
                error_details = raw_response.json()

                logger.error(f"Item creation failed with details:")
                logger.error(f"  Message: {error_details.get('message', 'Unknown')}")
                if error_details.get("cause"):
                    logger.error(f"  Cause: {error_details.get('cause')}")
                if error_details.get("error"):
                    logger.error(f"  Error: {error_details.get('error')}")

                return error_details

            except:
                raise e

    def search_items(self, query: str, limit: int = 50) -> List[Dict]:
        """
        Search for items in the marketplace.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching items
        """
        url = Config.ENDPOINTS["item_search"]
        params = {"q": query, "limit": limit}

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            result = response.json()
            return result.get("results", [])

        except requests.exceptions.RequestException as e:
            logger.error(f"Item search failed: {str(e)}")
            return []

    def get_my_items(self, status: str = None, limit: int = 100) -> List[Dict]:
        """
        Get user's items with full details.

        Args:
            status: Item status filter
            limit: Maximum number of results

        Returns:
            List of user's items with details
        """
        url = Config.ENDPOINTS["user_items"]
        params = {"limit": limit}
        # Only add status filter if specified
        if status:
            params["status"] = status

        try:
            # First get list of item IDs
            response = self.session.get(url, params=params)
            response.raise_for_status()
            result = response.json()
            item_ids = result.get("results", [])

            if not item_ids:
                return []

            # Fetch full details for all items in batch (max 20 per request)
            all_items = []
            for i in range(0, len(item_ids), 20):
                batch_ids = item_ids[i : i + 20]
                ids_param = ",".join(batch_ids)

                items_url = f"{Config.ENDPOINTS['items']}?ids={ids_param}"
                items_response = self.session.get(items_url)
                items_response.raise_for_status()
                items_data = items_response.json()

                # Extract item bodies from response
                for item in items_data:
                    if item.get("code") == 200 and item.get("body"):
                        all_items.append(item["body"])

            return all_items

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get user items: {str(e)}")
            return []

    def get_item(self, item_id: str) -> Dict:
        """
        Get details of a specific item.

        Args:
            item_id: Item ID

        Returns:
            Item details
        """
        url = f"{Config.ENDPOINTS['items']}/{item_id}"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get item {item_id}: {str(e)}")
            return {}

    def get_category_attributes(self, category_id: str) -> List[Dict]:
        """
        Get required and optional attributes for a category.

        Args:
            category_id: Category ID

        Returns:
            List of category attributes
        """
        url = f"{Config.ENDPOINTS['categories']}/{category_id}/attributes"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get category attributes: {str(e)}")
            return []

    def validate_item(self, item_data: Dict) -> Dict:
        """
        Validate item data before publishing.

        Args:
            item_data: Item data to validate

        Returns:
            Validation response
        """
        url = f"{Config.ENDPOINTS['items']}/validate"

        try:
            response = self.session.post(url, json=item_data)
            if response.status_code == 204:
                return {"valid": True}
            else:
                return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Item validation failed: {str(e)}")
            return {"valid": False, "error": str(e)}

    def get_categories(self, site_id: str = "MLB") -> List[Dict]:
        """
        Get top-level categories from MercadoLibre API for a specific site.

        Args:
            site_id: Site ID (default: MLB for Brazil)

        Returns:
            List of category dictionaries with id and name
        """
        url = f"https://api.mercadolibre.com/sites/{site_id}/categories"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            categories = response.json()

            logger.info(f"Fetched {len(categories)} top-level categories for site {site_id}")

            return categories

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get categories: {str(e)}")
            return []

    def get_children_categories(self, category_id: str) -> Dict:
        """
        Get child-level categories from MercadoLibre API.

        Args:
            category_id: The parent category ID to get children categories for

        Returns:
            Dictionary with category details including children_categories list
        """
        url = f"https://api.mercadolibre.com/categories/{category_id}"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            category_data = response.json()

            # Extract relevant information
            result = {
                "id": category_data.get("id"),
                "name": category_data.get("name"),
                "children_categories": category_data.get("children_categories", []),
                "path_from_root": category_data.get("path_from_root", []),
                "total_items_in_this_category": category_data.get("total_items_in_this_category", 0),
            }

            logger.info(f"Category {category_id} has {len(result['children_categories'])} children categories")

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get children categories for {category_id}: {str(e)}")
            return {
                "id": category_id,
                "name": "Unknown",
                "children_categories": [],
                "path_from_root": [],
                "total_items_in_this_category": 0,
            }
