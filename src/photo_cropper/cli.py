"""
Command-line interface for the photo cropper tool.
"""

import sys
from pathlib import Path
from typing import List, Optional

import click

from .processor import ImageProcessor


@click.command()
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help='Output file path. If not specified, adds "_processed" suffix to input filename.',
)
@click.option(
    "--crop-method",
    "-c",
    type=click.Choice(["center", "top", "bottom"]),
    default="center",
    help="Cropping method for square aspect ratio (default: center)",
)
@click.option(
    "--batch",
    "-b",
    is_flag=True,
    help="Process all supported images in the input directory",
)
@click.option(
    "--verbose", "-v", is_flag=True, help="Show detailed processing information"
)
@click.option("--info", is_flag=True, help="Show image information without processing")
def process(
    input_path: Path,
    output: Optional[Path],
    crop_method: str,
    batch: bool,
    verbose: bool,
    info: bool,
):
    """
    Process photos to meet specific requirements:
    - JPEG format
    - ≤ 240 KB file size
    - 600x600 pixels (square aspect ratio)

    INPUT_PATH can be a single image file or directory (with --batch flag).
    """
    processor = ImageProcessor()

    if info:
        # Show image information only
        if input_path.is_file():
            show_image_info(processor, input_path)
        elif input_path.is_dir() and batch:
            show_batch_info(processor, input_path, verbose)
        else:
            click.echo("Error: Use --batch flag for directory processing", err=True)
            sys.exit(1)
        return

    if batch:
        if not input_path.is_dir():
            click.echo(
                "Error: Input path must be a directory when using --batch", err=True
            )
            sys.exit(1)
        process_batch(processor, input_path, output, crop_method, verbose)
    else:
        if not input_path.is_file():
            click.echo(
                "Error: Input path must be a file for single image processing", err=True
            )
            sys.exit(1)
        process_single(processor, input_path, output, crop_method, verbose)


def process_single(
    processor: ImageProcessor,
    input_path: Path,
    output_path: Optional[Path],
    crop_method: str,
    verbose: bool,
):
    """Process a single image."""
    if output_path is None:
        output_path = get_default_output_path(input_path)

    if verbose:
        click.echo(f"Processing: {input_path}")
        click.echo(f"Output: {output_path}")
        click.echo(f"Crop method: {crop_method}")

    result = processor.process_image(input_path, output_path, crop_method)

    if result["success"]:
        click.echo(f"✓ Successfully processed: {output_path}")
        if verbose:
            show_processing_details(result)
    else:
        click.echo(f"✗ Failed to process {input_path}: {result['error']}", err=True)
        sys.exit(1)


def process_batch(
    processor: ImageProcessor,
    input_dir: Path,
    output_dir: Optional[Path],
    crop_method: str,
    verbose: bool,
):
    """Process all supported images in a directory."""
    image_files = find_image_files(processor, input_dir)

    if not image_files:
        click.echo("No supported image files found in the directory.")
        return

    if output_dir is None:
        output_dir = input_dir / "processed"

    output_dir.mkdir(parents=True, exist_ok=True)

    click.echo(f"Processing {len(image_files)} images...")

    successful = 0
    failed = 0

    with click.progressbar(image_files, label="Processing images") as bar:
        for image_file in bar:
            output_path = output_dir / f"{image_file.stem}_processed.jpg"
            result = processor.process_image(image_file, output_path, crop_method)

            if result["success"]:
                successful += 1
                if verbose:
                    click.echo(f"\n✓ {image_file.name} -> {output_path.name}")
            else:
                failed += 1
                if verbose:
                    click.echo(f"\n✗ {image_file.name}: {result['error']}")

    click.echo("\nBatch processing complete!")
    click.echo(f"Successful: {successful}")
    click.echo(f"Failed: {failed}")
    click.echo(f"Output directory: {output_dir}")


def show_image_info(processor: ImageProcessor, image_path: Path):
    """Display information about a single image."""
    info = processor.get_image_info(image_path)

    if "error" in info:
        click.echo(f"Error: {info['error']}", err=True)
        return

    click.echo(f"Image Information: {image_path}")
    click.echo(f"  Format: {info['format']}")
    click.echo(f"  Mode: {info['mode']}")
    click.echo(f"  Dimensions: {info['width']} x {info['height']} pixels")
    click.echo(f"  File size: {info['file_size_kb']} KB")
    click.echo(
        f"  Aspect ratio: {'Square' if info['width'] == info['height'] else 'Rectangular'}"
    )


def show_batch_info(processor: ImageProcessor, input_dir: Path, verbose: bool):
    """Display information about all images in a directory."""
    image_files = find_image_files(processor, input_dir)

    if not image_files:
        click.echo("No supported image files found in the directory.")
        return

    click.echo(f"Found {len(image_files)} image files in {input_dir}")

    total_size = 0
    formats = {}

    for image_file in image_files:
        info = processor.get_image_info(image_file)
        if "error" not in info:
            total_size += info["file_size"]
            formats[info["format"]] = formats.get(info["format"], 0) + 1

            if verbose:
                click.echo(
                    f"  {image_file.name}: {info['width']}x{info['height']}, "
                    f"{info['file_size_kb']} KB, {info['format']}"
                )

    click.echo("\nSummary:")
    click.echo(f"  Total files: {len(image_files)}")
    click.echo(f"  Total size: {total_size / 1024:.2f} KB")
    click.echo(
        f"  Formats: {', '.join(f'{fmt}({count})' for fmt, count in formats.items())}"
    )


def show_processing_details(result: dict):
    """Display detailed processing information."""
    click.echo("\nProcessing Details:")

    original = result["original"]
    processed = result["processed"]

    click.echo(
        f"  Original: {original['width']}x{original['height']}, "
        f"{original['file_size_kb']} KB, {original['format']}"
    )
    click.echo(
        f"  Processed: {processed['width']}x{processed['height']}, "
        f"{processed['file_size_kb']} KB, {processed['format']}"
    )
    click.echo(f"  Crop method: {result['crop_method']}")

    requirements = result["meets_requirements"]
    if requirements.get("all_requirements_met", False):
        click.echo("  ✓ All requirements met")
    else:
        click.echo("  Requirements check:")
        click.echo(f"    JPEG format: {'✓' if requirements.get('is_jpeg') else '✗'}")
        click.echo(f"    Square (1:1): {'✓' if requirements.get('is_square') else '✗'}")
        click.echo(
            f"    600x600 pixels: {'✓' if requirements.get('is_600x600') else '✗'}"
        )
        click.echo(
            f"    ≤ 240 KB: {'✓' if requirements.get('size_under_240kb') else '✗'}"
        )


def find_image_files(processor: ImageProcessor, directory: Path) -> List[Path]:
    """Find all supported image files in a directory."""
    image_files = []

    for file_path in directory.iterdir():
        if file_path.is_file() and processor.is_supported_format(file_path):
            image_files.append(file_path)

    return sorted(image_files)


def get_default_output_path(input_path: Path) -> Path:
    """Generate default output path by adding '_processed' suffix."""
    stem = input_path.stem
    return input_path.parent / f"{stem}_processed.jpg"


if __name__ == "__main__":
    process()
