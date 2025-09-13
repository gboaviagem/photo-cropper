# Photo Cropper

A Python tool to crop and compress photos to meet specific requirements:
- JPEG format (.jpg)
- File size d 240 KB
- 600x600 pixels (square aspect ratio)

## Features

- Smart square cropping with multiple methods (center, top, bottom)
- Automatic resizing to 600x600 pixels
- Intelligent compression to stay under 240 KB
- Batch processing for multiple images
- Image information and validation
- Support for various input formats (PNG, JPEG, BMP, TIFF, WebP)

## Installation

```bash
uv sync
```

## Usage

### Basic Usage

Process a single image:
```bash
photo-cropper input.jpg
```

### Batch Processing

Process all images in a directory:
```bash
photo-cropper /path/to/images --batch
```

### Cropping Methods

```bash
# Center crop (default)
photo-cropper input.jpg --crop-method center

# Top crop (keeps top portion)
photo-cropper input.jpg --crop-method top

# Bottom crop (keeps bottom portion)  
photo-cropper input.jpg --crop-method bottom
```

### Image Information

View image details without processing:
```bash
photo-cropper input.jpg --info
```

## Testing

```bash
uv run pytest
```