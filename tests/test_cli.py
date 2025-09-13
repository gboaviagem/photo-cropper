"""
Tests for the CLI module.
"""

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner
from PIL import Image

from photo_cropper.cli import (find_image_files, get_default_output_path,
                               process)
from photo_cropper.processor import ImageProcessor


class TestCLI:
    """Test cases for CLI functionality."""

    @pytest.fixture
    def runner(self):
        """Create CLI test runner."""
        return CliRunner()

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
    def temp_dir_with_images(self):
        """Create temporary directory with test images."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # Create multiple test images
            for i, (size, color) in enumerate(
                [((800, 600), "red"), ((600, 800), "green"), ((400, 400), "blue")]
            ):
                img = Image.new("RGB", size, color=color)
                img_path = temp_path / f"test_image_{i}.jpg"
                img.save(img_path, "JPEG")

            # Create a non-image file
            (temp_path / "readme.txt").write_text("Not an image")

            yield temp_path

    def test_get_default_output_path(self):
        """Test default output path generation."""
        input_path = Path("/path/to/image.jpg")
        output_path = get_default_output_path(input_path)

        assert output_path == Path("/path/to/image_processed.jpg")

        # Test with different extension
        input_path = Path("/path/to/image.png")
        output_path = get_default_output_path(input_path)

        assert output_path == Path("/path/to/image_processed.jpg")

    def test_find_image_files(self, temp_dir_with_images):
        """Test finding image files in directory."""
        processor = ImageProcessor()
        image_files = find_image_files(processor, temp_dir_with_images)

        assert len(image_files) == 3
        assert all(f.suffix == ".jpg" for f in image_files)
        assert all(f.name.startswith("test_image_") for f in image_files)

    def test_single_image_processing(self, runner, sample_image):
        """Test processing a single image via CLI."""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(
                process, [str(sample_image), "--output", str(output_path), "--verbose"]
            )

            assert result.exit_code == 0
            assert "Successfully processed" in result.output
            assert output_path.exists()

        finally:
            output_path.unlink(missing_ok=True)

    def test_single_image_processing_default_output(self, runner, sample_image):
        """Test processing with default output path."""
        result = runner.invoke(process, [str(sample_image)])

        expected_output = get_default_output_path(sample_image)

        try:
            assert result.exit_code == 0
            assert "Successfully processed" in result.output
            assert expected_output.exists()

        finally:
            expected_output.unlink(missing_ok=True)

    def test_image_info_display(self, runner, sample_image):
        """Test displaying image information."""
        result = runner.invoke(process, [str(sample_image), "--info"])

        assert result.exit_code == 0
        assert "Image Information" in result.output
        assert "Format:" in result.output
        assert "Dimensions:" in result.output
        assert "File size:" in result.output

    def test_batch_processing(self, runner, temp_dir_with_images):
        """Test batch processing of directory."""
        output_dir = temp_dir_with_images / "output"

        result = runner.invoke(
            process, [str(temp_dir_with_images), "--batch", "--output", str(output_dir)]
        )

        assert result.exit_code == 0
        assert "Processing 3 images" in result.output
        assert "Batch processing complete" in result.output
        assert output_dir.exists()

        # Check output files
        output_files = list(output_dir.glob("*_processed.jpg"))
        assert len(output_files) == 3

    def test_batch_info_display(self, runner, temp_dir_with_images):
        """Test displaying batch information."""
        result = runner.invoke(
            process, [str(temp_dir_with_images), "--batch", "--info"]
        )

        assert result.exit_code == 0
        assert "Found 3 image files" in result.output
        assert "Summary:" in result.output
        assert "Total files: 3" in result.output

    def test_crop_method_options(self, runner, sample_image):
        """Test different crop method options."""
        for crop_method in ["center", "top", "bottom"]:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                output_path = Path(f.name)

            try:
                result = runner.invoke(
                    process,
                    [
                        str(sample_image),
                        "--output",
                        str(output_path),
                        "--crop-method",
                        crop_method,
                    ],
                )

                assert result.exit_code == 0
                assert output_path.exists()

            finally:
                output_path.unlink(missing_ok=True)

    def test_nonexistent_input_file(self, runner):
        """Test processing non-existent input file."""
        result = runner.invoke(process, ["nonexistent.jpg"])

        assert result.exit_code == 2  # Click error code for invalid path

    def test_batch_flag_with_file(self, runner, sample_image):
        """Test using batch flag with a file (should error)."""
        result = runner.invoke(process, [str(sample_image), "--batch"])

        assert result.exit_code == 1
        assert "must be a directory" in result.output

    def test_directory_without_batch_flag(self, runner, temp_dir_with_images):
        """Test using directory without batch flag (should error)."""
        result = runner.invoke(process, [str(temp_dir_with_images)])

        assert result.exit_code == 1
        assert "must be a file" in result.output

    def test_invalid_crop_method(self, runner, sample_image):
        """Test invalid crop method."""
        result = runner.invoke(process, [str(sample_image), "--crop-method", "invalid"])

        assert result.exit_code == 2  # Click error for invalid choice

    def test_verbose_output(self, runner, sample_image):
        """Test verbose output contains processing details."""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(
                process, [str(sample_image), "--output", str(output_path), "--verbose"]
            )

            assert result.exit_code == 0
            assert "Processing:" in result.output
            assert "Output:" in result.output
            assert "Crop method:" in result.output
            assert "Processing Details:" in result.output

        finally:
            output_path.unlink(missing_ok=True)
