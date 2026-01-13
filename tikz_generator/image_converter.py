"""PDF to PNG conversion utilities."""

import subprocess
import logging
from pathlib import Path
from typing import Optional

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from tikz_generator.exceptions import ImageConversionError, DependencyError

logger = logging.getLogger(__name__)


def check_imagemagick_available() -> bool:
    """Check if ImageMagick convert command is available."""
    # Try both 'convert' (IMv6) and 'magick' (IMv7)
    for cmd in ["convert", "magick"]:
        try:
            result = subprocess.run(
                [cmd, "--version"],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return False


def trim_whitespace_pil(image_path: Path, threshold: int = 240) -> Path:
    """
    Trim whitespace from an image using PIL/Pillow.
    
    Args:
        image_path: Path to input image file
        threshold: Grayscale threshold for considering a pixel as "white" (0-255, default: 240)
        
    Returns:
        Path to trimmed image (same path, overwritten)
        
    Raises:
        ImageConversionError: If trimming fails or PIL is not available
    """
    if not PIL_AVAILABLE:
        raise ImageConversionError(
            "PIL/Pillow not available for whitespace trimming. "
            "Please install: pip install Pillow"
        )
    
    try:
        logger.info(f"Trimming whitespace from image: {image_path}")
        img = Image.open(image_path)
        original_size = img.size
        logger.debug(f"Original image size: {original_size}, mode: {img.mode}")
        
        # Convert to RGB if necessary (for RGBA images)
        if img.mode in ('RGBA', 'LA', 'P'):
            # Create white background
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            if img.mode in ('RGBA', 'LA'):
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Convert to grayscale for threshold-based trimming
        gray = img.convert('L')
        
        # Create a mask where non-white pixels (content) become 255 and white pixels become 0
        # getbbox() will then find the bounding box of non-zero pixels (content)
        def is_content(pixel_value):
            # If pixel is below threshold, it's content (return 255)
            # If pixel is at/above threshold, it's white/background (return 0)
            return 255 if pixel_value < threshold else 0
        
        content_mask = Image.eval(gray, is_content)
        bbox = content_mask.getbbox()
        
        if bbox:
            # Add equal aesthetic padding on all sides for consistent white space
            padding = 20  # Equal padding on all sides (top, bottom, left, right)
            padding_left = padding
            padding_top = padding
            padding_right = padding
            padding_bottom = padding
            left = max(0, bbox[0] - padding_left)
            top = max(0, bbox[1] - padding_top)  # More space at top
            right = min(original_size[0], bbox[2] + padding_right)
            bottom = min(original_size[1], bbox[3] + padding_bottom)
            padded_bbox = (left, top, right, bottom)
            
            # Crop to padded bounding box
            img = img.crop(padded_bbox)
            new_size = img.size
            
            # Check if we actually trimmed anything significant
            size_reduction = (original_size[0] - new_size[0]) + (original_size[1] - new_size[1])
            if size_reduction < 10:
                logger.debug(f"Minimal trimming detected ({size_reduction} pixels), image may already be tight")
            else:
                logger.info(f"Trimmed image: {original_size} -> {new_size} (bbox: {padded_bbox}, reduced by {size_reduction} pixels)")
            
            # Save the trimmed image
            img.save(image_path, 'PNG', optimize=False)
            logger.info(f"Saved trimmed image to: {image_path}")
        else:
            logger.warning("Could not determine bounding box (image may be all white), trying with lower threshold...")
            # Try with a more aggressive threshold
            try:
                def is_content_aggressive(pixel_value):
                    return 255 if pixel_value < 200 else 0  # More aggressive: threshold 200
                content_mask = Image.eval(gray, is_content_aggressive)
                bbox = content_mask.getbbox()
                if bbox:
                    # Add equal padding to bbox on all sides for consistency
                    padding = 20  # Equal padding on all sides (top, bottom, left, right)
                    padding_left = padding
                    padding_top = padding
                    padding_right = padding
                    padding_bottom = padding
                    left = max(0, bbox[0] - padding_left)
                    top = max(0, bbox[1] - padding_top)
                    right = min(original_size[0], bbox[2] + padding_right)
                    bottom = min(original_size[1], bbox[3] + padding_bottom)
                    padded_bbox = (left, top, right, bottom)
                    img = img.crop(padded_bbox)
                    logger.info(f"Trimmed image with aggressive threshold: {original_size} -> {img.size}")
                    img.save(image_path, 'PNG', optimize=False)
                else:
                    logger.warning("Could not determine bounding box even with aggressive threshold")
            except Exception as e2:
                logger.warning(f"Failed aggressive trimming attempt: {e2}")
        
        return image_path
        
    except Exception as e:
        logger.error(f"Error during whitespace trimming: {e}", exc_info=True)
        raise ImageConversionError(f"Failed to trim whitespace: {str(e)}") from e


def check_pdftoppm_available() -> bool:
    """Check if pdftoppm command is available."""
    try:
        result = subprocess.run(
            ["pdftoppm", "-h"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def convert_pdf_to_png_imagemagick(
    pdf_path: Path,
    output_path: Path,
    dpi: int = 300,
    quality: int = 100
) -> Path:
    """
    Convert PDF to PNG using ImageMagick.
    
    Args:
        pdf_path: Path to input PDF file
        output_path: Path for output PNG file
        dpi: Resolution in DPI (default: 300)
        quality: Image quality 0-100 (default: 100)
        
    Returns:
        Path to generated PNG file
        
    Raises:
        DependencyError: If ImageMagick is not available
        ImageConversionError: If conversion fails
    """
    if not check_imagemagick_available():
        raise DependencyError(
            "ImageMagick not found. Please install:\n"
            "  macOS: brew install imagemagick\n"
            "  Linux: sudo apt-get install imagemagick\n"
            "  Windows: Download from https://imagemagick.org/"
        )
    
    # Use 'magick' for IMv7, fallback to 'convert' for IMv6
    convert_cmd = None
    for cmd in ["magick", "convert"]:
        try:
            test_result = subprocess.run(
                [cmd, "--version"],
                capture_output=True,
                timeout=2
            )
            if test_result.returncode == 0:
                convert_cmd = cmd
                break
        except:
            continue
    
    if not convert_cmd:
        raise DependencyError("Neither 'magick' nor 'convert' command found")
    
    try:
        logger.debug(f"Converting PDF to PNG using ImageMagick (DPI: {dpi}, command: {convert_cmd})...")
        # For IMv7, use 'magick convert', for IMv6 just 'convert'
        cmd_args = [convert_cmd]
        if convert_cmd == "magick":
            cmd_args.append("convert")
        
        cmd_args.extend([
            "-density", str(dpi),
            "-quality", str(quality),
            "-flatten",
            "-background", "white",  # Ensure white background
            "-alpha", "remove",  # Remove transparency
            "-define", "pdf:use-cropbox=false",  # Use media box, not crop box
            "-define", "pdf:use-trimbox=false",  # Don't use trim box
            "-define", "pdf:fit-page=*",  # Fit to page
            str(pdf_path) + "[0]",  # First page only, full page
            str(output_path)
        ])
        
        result = subprocess.run(
            cmd_args,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            error_msg = result.stderr or result.stdout
            raise ImageConversionError(f"ImageMagick conversion failed: {error_msg}")
        
        if not output_path.exists():
            raise ImageConversionError("PNG file was not created")
        
        logger.info(f"Successfully converted to PNG: {output_path}")
        return output_path
        
    except subprocess.TimeoutExpired:
        raise ImageConversionError("PDF to PNG conversion timed out") from None
    except Exception as e:
        if isinstance(e, ImageConversionError):
            raise
        raise ImageConversionError(f"Unexpected error during conversion: {str(e)}") from e


def convert_pdf_to_png_pdftoppm(
    pdf_path: Path,
    output_path: Path,
    dpi: int = 300
) -> Path:
    """
    Convert PDF to PNG using pdftoppm.
    
    Args:
        pdf_path: Path to input PDF file
        output_path: Path for output PNG file
        dpi: Resolution in DPI (default: 300)
        
    Returns:
        Path to generated PNG file
        
    Raises:
        DependencyError: If pdftoppm is not available
        ImageConversionError: If conversion fails
    """
    if not check_pdftoppm_available():
        raise DependencyError(
            "pdftoppm not found. Please install poppler-utils:\n"
            "  macOS: brew install poppler\n"
            "  Linux: sudo apt-get install poppler-utils\n"
            "  Windows: Download from https://github.com/oschwartz10612/poppler-windows"
        )
    
    try:
        # pdftoppm creates files with -1, -2, etc. suffix
        temp_output = output_path.parent / f"{output_path.stem}_temp"
        
        logger.debug(f"Converting PDF to PNG using pdftoppm (DPI: {dpi})...")
        result = subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-r", str(dpi),
                "-singlefile",
                str(pdf_path),
                str(temp_output)
            ],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            error_msg = result.stderr or result.stdout
            raise ImageConversionError(f"pdftoppm conversion failed: {error_msg}")
        
        # pdftoppm creates file with -1 suffix, but check for other patterns too
        # Add a brief pause to ensure file system has written the file
        import time
        time.sleep(0.1)
        
        possible_files = [
            Path(f"{temp_output}-1.png"),
            Path(f"{temp_output}-01.png"),
            Path(f"{temp_output}.png"),
            temp_output.with_suffix('.png'),  # If it uses the exact name
        ]
        
        generated_png = None
        for possible_file in possible_files:
            if possible_file.exists():
                generated_png = possible_file
                logger.debug(f"Found PNG file: {generated_png}")
                break
        
        # If still not found, search for any PNG file in the directory with similar name
        if generated_png is None:
            parent_dir = temp_output.parent
            pattern = f"{temp_output.stem}*.png"
            matching_files = list(parent_dir.glob(pattern))
            if matching_files:
                generated_png = matching_files[0]
                logger.debug(f"Found PNG file with pattern matching: {generated_png}")
        
        if generated_png is None or not generated_png.exists():
            # Log what files actually exist in the directory for debugging
            existing_files = list(temp_output.parent.glob(f"{temp_output.stem}*"))
            logger.error(f"pdftoppm output files found: {existing_files}")
            logger.error(f"pdftoppm stderr: {result.stderr}")
            logger.error(f"pdftoppm stdout: {result.stdout}")
            raise ImageConversionError(
                f"PNG file was not created by pdftoppm. "
                f"Expected pattern: {temp_output}-1.png or similar. "
                f"Found files: {existing_files}"
            )
        
        # Rename to desired output path
        generated_png.rename(output_path)
        
        logger.info(f"Successfully converted to PNG: {output_path}")
        return output_path
        
    except subprocess.TimeoutExpired:
        raise ImageConversionError("PDF to PNG conversion timed out") from None
    except Exception as e:
        if isinstance(e, ImageConversionError):
            raise
        raise ImageConversionError(f"Unexpected error during conversion: {str(e)}") from e


def convert_pdf_to_png(
    pdf_path: Path,
    output_path: Path,
    dpi: int = 300,
    quality: int = 100,
    prefer_imagemagick: bool = True
) -> Path:
    """
    Convert PDF to PNG with automatic fallback between ImageMagick and pdftoppm.
    
    Args:
        pdf_path: Path to input PDF file
        output_path: Path for output PNG file
        dpi: Resolution in DPI (default: 300)
        quality: Image quality 0-100 for ImageMagick (default: 100)
        prefer_imagemagick: Prefer ImageMagick over pdftoppm (default: True)
        
    Returns:
        Path to generated PNG file
        
    Raises:
        DependencyError: If neither converter is available
        ImageConversionError: If conversion fails
    """
    pdf_path = Path(pdf_path)
    output_path = Path(output_path)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Try ImageMagick first if preferred
    if prefer_imagemagick and check_imagemagick_available():
        try:
            return convert_pdf_to_png_imagemagick(pdf_path, output_path, dpi, quality)
        except Exception as e:
            logger.warning(f"ImageMagick conversion failed, trying pdftoppm: {e}")
            if check_pdftoppm_available():
                return convert_pdf_to_png_pdftoppm(pdf_path, output_path, dpi)
            raise
    
    # Try pdftoppm if available
    if check_pdftoppm_available():
        try:
            return convert_pdf_to_png_pdftoppm(pdf_path, output_path, dpi)
        except Exception as e:
            logger.warning(f"pdftoppm conversion failed, trying ImageMagick: {e}")
            if check_imagemagick_available():
                return convert_pdf_to_png_imagemagick(pdf_path, output_path, dpi, quality)
            raise
    
    # Neither is available
    raise DependencyError(
        "Neither ImageMagick nor pdftoppm found. Please install one:\n"
        "  ImageMagick:\n"
        "    macOS: brew install imagemagick\n"
        "    Linux: sudo apt-get install imagemagick\n"
        "  OR poppler-utils:\n"
        "    macOS: brew install poppler\n"
        "    Linux: sudo apt-get install poppler-utils"
    )

