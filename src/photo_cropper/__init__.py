"""
Photo Cropper - A tool to crop and compress photos to meet specific requirements.

Requirements:
- JPEG format
- ≤ 240 KB file size
- 600x600 pixels (square aspect ratio)
"""

from .cli import process
from .processor import ImageProcessor

__version__ = "0.1.0"
__all__ = ["ImageProcessor", "process"]


def main() -> None:
    """Entry point for the CLI application."""
    process()
