"""Product data processing module with YAML support."""

import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any

from core.config import Config
from core.logger import logger


class ProductProcessor:
    """Process product data from YAML configuration files."""

    def __init__(self, api_client):
        """
        Initialize the product processor.

        Args:
            api_client: MercadoLibre API client instance
        """
        self.api_client = api_client

    def load_product_config(self, config_path: Path) -> Dict:
        """
        Load product configuration from YAML file.

        Args:
            config_path: Path to product.yml file

        Returns:
            Product configuration dictionary

        Raises:
            ValueError: If configuration is invalid
        """
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)

            if not config:
                raise ValueError("Empty configuration file")

            logger.debug(f"Loaded configuration from {config_path}")
            return config

        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML format: {str(e)}")
        except FileNotFoundError:
            raise ValueError(f"Configuration file not found: {config_path}")
        except Exception as e:
            raise ValueError(f"Failed to load configuration: {str(e)}")

    def validate_product_config(self, config: Dict) -> List[str]:
        """
        Validate product configuration.

        Args:
            config: Product configuration dictionary

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        # Required fields
        required_fields = ["title", "price", "available_quantity", "condition"]
        for field in required_fields:
            if field not in config:
                errors.append(f"Missing required field: {field}")

        # Validate title
        if "title" in config:
            if not isinstance(config["title"], str) or not config["title"].strip():
                errors.append("Title must be a non-empty string")
            elif len(config["title"]) > 60:
                errors.append("Title must be 60 characters or less")

        # Validate price
        if "price" in config:
            try:
                price = float(config["price"])
                if price <= 0:
                    errors.append("Price must be greater than 0")
            except (TypeError, ValueError):
                errors.append("Price must be a number")

        # Validate quantity
        if "available_quantity" in config:
            try:
                quantity = int(config["available_quantity"])
                if quantity <= 0:
                    errors.append("Available quantity must be greater than 0")
            except (TypeError, ValueError):
                errors.append("Available quantity must be an integer")

        # Validate condition
        if "condition" in config:
            valid_conditions = ["new", "used", "refurbished"]
            if config["condition"] not in valid_conditions:
                errors.append(f"Condition must be one of: {', '.join(valid_conditions)}")

        # Validate listing type if provided
        if "listing_type_id" in config:
            valid_types = ["gold_special", "gold_pro", "gold_premium", "free", "bronze", "silver"]
            if config["listing_type_id"] not in valid_types:
                logger.warning(f"Listing type '{config['listing_type_id']}' may not be valid")

        return errors

    def prepare_item_data(self, config: Dict, category_id: str, pictures: List[Dict]) -> Dict:
        """
        Prepare item data for MercadoLibre API.

        Args:
            config: Product configuration
            category_id: Category ID from prediction or config
            pictures: List of uploaded picture IDs

        Returns:
            Item data ready for API submission
        """
        # Base item data
        item_data = {
            "title": config["title"].strip(),
            "category_id": category_id,
            "price": float(config["price"]),
            "currency_id": Config.CURRENCY_ID,
            "available_quantity": int(config["available_quantity"]),
            "condition": config["condition"],
            "site_id": Config.SITE_ID,
            "pictures": pictures,
        }

        # Optional fields (Note: description is handled separately in MercadoLibre)
        optional_fields = {
            # 'description': 'description',  # Descriptions are added after item creation
            "warranty": "warranty",
            "listing_type_id": "listing_type_id",
            "video_id": "video_id",
            "accepts_mercadopago": "accepts_mercadopago",
        }

        for api_field, config_field in optional_fields.items():
            if config_field in config and config[config_field]:
                item_data[api_field] = config[config_field]

        # Set default for MercadoPago if not specified
        if "accepts_mercadopago" not in item_data:
            item_data["accepts_mercadopago"] = True

        # Handle attributes
        if "attributes" in config and isinstance(config["attributes"], list):
            item_data["attributes"] = self._prepare_attributes(config["attributes"])

        # Handle shipping (commented out - user needs to configure MercadoEnvios first)
        # if 'shipping' in config:
        #     item_data['shipping'] = self._prepare_shipping(config['shipping'])

        # Handle sale terms
        if "sale_terms" in config:
            item_data["sale_terms"] = self._prepare_sale_terms(config["sale_terms"])

        return item_data

    def _prepare_attributes(self, attributes: List[Dict]) -> List[Dict]:
        """
        Prepare product attributes for API.

        Args:
            attributes: List of attribute configurations

        Returns:
            Formatted attributes list
        """
        formatted = []

        for attr in attributes:
            if isinstance(attr, dict) and "id" in attr:
                formatted_attr = {"id": attr["id"]}

                # Handle different value formats
                if "value_name" in attr:
                    formatted_attr["value_name"] = str(attr["value_name"])
                elif "value_id" in attr:
                    formatted_attr["value_id"] = str(attr["value_id"])
                elif "value" in attr:
                    formatted_attr["value_name"] = str(attr["value"])

                formatted.append(formatted_attr)

        return formatted

    def _prepare_shipping(self, shipping_config: Dict) -> Dict:
        """
        Prepare shipping configuration.

        Args:
            shipping_config: Shipping configuration from YAML

        Returns:
            Formatted shipping data
        """
        shipping = {}

        if "mode" in shipping_config:
            shipping["mode"] = shipping_config["mode"]

        if "free_shipping" in shipping_config:
            shipping["free_shipping"] = bool(shipping_config["free_shipping"])

        if "local_pickup" in shipping_config:
            shipping["local_pick_up"] = bool(shipping_config["local_pickup"])

        if "methods" in shipping_config:
            shipping["free_methods"] = shipping_config["methods"]

        return shipping

    def _prepare_sale_terms(self, sale_terms: List[Dict]) -> List[Dict]:
        """
        Prepare sale terms (like warranty).

        Args:
            sale_terms: List of sale term configurations

        Returns:
            Formatted sale terms list
        """
        formatted = []

        for term in sale_terms:
            if isinstance(term, dict) and "id" in term and "value_name" in term:
                formatted.append({"id": term["id"], "value_name": str(term["value_name"])})

        return formatted

    def get_category_from_config(self, config: Dict) -> Optional[str]:
        """
        Get category ID from product configuration.

        Args:
            config: Product configuration

        Returns:
            Category ID if specified, None otherwise
        """
        return config.get("category_id")

    def predict_category(self, title: str) -> Optional[str]:
        """
        Predict category based on product title using MercadoLibre's category predictor.

        Args:
            title: Product title

        Returns:
            Category ID if predicted, None otherwise
        """
        try:
            response = self.api_client.predict_category(title)
            if response and isinstance(response, list) and len(response) > 0:
                # Return the first predicted category
                return response[0].get("category_id")
        except Exception as e:
            logger.warning(f"Failed to predict category: {e}")
        return None

    def enrich_with_category_attributes(self, item_data: Dict, category_id: str) -> Dict:
        """
        Enrich item data with required category attributes.

        Args:
            item_data: Base item data
            category_id: Category ID

        Returns:
            Enriched item data
        """
        try:
            # Get category attributes
            attributes = self.api_client.get_category_attributes(category_id)

            if not attributes:
                return item_data

            # Find required attributes not yet provided
            existing_attr_ids = {attr["id"] for attr in item_data.get("attributes", [])}

            required_attrs = [
                attr
                for attr in attributes
                if attr.get("tags", {}).get("required") and attr["id"] not in existing_attr_ids
            ]

            if required_attrs:
                logger.warning(f"Category {category_id} has {len(required_attrs)} required attributes not provided")
                for attr in required_attrs[:5]:  # Show first 5
                    logger.debug(f"  - {attr['name']} ({attr['id']})")

        except Exception as e:
            logger.debug(f"Could not enrich with category attributes: {str(e)}")

        return item_data

    def process_product_folder(self, folder_path: Path) -> Dict:
        """
        Process a complete product folder.

        Args:
            folder_path: Path to product folder

        Returns:
            Processed product data with configuration and validation results
        """
        result = {"folder": folder_path.name, "valid": False, "config": None, "errors": []}

        # Look for YAML configuration
        config_files = list(folder_path.glob("*.yml")) + list(folder_path.glob("*.yaml"))

        if not config_files:
            result["errors"].append("No YAML configuration file found")
            return result

        # Use first config file found (prioritize product.yml)
        config_path = next((f for f in config_files if f.stem == "product"), config_files[0])

        try:
            # Load configuration
            config = self.load_product_config(config_path)
            result["config"] = config

            # Validate configuration
            validation_errors = self.validate_product_config(config)
            if validation_errors:
                result["errors"].extend(validation_errors)
            else:
                result["valid"] = True

        except ValueError as e:
            result["errors"].append(str(e))

        return result

    def format_price_brl(self, price: float) -> str:
        """
        Format price in Brazilian Real format.

        Args:
            price: Price value

        Returns:
            Formatted price string
        """
        return f"R$ {price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
