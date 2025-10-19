"""Configuration module for MercadoLibre Publisher."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)


class Config:
    """Application configuration."""

    # API Credentials
    ACCESS_TOKEN = os.getenv('ACCESS_TOKEN')
    REFRESH_TOKEN = os.getenv('REFRESH_TOKEN')
    CLIENT_ID = os.getenv('CLIENT_ID')
    CLIENT_SECRET = os.getenv('CLIENT_SECRET')
    USER_ID = os.getenv('USER_ID')

    # Marketplace Settings
    SITE_ID = os.getenv('SITE_ID', 'MLB')  # Default to Brazil
    CURRENCY_ID = os.getenv('CURRENCY_ID', 'BRL')

    # API URLs
    API_BASE_URL = os.getenv('API_BASE_URL', 'https://api.mercadolibre.com')
    AUTH_URL = os.getenv('AUTH_URL', 'https://api.mercadolibre.com/oauth/token')

    # Application Settings
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    RATE_LIMIT_DELAY = float(os.getenv('RATE_LIMIT_DELAY', '1'))
    DRY_RUN = os.getenv('DRY_RUN', 'false').lower() == 'true'
    CHECK_DUPLICATES = os.getenv('CHECK_DUPLICATES', 'true').lower() == 'true'

    # Directory Paths
    BASE_DIR = Path(__file__).parent.parent
    PRODUCTS_DIR = BASE_DIR / 'products'
    LOGS_DIR = BASE_DIR / 'logs'

    # Image Settings
    MAX_IMAGE_SIZE = 1920  # pixels
    MIN_IMAGE_SIZE = 40    # pixels
    ALLOWED_IMAGE_FORMATS = ('.jpg', '.jpeg', '.png')
    MAX_IMAGE_FILE_SIZE = 10 * 1024 * 1024  # 10MB

    # API Endpoints
    ENDPOINTS = {
        'items': f'{API_BASE_URL}/items',
        'pictures_upload': f'{API_BASE_URL}/pictures/items/upload',
        'domain_discovery': f'{API_BASE_URL}/sites/{SITE_ID}/domain_discovery/search',
        'user_items': f'{API_BASE_URL}/users/{USER_ID}/items/search',
        'item_search': f'{API_BASE_URL}/sites/{SITE_ID}/search',
        'categories': f'{API_BASE_URL}/categories',  # Fixed: removed site_id
        'refresh_token': AUTH_URL,
    }

    @classmethod
    def validate(cls):
        """Validate required configuration."""
        required = ['ACCESS_TOKEN', 'CLIENT_ID', 'CLIENT_SECRET', 'USER_ID']
        missing = []

        for field in required:
            if not getattr(cls, field):
                missing.append(field)

        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")

        # Create directories if they don't exist
        cls.PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)
        cls.LOGS_DIR.mkdir(parents=True, exist_ok=True)

        return True


# Validate configuration on import
Config.validate()