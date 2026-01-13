"""LaTeX compilation utilities for TikZ code."""

import subprocess
import tempfile
import logging
from pathlib import Path
from typing import Optional, Tuple

from tikz_generator.exceptions import LaTeXCompilationError, DependencyError

logger = logging.getLogger(__name__)


def check_pdflatex_available() -> bool:
    """Check if pdflatex is available in the system."""
    try:
        result = subprocess.run(
            ["pdflatex", "--version"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def create_latex_document(tikz_code: str, standalone: bool = True, border: str = "50pt") -> str:
    """
    Create a complete LaTeX document with TikZ code.
    
    Args:
        tikz_code: TikZ code to include
        standalone: Use standalone document class (default: True)
        border: Border size for standalone (default: "50pt")
        
    Returns:
        Complete LaTeX document as string
    """
    if standalone:
        # Use varwidth and multi to handle different aspect ratios better
        # Apply automated styling
        from tikz_generator.llm_providers import DEFAULT_STYLING
        
        font_packages = ""
        font_setup = ""
        
        if DEFAULT_STYLING["font_family"] == "sans_serif":
            font_packages = "\\usepackage{helvet}\n"
            font_setup = "\\renewcommand{\\familydefault}{\\sfdefault}\n"
        elif DEFAULT_STYLING["font_family"] == "serif":
            font_packages = "\\usepackage{times}\n"
            font_setup = "\\renewcommand{\\familydefault}{\\rmdefault}\n"
        elif DEFAULT_STYLING["font_family"] == "monospace":
            font_packages = "\\usepackage{courier}\n"
            font_setup = "\\renewcommand{\\familydefault}{\\ttdefault}\n"
        
        latex_template = f"""\\RequirePackage[HTML]{{xcolor}}  % Require xcolor with HTML option before document class
\\documentclass[border={border},varwidth=100cm,multi]{{standalone}}
\\usepackage[T1]{{fontenc}}  % Add proper font encoding
\\usepackage{{textcomp}}  % Add text symbol support (safer than lmodern)
\\usepackage{{tikz}}
\\usepackage{{pgfplots}}
\\usepackage{{amsmath}}  % Add amsmath for better font handling
{font_packages}\\pgfplotsset{{compat=1.18}}
\\usetikzlibrary{{shapes, arrows, positioning, decorations.pathmorphing, decorations.markings, calc, fit}}
{font_setup}\\begin{{document}}
\\centering
\\begin{{tikzpicture}}[scale=1]
{tikz_code}
\\end{{tikzpicture}}
\\end{{document}}"""
    else:
        # Apply automated styling
        from tikz_generator.llm_providers import DEFAULT_STYLING
        
        font_packages = ""
        font_setup = ""
        
        if DEFAULT_STYLING["font_family"] == "sans_serif":
            font_packages = "\\usepackage{helvet}\n"
            font_setup = "\\renewcommand{\\familydefault}{\\sfdefault}\n"
        elif DEFAULT_STYLING["font_family"] == "serif":
            font_packages = "\\usepackage{times}\n"
            font_setup = "\\renewcommand{\\familydefault}{\\rmdefault}\n"
        elif DEFAULT_STYLING["font_family"] == "monospace":
            font_packages = "\\usepackage{courier}\n"
            font_setup = "\\renewcommand{\\familydefault}{\\ttdefault}\n"
        
        latex_template = f"""\\RequirePackage[HTML]{{xcolor}}  % Require xcolor with HTML option before document class
\\documentclass{{article}}
\\usepackage[T1]{{fontenc}}  % Add proper font encoding
\\usepackage{{textcomp}}  % Add text symbol support (safer than lmodern)
\\usepackage{{tikz}}
\\usepackage{{pgfplots}}
\\usepackage{{amsmath}}  % Add amsmath for better font handling
{font_packages}\\pgfplotsset{{compat=1.18}}
\\usetikzlibrary{{shapes, arrows, positioning, decorations.pathmorphing, decorations.markings, calc}}
{font_setup}\\begin{{document}}
\\centering
\\begin{{tikzpicture}}
{tikz_code}
\\end{{tikzpicture}}
\\end{{document}}"""
    
    return latex_template


def compile_to_pdf(
    latex_content: str,
    output_dir: Optional[Path] = None,
    output_name: str = "output",
    cleanup_aux: bool = True
) -> Path:
    """
    Compile LaTeX document to PDF.
    
    Args:
        latex_content: Complete LaTeX document content
        output_dir: Directory for output files (default: temporary directory)
        output_name: Base name for output files (default: "output")
        cleanup_aux: Remove auxiliary files after compilation (default: True)
        
    Returns:
        Path to generated PDF file
        
    Raises:
        DependencyError: If pdflatex is not available
        LaTeXCompilationError: If compilation fails
    """
    if not check_pdflatex_available():
        raise DependencyError(
            "pdflatex not found. Please install a LaTeX distribution:\n"
            "  macOS: brew install --cask mactex\n"
            "  Linux: sudo apt-get install texlive-full\n"
            "  Windows: Install MiKTeX from https://miktex.org/"
        )
    
    # Use provided directory or create temporary one
    if output_dir is None:
        output_dir = Path(tempfile.mkdtemp())
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    
    tex_file = output_dir / f"{output_name}.tex"
    pdf_file = output_dir / f"{output_name}.pdf"
    
    # Write LaTeX file
    try:
        tex_file.write_text(latex_content, encoding='utf-8')
        logger.debug(f"Created LaTeX file: {tex_file}")
    except Exception as e:
        raise LaTeXCompilationError(f"Failed to write LaTeX file: {str(e)}") from e
    
    # Compile with pdflatex (run twice for proper references)
    try:
        for run in range(2):
            logger.debug(f"Running pdflatex (run {run + 1}/2)...")
            result = subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-output-directory", str(output_dir),
                    str(tex_file)
                ],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                error_output = result.stderr or result.stdout
                raise LaTeXCompilationError(
                    f"LaTeX compilation failed:\n{error_output}"
                )
        
        if not pdf_file.exists():
            raise LaTeXCompilationError("PDF was not generated after compilation")
        
        logger.info(f"Successfully compiled PDF: {pdf_file}")
        
        # Clean up auxiliary files
        if cleanup_aux:
            aux_extensions = ['.aux', '.log', '.out']
            for ext in aux_extensions:
                aux_file = output_dir / f"{output_name}{ext}"
                if aux_file.exists():
                    try:
                        aux_file.unlink()
                        logger.debug(f"Removed auxiliary file: {aux_file}")
                    except Exception as e:
                        logger.warning(f"Failed to remove {aux_file}: {e}")
        
        return pdf_file
        
    except subprocess.TimeoutExpired:
        raise LaTeXCompilationError("LaTeX compilation timed out") from None
    except Exception as e:
        if isinstance(e, LaTeXCompilationError):
            raise
        raise LaTeXCompilationError(f"Unexpected error during compilation: {str(e)}") from e


def get_pdf_dimensions(pdf_path: Path) -> Tuple[float, float]:
    """
    Get PDF page dimensions in points.
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        Tuple of (width, height) in points
        
    Raises:
        LaTeXCompilationError: If dimensions cannot be determined
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise LaTeXCompilationError(f"PDF file not found: {pdf_path}")
    
    # Try using PyPDF2 first (more reliable)
    try:
        import PyPDF2
        with open(pdf_path, 'rb') as f:
            pdf_reader = PyPDF2.PdfReader(f)
            if len(pdf_reader.pages) == 0:
                raise LaTeXCompilationError("PDF has no pages")
            page = pdf_reader.pages[0]
            # Get media box (page dimensions in points)
            media_box = page.mediabox
            width = float(media_box.width)
            height = float(media_box.height)
            logger.debug(f"PDF dimensions from PyPDF2: {width}x{height} points")
            return (width, height)
    except ImportError:
        logger.debug("PyPDF2 not available, trying pdfinfo command")
    except Exception as e:
        logger.warning(f"PyPDF2 failed: {e}, trying pdfinfo command")
    
    # Fallback to pdfinfo command
    try:
        result = subprocess.run(
            ["pdfinfo", str(pdf_path)],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            # Parse output for page size
            for line in result.stdout.split('\n'):
                if 'Page size:' in line:
                    # Format: "Page size:      612 x 792 pts (letter)"
                    parts = line.split(':')[1].strip().split()
                    if len(parts) >= 3:
                        width = float(parts[0])
                        height = float(parts[2])
                        logger.debug(f"PDF dimensions from pdfinfo: {width}x{height} points")
                        return (width, height)
    except FileNotFoundError:
        logger.debug("pdfinfo command not found")
    except Exception as e:
        logger.warning(f"pdfinfo failed: {e}")
    
    # Last resort: default dimensions (assume reasonable size)
    logger.warning("Could not determine PDF dimensions, using default 400x300 points")
    return (400.0, 300.0)


def calculate_optimal_dpi(
    pdf_width: float,
    pdf_height: float,
    max_preview_width: int = 1500,
    max_preview_height: int = 1200,
    min_dpi: int = 150,
    max_dpi: int = 600,
    account_for_trimming: bool = True
) -> int:
    """
    Calculate optimal DPI to fit PDF in preview dimensions.
    
    Args:
        pdf_width: PDF width in points
        pdf_height: PDF height in points
        max_preview_width: Maximum preview width in pixels (default: 1500)
        max_preview_height: Maximum preview height in pixels (default: 1200)
        min_dpi: Minimum DPI to use (default: 150)
        max_dpi: Maximum DPI to use (default: 600)
        account_for_trimming: Reduce expected size to account for whitespace trimming (default: True)
        
    Returns:
        Optimal DPI value
    """
    # Account for trimming - reduce expected dimensions very aggressively
    # Border is typically 50pt on each side, but we want to be very conservative
    # Use 50% to ensure trimmed image definitely fits in preview with large margin
    if account_for_trimming:
        pdf_width = pdf_width * 0.50  # Changed from 0.60 to 0.50
        pdf_height = pdf_height * 0.50  # Changed from 0.60 to 0.50
    
    # Convert points to inches (1 point = 1/72 inch)
    width_inches = pdf_width / 72.0
    height_inches = pdf_height / 72.0
    
    # Calculate DPI needed for each dimension
    dpi_for_width = max_preview_width / width_inches
    dpi_for_height = max_preview_height / height_inches
    
    # Use the smaller DPI to ensure both dimensions fit
    optimal_dpi = min(dpi_for_width, dpi_for_height)
    
    # Apply additional safety margin (reduce by 15% more for extra safety)
    optimal_dpi = optimal_dpi * 0.85  # Changed from 0.90 to 0.85
    
    # For very tall or very wide images, ensure we don't go too low
    aspect_ratio = pdf_width / pdf_height if pdf_height > 0 else 1
    if aspect_ratio < 0.3:  # Very tall (vertical)
        # Ensure minimum DPI for tall images
        optimal_dpi = max(optimal_dpi, min_dpi + 50)
    elif aspect_ratio > 3.0:  # Very wide (horizontal)
        # Ensure minimum DPI for wide images
        optimal_dpi = max(optimal_dpi, min_dpi + 50)
    
    # Clamp to min/max bounds
    optimal_dpi = max(min_dpi, min(max_dpi, int(optimal_dpi)))
    
    logger.debug(f"Calculated optimal DPI: {optimal_dpi} (PDF: {pdf_width}x{pdf_height} pts, aspect: {aspect_ratio:.2f})")
    return optimal_dpi

