"""Image handling module for MercadoLibre Publisher."""
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from PIL import Image

from core.config import Config
from core.logger import logger


class ImageHandler:
    """Handle image validation, processing, and upload."""

    def __init__(self, api_client):
        """
        Initialize the image handler.

        Args:
            api_client: MercadoLibre API client instance
        """
        self.api_client = api_client

    def find_images(self, product_dir: Path) -> List[Path]:
        """
        Find all valid image files in a product directory.

        Args:
            product_dir: Path to product directory

        Returns:
            List of image file paths
        """
        images = []

        for ext in Config.ALLOWED_IMAGE_FORMATS:
            images.extend(product_dir.glob(f'*{ext}'))
            images.extend(product_dir.glob(f'*{ext.upper()}'))

        # Sort images by name for consistent ordering
        images.sort(key=lambda x: x.name)

        if images:
            logger.info(f"Found {len(images)} image(s) in {product_dir.name}")
        else:
            logger.warning(f"No images found in {product_dir.name}")

        return images

    def validate_image(self, image_path: Path) -> Tuple[bool, Optional[str]]:
        """
        Validate an image file.

        Args:
            image_path: Path to image file

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check file exists
        if not image_path.exists():
            return False, "File does not exist"

        # Check file size
        file_size = image_path.stat().st_size
        if file_size > Config.MAX_IMAGE_FILE_SIZE:
            size_mb = file_size / (1024 * 1024)
            return False, f"File size ({size_mb:.1f}MB) exceeds maximum (10MB)"

        # Check image format and dimensions
        try:
            with Image.open(image_path) as img:
                # Check dimensions
                width, height = img.size
                if width < Config.MIN_IMAGE_SIZE or height < Config.MIN_IMAGE_SIZE:
                    return False, f"Image too small ({width}x{height}). Minimum: {Config.MIN_IMAGE_SIZE}x{Config.MIN_IMAGE_SIZE}"

                # Large images will be automatically resized, so just log a debug message
                if width > Config.MAX_IMAGE_SIZE or height > Config.MAX_IMAGE_SIZE:
                    logger.debug(f"Image {image_path.name} ({width}x{height}) will be resized to fit within {Config.MAX_IMAGE_SIZE}x{Config.MAX_IMAGE_SIZE}")

                # Check color mode
                if img.mode == 'CMYK':
                    logger.debug(f"Image {image_path.name} is CMYK, will be converted to RGB")

                return True, None

        except Exception as e:
            return False, f"Failed to open image: {str(e)}"

    def process_image(self, image_path: Path, output_dir: Optional[Path] = None) -> Path:
        """
        Process an image (resize if needed, convert color mode).

        Args:
            image_path: Path to original image
            output_dir: Optional output directory for processed image

        Returns:
            Path to processed image (may be the same as input)
        """
        try:
            with Image.open(image_path) as img:
                modified = False

                # Convert CMYK to RGB
                if img.mode == 'CMYK':
                    img = img.convert('RGB')
                    modified = True
                    logger.debug(f"Converted {image_path.name} from CMYK to RGB")

                # Resize if too large
                width, height = img.size
                if width > Config.MAX_IMAGE_SIZE or height > Config.MAX_IMAGE_SIZE:
                    # Calculate new size maintaining aspect ratio
                    ratio = min(Config.MAX_IMAGE_SIZE / width, Config.MAX_IMAGE_SIZE / height)
                    new_width = int(width * ratio)
                    new_height = int(height * ratio)

                    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    modified = True
                    logger.debug(f"Resized {image_path.name} from {width}x{height} to {new_width}x{new_height}")

                # Save if modified
                if modified:
                    if output_dir:
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_path = output_dir / image_path.name
                    else:
                        # Create temp file
                        output_path = image_path.parent / f"temp_{image_path.name}"

                    # Save with optimization
                    img.save(output_path, quality=95, optimize=True)
                    logger.debug(f"Processed image saved: {output_path.name}")
                    return output_path

                return image_path

        except Exception as e:
            logger.error(f"Failed to process image {image_path.name}: {str(e)}")
            return image_path

    def upload_images(self, image_paths: List[Path], dry_run: bool = False) -> List[Dict]:
        """
        Upload multiple images to MercadoLibre.

        Args:
            image_paths: List of image file paths
            dry_run: If True, don't actually upload

        Returns:
            List of upload responses with image IDs
        """
        uploaded_images = []

        for image_path in image_paths:
            # Validate image
            is_valid, error_msg = self.validate_image(image_path)
            if not is_valid:
                logger.warning(f"Skipping invalid image {image_path.name}: {error_msg}")
                continue

            # Process image if needed
            processed_path = self.process_image(image_path)

            try:
                if dry_run:
                    # Simulate upload in dry run mode
                    logger.info(f"[DRY RUN] Would upload image: {processed_path.name}")
                    uploaded_images.append({
                        'id': f'DRY_RUN_{processed_path.stem}',
                        'source': processed_path.name
                    })
                else:
                    # Upload image
                    logger.info(f"Uploading image: {processed_path.name}")
                    response = self.api_client.upload_image(processed_path)

                    if response.get('id'):
                        uploaded_images.append({
                            'id': response['id'],
                            'source': processed_path.name,
                            'variations': response.get('variations', [])
                        })
                    else:
                        logger.error(f"Failed to upload {processed_path.name}: No ID returned")

            finally:
                # Clean up temp file if created
                if processed_path != image_path and 'temp_' in processed_path.name:
                    try:
                        processed_path.unlink()
                    except:
                        pass

        logger.info(f"Successfully uploaded {len(uploaded_images)}/{len(image_paths)} images")
        return uploaded_images

    def prepare_pictures_data(self, uploaded_images: List[Dict]) -> List[Dict]:
        """
        Prepare pictures data for item creation.

        Args:
            uploaded_images: List of uploaded image responses

        Returns:
            List of picture dictionaries for API
        """
        pictures = []

        for img in uploaded_images:
            if img.get('id'):
                pictures.append({'id': img['id']})

        return pictures

    def validate_product_images(self, product_dir: Path) -> Tuple[bool, str]:
        """
        Validate all images in a product directory.

        Args:
            product_dir: Path to product directory

        Returns:
            Tuple of (all_valid, validation_message)
        """
        images = self.find_images(product_dir)

        if not images:
            return False, "No images found in product directory"

        invalid_images = []
        images_to_resize = []

        for image_path in images:
            is_valid, error_msg = self.validate_image(image_path)
            if not is_valid:
                invalid_images.append(f"{image_path.name}: {error_msg}")
            else:
                # Check if image will be resized
                try:
                    with Image.open(image_path) as img:
                        width, height = img.size
                        if width > Config.MAX_IMAGE_SIZE or height > Config.MAX_IMAGE_SIZE:
                            images_to_resize.append(f"{image_path.name} ({width}x{height})")
                except:
                    pass

        if invalid_images:
            error_details = '\n  '.join(invalid_images)
            return False, f"Invalid images found:\n  {error_details}"

        msg = f"All {len(images)} images are valid"
        if images_to_resize:
            resize_details = ', '.join(images_to_resize)
            msg += f" (will auto-resize: {resize_details})"

        return True, msg

    def get_image_info(self, image_path: Path) -> Dict:
        """
        Get information about an image.

        Args:
            image_path: Path to image file

        Returns:
            Dictionary with image information
        """
        try:
            with Image.open(image_path) as img:
                return {
                    'filename': image_path.name,
                    'size_bytes': image_path.stat().st_size,
                    'size_mb': image_path.stat().st_size / (1024 * 1024),
                    'dimensions': f"{img.width}x{img.height}",
                    'format': img.format,
                    'mode': img.mode
                }
        except Exception as e:
            return {
                'filename': image_path.name,
                'error': str(e)
            }