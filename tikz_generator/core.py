"""Main TikZ Image Generator class."""

import logging
import tempfile
from pathlib import Path
from typing import Optional, Tuple, Union

from tikz_generator.llm_providers import OpenAIProvider, GeminiProvider
from tikz_generator.latex_compiler import (
    create_latex_document, 
    compile_to_pdf, 
    get_pdf_dimensions, 
    calculate_optimal_dpi
)
from tikz_generator.image_converter import convert_pdf_to_png, trim_whitespace_pil
from tikz_generator.exceptions import TikZGeneratorError

logger = logging.getLogger(__name__)


class TikZImageGenerator:
    """Main class for generating PNG images from descriptions using TikZ."""
    
    def __init__(
        self,
        provider: Optional[Union[OpenAIProvider, GeminiProvider]] = None,
        provider_name: str = "openai",
        model: str = "gpt-5.2",
        temperature: float = 0.3,
        **provider_kwargs
    ):
        """
        Initialize TikZ Image Generator.
        
        Args:
            provider: Provider instance (if None, will create one)
            provider_name: Name of provider ('openai' or 'gemini', default: 'openai')
            model: Model name (provider-specific, default: "gpt-5.2")
            temperature: Sampling temperature (default: 0.3)
            **provider_kwargs: Additional arguments for provider initialization
        """
        if provider is None:
            if provider_name.lower() == "gemini":
                self.provider = GeminiProvider(model=model, temperature=temperature, **provider_kwargs)
            else:
                self.provider = OpenAIProvider(model=model, temperature=temperature, **provider_kwargs)
        else:
            self.provider = provider
        
        self.temp_dir = Path(tempfile.mkdtemp(prefix="tikz_generator_"))
        logger.info(f"Initialized TikZImageGenerator with provider: {type(self.provider).__name__}")
    
    @staticmethod
    def _clean_tikz_code(tikz_code: str) -> str:
        """
        Post-process TikZ code to remove any UI elements or problematic patterns.
        
        Args:
            tikz_code: Raw TikZ code from LLM
            
        Returns:
            Cleaned TikZ code
        """
        import re
        code = tikz_code
        
        # Remove markdown code blocks if present
        code = re.sub(r'```[\w]*\n?', '', code)
        code = re.sub(r'```', '', code)
        
        # Remove existing \begin{tikzpicture}...\end{tikzpicture} wrappers if present
        # The create_latex_document function will add its own wrapper
        # This prevents nested tikzpicture environments which cause stack overflow
        # Strip \begin{tikzpicture}...\end{tikzpicture} if present
        code = re.sub(r'\\begin\{tikzpicture\}[^\]]*\]?\s*', '', code, flags=re.MULTILINE)
        code = re.sub(r'\\end\{tikzpicture\}\s*', '', code, flags=re.MULTILINE)
        
        # Fix potential font command issues - replace problematic font commands with safer alternatives
        # \textbf{...} can cause stack overflow in TikZ nodes, use {\bfseries ...} instead
        code = re.sub(r'\\textbf\{([^}]+)\}', r'{{\\bfseries \1}}', code)
        # \textit{...} -> {\itshape ...}
        code = re.sub(r'\\textit\{([^}]+)\}', r'{{\\itshape \1}}', code)
        # \texttt{...} -> {\ttfamily ...}
        code = re.sub(r'\\texttt\{([^}]+)\}', r'{{\\ttfamily \1}}', code)
        # \emph{...} -> {\em ...}
        code = re.sub(r'\\emph\{([^}]+)\}', r'{{\\em \1}}', code)
        
        # Fix pgfplots symbolic coordinates issue
        # If we detect coordinates with string labels but no symbolic x coords definition
        # Check if there's an \addplot or \addplot+ with string coordinates
        if re.search(r'\\addplot[^}]*coordinates.*\{[^}]*[A-Za-z][^}]*\}', code):
            # Check if symbolic x coords is already defined
            if not re.search(r'symbolic\s+x\s+coords', code, re.IGNORECASE):
                # Extract string labels from coordinates
                coord_matches = re.findall(r'coordinates\s*\{([^}]+)\}', code)
                labels = set()
                for match in coord_matches:
                    # Extract labels (strings in parentheses, handling both (Label, value) and (value, Label) formats)
                    # Look for patterns like (Label, number) or (number, Label)
                    label_matches = re.findall(r'\(([A-Za-z][^,)]+),', match)
                    label_matches.extend(re.findall(r',\s*([A-Za-z][^)]+)\)', match))
                    # Clean up labels (remove quotes, extra spaces)
                    cleaned_labels = [re.sub(r'["\']', '', label.strip()) for label in label_matches if label.strip() and not label.strip().replace('.', '').replace('-', '').isdigit()]
                    labels.update(cleaned_labels)
                
                if labels:
                    # Find the first \begin{axis} and add symbolic x coords
                    labels_str = ', '.join(sorted(labels))
                    # Try to insert into existing axis options, or add new options
                    if re.search(r'\\begin\{axis\}\[', code):
                        # Insert into existing options
                        code = re.sub(
                            r'(\\begin\{axis\}\[[^\]]*)(\])',
                            rf'\1, symbolic x coords={{{labels_str}}}, xtick=data\2',
                            code,
                            count=1
                        )
                    else:
                        # Add new options
                        code = re.sub(
                            r'(\\begin\{axis\})',
                            rf'\1[symbolic x coords={{{labels_str}}}, xtick=data]',
                            code,
                            count=1
                        )
        
        # Remove common UI element patterns (download arrows, clipboard icons, zoom icons, etc.)
        # These are patterns that might indicate UI elements
        ui_patterns = [
            r'\\node.*download.*',  # Nodes with "download" in them
            r'\\node.*clipboard.*',  # Nodes with "clipboard" in them
            r'\\node.*button.*',  # Nodes with "button" in them
            r'\\node.*zoom.*',  # Nodes with "zoom" in them
            r'\\node.*reset.*',  # Nodes with "reset" in them
            r'\\node.*🔍.*',  # Nodes with zoom emoji
            r'\\node.*↺.*',  # Nodes with reset emoji
            r'\\node.*⬇️.*',  # Nodes with download emoji
            r'\\node.*📋.*',  # Nodes with clipboard emoji
            r'\\draw.*download.*',  # Draw commands with "download"
            r'\\draw.*clipboard.*',  # Draw commands with "clipboard"
            r'\\draw.*zoom.*',  # Draw commands with "zoom"
            r'\\draw.*button.*',  # Draw commands with "button"
            # Remove entire lines containing UI-related text
            r'.*\\node[^}]*\{[^}]*[🔍↺⬇️📋][^}]*\}.*\n',  # Lines with emoji in nodes
            r'.*\\node[^}]*\{[^}]*(?:zoom|reset|download|clipboard|button)[^}]*\}.*\n',  # Lines with UI keywords
        ]
        
        for pattern in ui_patterns:
            code = re.sub(pattern, '', code, flags=re.IGNORECASE | re.MULTILINE)
        
        # Remove nodes or draws that are positioned in top-right corner (typical UI position)
        # This is a heuristic - UI elements are often positioned at high x, low y coordinates
        lines = code.split('\n')
        cleaned_lines = []
        for line in lines:
            # Skip lines that position elements in top-right (x > 5, y > 5) with UI-related content
            if re.search(r'\([5-9]\d*\.?\d*,\s*[5-9]\d*\.?\d*\)', line):
                if re.search(r'(zoom|reset|download|clipboard|button|🔍|↺|⬇️|📋)', line, re.IGNORECASE):
                    continue  # Skip this line
            cleaned_lines.append(line)
        code = '\n'.join(cleaned_lines)
        
        # Clean up extra whitespace
        code = re.sub(r'\n\s*\n\s*\n', '\n\n', code)  # Multiple blank lines to double
        code = code.strip()
        
        return code
    
    def generate_tikz_code(self, description: str) -> str:
        """
        Generate TikZ code from image description using LLM.
        
        Args:
            description: Image description text
            
        Returns:
            TikZ code as string
            
        Raises:
            TikZGeneratorError: If generation fails
        """
        try:
            logger.info(f"Generating TikZ code for description: {description[:50]}...")
            tikz_code = self.provider.generate_tikz_code(description)
            # Post-process to remove any UI elements
            tikz_code = self._clean_tikz_code(tikz_code)
            logger.debug(f"Generated TikZ code: {tikz_code[:200]}...")
            return tikz_code
        except Exception as e:
            raise TikZGeneratorError(f"Failed to generate TikZ code: {str(e)}") from e
    
    def create_latex_document(self, tikz_code: str, standalone: bool = True, border: str = "30pt") -> str:
        """
        Create a complete LaTeX document with TikZ code.
        
        Args:
            tikz_code: TikZ code to include
            standalone: Use standalone document class (default: True)
            border: Border size for standalone (default: "20pt")
            
        Returns:
            Complete LaTeX document as string
        """
        return create_latex_document(tikz_code, standalone=standalone, border=border)
    
    def compile_to_pdf(
        self,
        latex_content: str,
        output_name: str = "output",
        cleanup_aux: bool = True
    ) -> Path:
        """
        Compile LaTeX document to PDF.
        
        Args:
            latex_content: Complete LaTeX document content
            output_name: Base name for output files (default: "output")
            cleanup_aux: Remove auxiliary files after compilation (default: True)
            
        Returns:
            Path to generated PDF file
            
        Raises:
            TikZGeneratorError: If compilation fails
        """
        try:
            return compile_to_pdf(
                latex_content,
                output_dir=self.temp_dir,
                output_name=output_name,
                cleanup_aux=cleanup_aux
            )
        except Exception as e:
            raise TikZGeneratorError(f"Failed to compile to PDF: {str(e)}") from e
    
    def convert_to_png(
        self,
        pdf_path: Path,
        output_path: Path,
        dpi: int = 300,
        quality: int = 100
    ) -> Path:
        """
        Convert PDF to PNG.
        
        Args:
            pdf_path: Path to input PDF file
            output_path: Path for output PNG file
            dpi: Resolution in DPI (default: 300)
            quality: Image quality 0-100 (default: 100)
            
        Returns:
            Path to generated PNG file
            
        Raises:
            TikZGeneratorError: If conversion fails
        """
        try:
            return convert_pdf_to_png(
                pdf_path,
                output_path,
                dpi=dpi,
                quality=quality
            )
        except Exception as e:
            raise TikZGeneratorError(f"Failed to convert to PNG: {str(e)}") from e
    
    def generate_image(
        self,
        description: str,
        output_path: str,
        dpi: Optional[int] = None,
        quality: int = 100,
        standalone: bool = True,
        border: str = "50pt",
        verbose: bool = False,
        max_retries: int = 1,
        auto_dpi: bool = True
    ) -> Tuple[Path, str, str]:
        """
        Complete pipeline: description -> TikZ code -> PDF -> PNG.
        
        Args:
            description: Image description text
            output_path: Path where PNG image will be saved
            dpi: Resolution for PNG output (None for auto-calculation, default: None)
            quality: Image quality 0-100 (default: 100)
            standalone: Use standalone LaTeX document class (default: True)
            border: Border size for standalone (default: "50pt")
            verbose: Print progress information (default: False)
            max_retries: Maximum number of retries on failure (default: 1)
            auto_dpi: Automatically calculate DPI for optimal preview size (default: True)
            
        Returns:
            Tuple of (png_path, tikz_code, latex_document)
            
        Raises:
            TikZGeneratorError: If any step fails
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        for attempt in range(max_retries + 1):
            try:
                if verbose:
                    logger.info(f"Processing description (attempt {attempt + 1}/{max_retries + 1})...")
                    logger.info(f"Description: {description}")
                
                # Step 1: Generate TikZ code from description
                if verbose:
                    logger.info("Step 1: Generating TikZ code from description using LLM...")
                tikz_code = self.generate_tikz_code(description)
                if verbose:
                    logger.info(f"Generated TikZ code:\n{tikz_code}\n")
                
                # Step 2: Create LaTeX document
                if verbose:
                    logger.info("Step 2: Creating LaTeX document...")
                latex_doc = self.create_latex_document(tikz_code, standalone=standalone, border=border)
                
                # Step 3: Compile to PDF
                if verbose:
                    logger.info("Step 3: Compiling to PDF...")
                pdf_path = self.compile_to_pdf(latex_doc, output_name="temp_output")
                
                # Step 3.5: Calculate optimal DPI if not provided or auto_dpi is enabled
                final_dpi = dpi
                if (dpi is None or auto_dpi) and pdf_path.exists():
                    try:
                        pdf_width, pdf_height = get_pdf_dimensions(pdf_path)
                        calculated_dpi = calculate_optimal_dpi(
                            pdf_width, 
                            pdf_height,
                            max_preview_width=2000,  # Increased from 1800
                            max_preview_height=1600,  # Increased from 1400
                            account_for_trimming=False  # Disabled trimming
                        )
                        if dpi is None:
                            final_dpi = calculated_dpi
                        elif auto_dpi:
                            # Use the smaller of user DPI and calculated DPI to ensure fit
                            final_dpi = min(dpi, calculated_dpi)
                        if verbose:
                            logger.info(f"PDF dimensions: {pdf_width:.1f}x{pdf_height:.1f} pts, using DPI: {final_dpi}")
                    except Exception as e:
                        logger.warning(f"Could not calculate optimal DPI: {e}, using default")
                        if final_dpi is None:
                            final_dpi = 300
                
                if final_dpi is None:
                    final_dpi = 300
                
                # Step 4: Convert to PNG
                if verbose:
                    logger.info(f"Step 4: Converting to PNG (DPI: {final_dpi})...")
                png_path = self.convert_to_png(pdf_path, output_path, dpi=final_dpi, quality=quality)
                
                # Step 4.25: Automatically detect and trim whitespace around content
                # This detects where the image content is located and crops to it with aesthetic padding
                if png_path.exists():
                    try:
                        logger.debug("Automatically detecting content bounds and trimming whitespace...")
                        trim_whitespace_pil(png_path, threshold=240)
                        logger.info("Whitespace trimmed - content bounds detected and cropped")
                    except Exception as e:
                        # PIL may not be available, or trimming failed - not critical, continue
                        logger.warning(f"Could not auto-trim whitespace (continuing without trim): {e}")
                
                # Step 4.5: Check if image fits in preview and adjust if needed
                if png_path.exists():
                    try:
                        from PIL import Image
                        img = Image.open(png_path)
                        img_width, img_height = img.size
                        logger.debug(f"Generated PNG dimensions: {img_width}x{img_height} pixels")
                        
                        # Check if image exceeds preview dimensions (after trimming)
                        max_preview_width = 2000  # Increased from 1800
                        max_preview_height = 1600  # Increased from 1400
                        
                        # If image is larger than preview, we need to recalculate DPI
                        if img_width > max_preview_width or img_height > max_preview_height:
                            # Calculate scale factor needed to fit in preview
                            scale_w = max_preview_width / img_width
                            scale_h = max_preview_height / img_height
                            scale = min(scale_w, scale_h)
                            
                            # Calculate new DPI that would produce the right size
                            # DPI scales linearly with image size
                            # Use 0.85 for very aggressive reduction to ensure fit
                            adjusted_dpi = int(final_dpi * scale * 0.85)  # Changed from 0.90 to 0.85
                            
                            if adjusted_dpi < final_dpi and adjusted_dpi >= 100:  # Lowered minimum from 150 to 100
                                logger.info(
                                    f"Image too large for preview ({img_width}x{img_height}), "
                                    f"reconverting with adjusted DPI: {adjusted_dpi}"
                                )
                                # Reconvert with adjusted DPI
                                png_path = self.convert_to_png(pdf_path, output_path, dpi=adjusted_dpi, quality=quality)
                                final_dpi = adjusted_dpi
                                
                                # Verify new dimensions
                                if png_path.exists():
                                    img = Image.open(png_path)
                                    img_width, img_height = img.size
                                    logger.info(f"Reconverted PNG dimensions: {img_width}x{img_height} pixels at {final_dpi} DPI")
                        
                        logger.debug(f"Final PNG dimensions: {img_width}x{img_height} pixels at {final_dpi} DPI")
                        
                    except ImportError:
                        logger.debug("PIL not available, skipping image size verification")
                    except Exception as e:
                        logger.warning(f"Could not verify/adjust PNG size: {e}")
                
                if verbose:
                    logger.info(f"✅ Image generated successfully at: {png_path}")
                
                return png_path, tikz_code, latex_doc
                
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying...")
                    continue
                else:
                    logger.error(f"Failed after {max_retries + 1} attempts: {e}")
                    raise TikZGeneratorError(f"Failed to generate image: {str(e)}") from e
    
    def cleanup(self):
        """Clean up temporary files and directories."""
        try:
            import shutil
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                logger.debug(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Failed to clean up temporary directory: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup."""
        self.cleanup()


