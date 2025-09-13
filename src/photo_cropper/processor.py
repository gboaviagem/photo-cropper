"""
Photo processing module for cropping and compressing images to meet specific requirements.
"""

from io import BytesIO
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageOps


class ImageProcessor:
    """
    Handles image processing operations to meet specific requirements:
    - JPEG format
    - ≤ 240 KB file size
    - 600x600 pixels (square aspect ratio)
    """

    TARGET_SIZE = (600, 600)
    MAX_FILE_SIZE = 240 * 1024  # 240 KB in bytes
    OUTPUT_FORMAT = "JPEG"
    INITIAL_QUALITY = 95
    MIN_QUALITY = 10

    def __init__(self):
        self.supported_formats = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}

    def is_supported_format(self, file_path: Path) -> bool:
        """Check if the file format is supported."""
        return file_path.suffix.lower() in self.supported_formats

    def load_image(self, file_path: Path) -> Image.Image:
        """
        Load and validate an image file.

        Args:
            file_path: Path to the image file

        Returns:
            PIL Image object

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is not supported or image is invalid
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Image file not found: {file_path}")

        if not self.is_supported_format(file_path):
            raise ValueError(f"Unsupported file format: {file_path.suffix}")

        try:
            with Image.open(file_path) as img:
                # Convert to RGB if necessary (handles PNG with transparency, etc.)
                if img.mode != "RGB":
                    img = img.convert("RGB")
                # Apply EXIF orientation
                img = ImageOps.exif_transpose(img)
                return img.copy()
        except Exception as e:
            raise ValueError(f"Invalid or corrupted image file: {e}")

    def crop_to_square(
        self, image: Image.Image, crop_method: str = "center"
    ) -> Image.Image:
        """
        Crop image to square aspect ratio.

        Args:
            image: PIL Image object
            crop_method: Method for cropping ('center', 'top', 'bottom')

        Returns:
            Cropped square image
        """
        width, height = image.size

        if width == height:
            return image

        # Determine the size of the square (minimum dimension)
        square_size = min(width, height)

        if crop_method == "center":
            left = (width - square_size) // 2
            top = (height - square_size) // 2
        elif crop_method == "top":
            left = (width - square_size) // 2
            top = 0
        elif crop_method == "bottom":
            left = (width - square_size) // 2
            top = height - square_size
        else:
            raise ValueError(f"Invalid crop method: {crop_method}")

        right = left + square_size
        bottom = top + square_size

        return image.crop((left, top, right, bottom))

    def resize_image(
        self, image: Image.Image, size: Tuple[int, int] = None
    ) -> Image.Image:
        """
        Resize image to target dimensions.

        Args:
            image: PIL Image object
            size: Target size tuple (width, height). Defaults to TARGET_SIZE

        Returns:
            Resized image
        """
        if size is None:
            size = self.TARGET_SIZE

        return image.resize(size, Image.Resampling.LANCZOS)

    def compress_to_target_size(
        self, image: Image.Image, max_size: int = None
    ) -> bytes:
        """
        Compress image to meet file size requirements.

        Args:
            image: PIL Image object
            max_size: Maximum file size in bytes. Defaults to MAX_FILE_SIZE

        Returns:
            Compressed image data as bytes

        Raises:
            ValueError: If image cannot be compressed to target size
        """
        if max_size is None:
            max_size = self.MAX_FILE_SIZE

        quality = self.INITIAL_QUALITY

        while quality >= self.MIN_QUALITY:
            buffer = BytesIO()
            image.save(
                buffer, format=self.OUTPUT_FORMAT, quality=quality, optimize=True
            )
            size = buffer.tell()

            if size <= max_size:
                return buffer.getvalue()

            # Reduce quality for next iteration
            quality -= 5

        # If we can't achieve target size, try with minimum quality
        buffer = BytesIO()
        image.save(
            buffer, format=self.OUTPUT_FORMAT, quality=self.MIN_QUALITY, optimize=True
        )
        final_size = buffer.tell()

        if final_size <= max_size:
            return buffer.getvalue()

        raise ValueError(
            f"Cannot compress image to target size of {max_size} bytes. "
            f"Minimum achievable size: {final_size} bytes"
        )

    def get_image_info(self, file_path: Path) -> dict:
        """
        Get information about an image file.

        Args:
            file_path: Path to the image file

        Returns:
            Dictionary with image information
        """
        if not file_path.exists():
            return {"error": "File not found"}

        try:
            with Image.open(file_path) as img:
                file_size = file_path.stat().st_size
                return {
                    "path": str(file_path),
                    "format": img.format,
                    "mode": img.mode,
                    "size": img.size,
                    "width": img.width,
                    "height": img.height,
                    "file_size": file_size,
                    "file_size_kb": round(file_size / 1024, 2),
                }
        except Exception as e:
            return {"error": f"Cannot read image: {e}"}

    def process_image(
        self, input_path: Path, output_path: Path, crop_method: str = "center"
    ) -> dict:
        """
        Complete image processing pipeline.

        Args:
            input_path: Path to input image
            output_path: Path for output image
            crop_method: Cropping method ('center', 'top', 'bottom')

        Returns:
            Dictionary with processing results and statistics
        """
        try:
            # Load image
            image = self.load_image(input_path)
            original_info = self.get_image_info(input_path)

            # Process image
            cropped = self.crop_to_square(image, crop_method)
            resized = self.resize_image(cropped)
            compressed_data = self.compress_to_target_size(resized)

            # Save processed image
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(compressed_data)

            # Get final image info
            final_info = self.get_image_info(output_path)

            return {
                "success": True,
                "input_path": str(input_path),
                "output_path": str(output_path),
                "original": original_info,
                "processed": final_info,
                "crop_method": crop_method,
                "meets_requirements": self._check_requirements(final_info),
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "input_path": str(input_path),
                "output_path": str(output_path),
            }

    def _check_requirements(self, image_info: dict) -> dict:
        """
        Check if processed image meets all requirements.

        Args:
            image_info: Image information dictionary

        Returns:
            Dictionary with requirement compliance status
        """
        if "error" in image_info:
            return {"error": image_info["error"]}

        checks = {
            "is_jpeg": image_info.get("format") == "JPEG",
            "is_square": image_info.get("width") == image_info.get("height"),
            "is_600x600": (
                image_info.get("width") == 600 and image_info.get("height") == 600
            ),
            "size_under_240kb": image_info.get("file_size", 0) <= self.MAX_FILE_SIZE,
        }

        checks["all_requirements_met"] = all(checks.values())

        return checks
