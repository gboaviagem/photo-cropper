"""
Tests for the ImageProcessor class.
"""

import tempfile
from pathlib import Path

import pytest
from PIL import Image

from photo_cropper.processor import ImageProcessor


class TestImageProcessor:
    """Test cases for ImageProcessor class."""

    @pytest.fixture
    def processor(self):
        """Create ImageProcessor instance."""
        return ImageProcessor()

    @pytest.fixture
    def sample_image(self):
        """Create a sample test image."""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            # Create a 800x600 RGB image
            img = Image.new("RGB", (800, 600), color="red")
            img.save(f.name, "JPEG")
            yield Path(f.name)
            # Clean up
            Path(f.name).unlink(missing_ok=True)

    @pytest.fixture
    def square_image(self):
        """Create a square test image."""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            # Create a 400x400 RGB image
            img = Image.new("RGB", (400, 400), color="blue")
            img.save(f.name, "JPEG")
            yield Path(f.name)
            # Clean up
            Path(f.name).unlink(missing_ok=True)

    @pytest.fixture
    def png_image(self):
        """Create a PNG test image with transparency."""
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            # Create a 300x200 RGBA image
            img = Image.new("RGBA", (300, 200), color=(255, 0, 0, 128))
            img.save(f.name, "PNG")
            yield Path(f.name)
            # Clean up
            Path(f.name).unlink(missing_ok=True)

    def test_is_supported_format(self, processor):
        """Test file format support detection."""
        assert processor.is_supported_format(Path("test.jpg"))
        assert processor.is_supported_format(Path("test.jpeg"))
        assert processor.is_supported_format(Path("test.png"))
        assert processor.is_supported_format(Path("test.bmp"))
        assert processor.is_supported_format(Path("test.tiff"))
        assert processor.is_supported_format(Path("test.webp"))

        assert not processor.is_supported_format(Path("test.txt"))
        assert not processor.is_supported_format(Path("test.gif"))
        assert not processor.is_supported_format(Path("test.pdf"))

    def test_load_image_success(self, processor, sample_image):
        """Test successful image loading."""
        img = processor.load_image(sample_image)
        assert isinstance(img, Image.Image)
        assert img.mode == "RGB"
        assert img.size == (800, 600)

    def test_load_image_not_found(self, processor):
        """Test loading non-existent image."""
        with pytest.raises(FileNotFoundError):
            processor.load_image(Path("nonexistent.jpg"))

    def test_load_image_unsupported_format(self, processor):
        """Test loading unsupported file format."""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"not an image")
            f.flush()

            with pytest.raises(ValueError, match="Unsupported file format"):
                processor.load_image(Path(f.name))

            Path(f.name).unlink()

    def test_load_png_with_transparency(self, processor, png_image):
        """Test loading PNG with transparency converts to RGB."""
        img = processor.load_image(png_image)
        assert img.mode == "RGB"
        assert img.size == (300, 200)

    def test_crop_to_square_center(self, processor):
        """Test center cropping to square."""
        # Create rectangular image
        img = Image.new("RGB", (800, 600), color="red")
        cropped = processor.crop_to_square(img, "center")

        assert cropped.size == (600, 600)  # Square with minimum dimension
        assert isinstance(cropped, Image.Image)

    def test_crop_to_square_top(self, processor):
        """Test top cropping to square."""
        img = Image.new("RGB", (600, 800), color="green")
        cropped = processor.crop_to_square(img, "top")

        assert cropped.size == (600, 600)

    def test_crop_to_square_bottom(self, processor):
        """Test bottom cropping to square."""
        img = Image.new("RGB", (600, 800), color="blue")
        cropped = processor.crop_to_square(img, "bottom")

        assert cropped.size == (600, 600)

    def test_crop_to_square_already_square(self, processor):
        """Test cropping image that's already square."""
        img = Image.new("RGB", (500, 500), color="yellow")
        cropped = processor.crop_to_square(img, "center")

        assert cropped.size == (500, 500)
        assert cropped is img  # Should return same image

    def test_crop_invalid_method(self, processor):
        """Test invalid cropping method."""
        img = Image.new("RGB", (800, 600), color="red")

        with pytest.raises(ValueError, match="Invalid crop method"):
            processor.crop_to_square(img, "invalid")

    def test_resize_image(self, processor):
        """Test image resizing."""
        img = Image.new("RGB", (400, 400), color="purple")
        resized = processor.resize_image(img)

        assert resized.size == (600, 600)
        assert isinstance(resized, Image.Image)

    def test_resize_image_custom_size(self, processor):
        """Test image resizing with custom size."""
        img = Image.new("RGB", (400, 400), color="purple")
        resized = processor.resize_image(img, (300, 300))

        assert resized.size == (300, 300)

    def test_compress_to_target_size(self, processor):
        """Test image compression."""
        # Create a large image that will need compression
        img = Image.new("RGB", (600, 600), color="white")
        compressed_data = processor.compress_to_target_size(img)

        assert isinstance(compressed_data, bytes)
        assert len(compressed_data) <= processor.MAX_FILE_SIZE

    def test_compress_custom_max_size(self, processor):
        """Test compression with custom maximum size."""
        img = Image.new("RGB", (600, 600), color="black")
        max_size = 100 * 1024  # 100 KB

        compressed_data = processor.compress_to_target_size(img, max_size)

        assert len(compressed_data) <= max_size

    def test_get_image_info_success(self, processor, sample_image):
        """Test getting image information."""
        info = processor.get_image_info(sample_image)

        assert "error" not in info
        assert info["width"] == 800
        assert info["height"] == 600
        assert info["format"] == "JPEG"
        assert info["mode"] == "RGB"
        assert "file_size" in info
        assert "file_size_kb" in info

    def test_get_image_info_not_found(self, processor):
        """Test getting info for non-existent image."""
        info = processor.get_image_info(Path("nonexistent.jpg"))

        assert "error" in info
        assert info["error"] == "File not found"

    def test_process_image_success(self, processor, sample_image):
        """Test complete image processing pipeline."""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            output_path = Path(f.name)

        try:
            result = processor.process_image(sample_image, output_path, "center")

            assert result["success"] is True
            assert output_path.exists()
            assert result["crop_method"] == "center"

            # Check requirements
            requirements = result["meets_requirements"]
            assert requirements["is_jpeg"] is True
            assert requirements["is_square"] is True
            assert requirements["is_600x600"] is True
            assert requirements["size_under_240kb"] is True
            assert requirements["all_requirements_met"] is True

        finally:
            output_path.unlink(missing_ok=True)

    def test_process_image_invalid_input(self, processor):
        """Test processing with invalid input."""
        result = processor.process_image(
            Path("nonexistent.jpg"), Path("output.jpg"), "center"
        )

        assert result["success"] is False
        assert "error" in result

    def test_check_requirements_success(self, processor):
        """Test requirements checking with compliant image."""
        image_info = {
            "format": "JPEG",
            "width": 600,
            "height": 600,
            "file_size": 200 * 1024,  # 200 KB
        }

        checks = processor._check_requirements(image_info)

        assert checks["is_jpeg"] is True
        assert checks["is_square"] is True
        assert checks["is_600x600"] is True
        assert checks["size_under_240kb"] is True
        assert checks["all_requirements_met"] is True

    def test_check_requirements_failure(self, processor):
        """Test requirements checking with non-compliant image."""
        image_info = {
            "format": "PNG",
            "width": 800,
            "height": 600,
            "file_size": 300 * 1024,  # 300 KB
        }

        checks = processor._check_requirements(image_info)

        assert checks["is_jpeg"] is False
        assert checks["is_square"] is False
        assert checks["is_600x600"] is False
        assert checks["size_under_240kb"] is False
        assert checks["all_requirements_met"] is False

    def test_check_requirements_with_error(self, processor):
        """Test requirements checking with error info."""
        image_info = {"error": "Test error"}

        checks = processor._check_requirements(image_info)

        assert "error" in checks
        assert checks["error"] == "Test error"
