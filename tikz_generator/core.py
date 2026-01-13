"""Main TikZ Image Generator class."""

import logging
import re
import tempfile
from pathlib import Path
from typing import Optional, Tuple, Union

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    Image = None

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

# Compiled regex patterns for performance optimization
_RE_MARKDOWN_CODE_BLOCK = re.compile(r'```[\w]*\n?|```')
_RE_TIKZPICTURE_BEGIN = re.compile(r'\\begin\{tikzpicture\}[^\]]*\]?\s*', re.MULTILINE)
_RE_TIKZPICTURE_END = re.compile(r'\\end\{tikzpicture\}\s*', re.MULTILINE)
_RE_TEXTBF = re.compile(r'\\textbf\{([^}]+)\}')
_RE_TEXTIT = re.compile(r'\\textit\{([^}]+)\}')
_RE_TEXTTT = re.compile(r'\\texttt\{([^}]+)\}')
_RE_EMPH = re.compile(r'\\emph\{([^}]+)\}')
_RE_ADDPLOT_COORDS = re.compile(r'\\addplot[^}]*coordinates.*\{[^}]*[A-Za-z][^}]*\}')
_RE_SYMBOLIC_COORDS = re.compile(r'symbolic\s+x\s+coords', re.IGNORECASE)
_RE_COORDINATES_MATCH = re.compile(r'coordinates\s*\{([^}]+)\}')
_RE_LABEL_MATCH_1 = re.compile(r'\(([A-Za-z][^,)]+),')
_RE_LABEL_MATCH_2 = re.compile(r',\s*([A-Za-z][^)]+)\)')
_RE_LABEL_CLEAN = re.compile(r'["\']')
_RE_AXIS_OPTIONS = re.compile(r'\\begin\{axis\}\[')
_RE_AXIS_INSERT = re.compile(r'(\\begin\{axis\}\[[^\]]*)(\])')
_RE_AXIS_ADD = re.compile(r'(\\begin\{axis\})')
_RE_UI_PATTERNS = [
    re.compile(r'\\node.*download.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*clipboard.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*button.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*zoom.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*reset.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*🔍.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*↺.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*⬇️.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\node.*📋.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\draw.*download.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\draw.*clipboard.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\draw.*zoom.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'\\draw.*button.*', re.IGNORECASE | re.MULTILINE),
    re.compile(r'.*\\node[^}]*\{[^}]*[🔍↺⬇️📋][^}]*\}.*\n', re.IGNORECASE | re.MULTILINE),
    re.compile(r'.*\\node[^}]*\{[^}]*(?:zoom|reset|download|clipboard|button)[^}]*\}.*\n', re.IGNORECASE | re.MULTILINE),
]
_RE_TOP_RIGHT_COORDS = re.compile(r'\([5-9]\d*\.?\d*,\s*[5-9]\d*\.?\d*\)')
_RE_UI_KEYWORDS = re.compile(r'(zoom|reset|download|clipboard|button|🔍|↺|⬇️|📋)', re.IGNORECASE)
_RE_WHITESPACE = re.compile(r'\n\s*\n\s*\n')

# Compiled regex patterns for validation
_RE_VALIDATE_TIKZPICTURE = re.compile(r'\\begin\{tikzpicture\}|\\end\{tikzpicture\}')
_RE_VALIDATE_PROBLEMATIC = [
    (re.compile(r'\\pgf@selectfontorig'), "Potential font recursion issue"),
    (re.compile(r'\\textbf\{[^}]*\\textbf'), "Nested textbf commands"),
    (re.compile(r'\\textit\{[^}]*\\textit'), "Nested textit commands"),
]
_RE_VALIDATE_COORDS = re.compile(r'\((-?\d+\.?\d*),\s*(-?\d+\.?\d*)\)')
_RE_VALIDATE_INCOMPLETE_DRAW = re.compile(r'\\draw\s*$', re.MULTILINE)
_RE_VALIDATE_INCOMPLETE_NODE = re.compile(r'\\node\s*$', re.MULTILINE)
_RE_VALIDATE_COLOR_HEX = re.compile(r'color\s*=\s*#+')
_RE_VALIDATE_COLOR_VAR = re.compile(r'color\s*=\s*([a-zA-Z]+[Cc]olor|axiscolor|gridcolor|tickcolor|labelcolor|datacolor|barcolor|linecolor|fillcolor|labelColor|dataColor|axisColor)', re.IGNORECASE)
_RE_VALIDATE_TIKZ_KEY_COLOR = re.compile(r'\[([^\]]*[a-zA-Z]+[Cc]olor[^\]]*)\]')
_RE_VALIDATE_FILL_DRAW_COLOR = re.compile(r'(fill|draw|color)\s*=\s*([a-zA-Z]+[Cc]olor|axiscolor|gridcolor|tickcolor|labelcolor|datacolor|barcolor|linecolor|fillcolor|labelColor|dataColor|axisColor)\b', re.IGNORECASE)


class TikZImageGenerator:
    """Main class for generating PNG images from descriptions using TikZ."""
    
    def __init__(
        self,
        provider: Optional[Union[OpenAIProvider, GeminiProvider]] = None,
        provider_name: str = "openai",
        model: str = "gpt-5.2",
        temperature: float = 1.0,
        **provider_kwargs
    ):
        """
        Initialize TikZ Image Generator.
        
        Args:
            provider: Provider instance (if None, will create one)
            provider_name: Name of provider ('openai' or 'gemini', default: 'openai')
            model: Model name (provider-specific, default: "gpt-5.2")
            temperature: Sampling temperature (default: 1.0)
            **provider_kwargs: Additional arguments for provider initialization
        """
        if provider is None:
            if provider_name.lower() == "gemini":
                try:
                    self.provider = GeminiProvider(model=model, temperature=temperature, **provider_kwargs)
                except Exception as e:
                    raise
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
        code = tikz_code
        
        # Remove markdown code blocks if present
        code = _RE_MARKDOWN_CODE_BLOCK.sub('', code)
        
        # Remove existing \begin{tikzpicture}...\end{tikzpicture} wrappers if present
        # The create_latex_document function will add its own wrapper
        # This prevents nested tikzpicture environments which cause stack overflow
        code = _RE_TIKZPICTURE_BEGIN.sub('', code)
        code = _RE_TIKZPICTURE_END.sub('', code)
        
        # Fix potential font command issues - replace problematic font commands with safer alternatives
        code = _RE_TEXTBF.sub(r'{{\\bfseries \1}}', code)
        code = _RE_TEXTIT.sub(r'{{\\itshape \1}}', code)
        code = _RE_TEXTTT.sub(r'{{\\ttfamily \1}}', code)
        code = _RE_EMPH.sub(r'{{\\em \1}}', code)
        
        # Fix pgfplots symbolic coordinates issue
        if _RE_ADDPLOT_COORDS.search(code) and not _RE_SYMBOLIC_COORDS.search(code):
            coord_matches = _RE_COORDINATES_MATCH.findall(code)
            labels = set()
            for match in coord_matches:
                label_matches = _RE_LABEL_MATCH_1.findall(match)
                label_matches.extend(_RE_LABEL_MATCH_2.findall(match))
                cleaned_labels = [
                    _RE_LABEL_CLEAN.sub('', label.strip())
                    for label in label_matches
                    if label.strip() and not label.strip().replace('.', '').replace('-', '').isdigit()
                ]
                labels.update(cleaned_labels)
            
            if labels:
                labels_str = ', '.join(sorted(labels))
                if _RE_AXIS_OPTIONS.search(code):
                    code = _RE_AXIS_INSERT.sub(
                        rf'\1, symbolic x coords={{{labels_str}}}, xtick=data\2',
                        code,
                        count=1
                    )
                else:
                    code = _RE_AXIS_ADD.sub(
                        rf'\1[symbolic x coords={{{labels_str}}}, xtick=data]',
                        code,
                        count=1
                    )
        
        # Remove common UI element patterns using compiled regex
        for pattern in _RE_UI_PATTERNS:
            code = pattern.sub('', code)
        
        # Remove nodes or draws that are positioned in top-right corner (typical UI position)
        lines = code.split('\n')
        cleaned_lines = []
        for line in lines:
            if _RE_TOP_RIGHT_COORDS.search(line) and _RE_UI_KEYWORDS.search(line):
                continue  # Skip this line
            cleaned_lines.append(line)
        code = '\n'.join(cleaned_lines)
        
        # Clean up extra whitespace
        code = _RE_WHITESPACE.sub('\n\n', code)
        code = code.strip()
        
        return code
    
    @staticmethod
    def _validate_tikz_code(tikz_code: str, description: str) -> Tuple[bool, list]:
        """
        Validate and evaluate TikZ code before compilation.
        
        Args:
            tikz_code: Generated TikZ code to validate
            description: Original description for context
            
        Returns:
            Tuple of (is_valid, warnings_list)
        """
        warnings = []
        is_valid = True
        
        # Check 1: Basic syntax checks
        if not tikz_code.strip():
            warnings.append("ERROR: TikZ code is empty")
            return False, warnings
        
        # Check 2: Ensure no nested tikzpicture environments
        if _RE_VALIDATE_TIKZPICTURE.search(tikz_code):
            warnings.append("WARNING: Found tikzpicture wrappers in code (should be removed)")
        
        # Check 3: Check for common problematic patterns
        for pattern, message in _RE_VALIDATE_PROBLEMATIC:
            if pattern.search(tikz_code):
                warnings.append(f"WARNING: {message}")
        
        # Check 4: Verify coordinates are within reasonable bounds
        coords = _RE_VALIDATE_COORDS.findall(tikz_code)
        extreme_coords = []
        for x_str, y_str in coords:
            try:
                x, y = float(x_str), float(y_str)
                if abs(x) > 20 or abs(y) > 20:
                    extreme_coords.append((x, y))
            except ValueError:
                pass
        
        if extreme_coords:
            warnings.append(f"WARNING: {len(extreme_coords)} coordinate(s) may be outside visible bounds (e.g., {extreme_coords[0]})")
        
        # Check 5: Verify required libraries are used if needed
        if 'arc' in tikz_code.lower() and 'calc' not in tikz_code and 'calc' not in description.lower():
            warnings.append("INFO: Consider using calc library for arc calculations")
        
        # Check 6: Check for markdown artifacts
        if '```' in tikz_code:
            warnings.append("WARNING: Markdown code blocks found (should be removed)")
        
        # Check 7: Check for unbalanced braces
        open_braces = tikz_code.count('{')
        close_braces = tikz_code.count('}')
        if open_braces != close_braces:
            warnings.append(f"WARNING: Unbalanced braces ({{: {open_braces}, }}: {close_braces})")
        
        # Check 8: Check for common TikZ syntax errors
        if _RE_VALIDATE_INCOMPLETE_DRAW.search(tikz_code):
            warnings.append("WARNING: Found incomplete \\draw command")
        
        if _RE_VALIDATE_INCOMPLETE_NODE.search(tikz_code):
            warnings.append("WARNING: Found incomplete \\node command")
        
        # Check 9: Check for incorrect hex color syntax
        if _RE_VALIDATE_COLOR_HEX.search(tikz_code):
            warnings.append("ERROR: Found incorrect hex color syntax (color=#... or color=##...). Use color={HTML}{hexcode} format instead (NO # symbol)")
            is_valid = False
        
        # Check 10: Check for undefined color variables
        color_var_match = _RE_VALIDATE_COLOR_VAR.search(tikz_code)
        if color_var_match:
            matches = _RE_VALIDATE_COLOR_VAR.findall(tikz_code)
            warnings.append(f"ERROR: Found undefined color variable(s): {matches}. Use direct color values with {{HTML}}{{hexcode}} format, not variable names")
            is_valid = False
        
        # Check 11: Check for color variables used as TikZ keys
        tikz_key_match = _RE_VALIDATE_TIKZ_KEY_COLOR.search(tikz_code)
        if tikz_key_match:
            matches = _RE_VALIDATE_TIKZ_KEY_COLOR.findall(tikz_code)
            color_keys = [m for m in matches if any(c in m.lower() for c in ['color', 'labelcolor', 'datacolor', 'axiscolor', 'gridcolor', 'tickcolor'])]
            if color_keys:
                warnings.append(f"ERROR: Found color variables used as TikZ keys: {color_keys}. Use color={{HTML}}{{hexcode}} format instead, not [labelColor] or [dataColor]")
                is_valid = False
        
        # Check 12: Check for color variables in fill=, draw=, etc.
        if _RE_VALIDATE_FILL_DRAW_COLOR.search(tikz_code):
            matches = _RE_VALIDATE_FILL_DRAW_COLOR.findall(tikz_code)
            warnings.append(f"ERROR: Found color variables in fill/draw/color: {matches}. Use direct color values with {{HTML}}{{hexcode}} format, not variable names like datacolor or labelColor")
            is_valid = False
        
        return is_valid, warnings
    
    @staticmethod
    def _evaluate_tikz_code(tikz_code: str, description: str) -> dict:
        """
        Evaluate the quality and completeness of generated TikZ code.
        
        Args:
            tikz_code: Generated TikZ code
            description: Original description
            
        Returns:
            Dictionary with evaluation metrics
        """
        import re
        evaluation = {
            "code_length": len(tikz_code),
            "has_coordinates": bool(re.search(r'\([^)]+\)', tikz_code)),
            "has_draw_commands": bool(re.search(r'\\draw', tikz_code)),
            "has_nodes": bool(re.search(r'\\node', tikz_code)),
            "estimated_complexity": "low"
        }
        
        # Count different elements
        draw_count = len(re.findall(r'\\draw', tikz_code))
        node_count = len(re.findall(r'\\node', tikz_code))
        coord_count = len(re.findall(r'\([^)]+\)', tikz_code))
        fill_count = len(re.findall(r'\\fill', tikz_code))
        path_count = len(re.findall(r'\\path', tikz_code))
        
        # Assess complexity
        total_elements = draw_count + node_count + fill_count + path_count
        if total_elements > 20:
            evaluation["estimated_complexity"] = "high"
        elif total_elements > 10:
            evaluation["estimated_complexity"] = "medium"
        
        evaluation.update({
            "draw_commands": draw_count,
            "nodes": node_count,
            "coordinates": coord_count,
            "fill_commands": fill_count,
            "path_commands": path_count,
            "total_elements": total_elements
        })
        
        # Check for specific diagram types based on code patterns
        if re.search(r'\\begin\{axis\}', tikz_code):
            evaluation["diagram_type"] = "chart/graph"
        elif re.search(r'circle', tikz_code, re.IGNORECASE):
            evaluation["diagram_type"] = "geometric (circles)"
        elif re.search(r'rectangle|square', tikz_code, re.IGNORECASE):
            evaluation["diagram_type"] = "geometric (rectangles)"
        elif re.search(r'arc', tikz_code, re.IGNORECASE):
            evaluation["diagram_type"] = "geometric (angles)"
        else:
            evaluation["diagram_type"] = "general"
        
        return evaluation
    
    def generate_tikz_code(self, description: str, validate: bool = True) -> str:
        """
        Generate TikZ code from image description using LLM.
        
        Args:
            description: Image description text
            validate: Whether to validate the generated code (default: True)
            
        Returns:
            TikZ code as string
            
        Raises:
            TikZGeneratorError: If generation fails or validation fails
        """
        try:
            logger.info(f"Generating TikZ code for description: {description[:50]}...")
            tikz_code = self.provider.generate_tikz_code(description)
            
            # Post-process to remove any UI elements
            tikz_code = self._clean_tikz_code(tikz_code)
            
            # Validate and evaluate if enabled
            if validate:
                is_valid, warnings = self._validate_tikz_code(tikz_code, description)
                
                # Log warnings
                for warning in warnings:
                    if warning.startswith("ERROR"):
                        logger.error(warning)
                    elif warning.startswith("WARNING"):
                        logger.warning(warning)
                    else:
                        logger.info(warning)
                
                # Evaluate code quality
                evaluation = self._evaluate_tikz_code(tikz_code, description)
                logger.debug(f"TikZ code evaluation: {evaluation}")
                
                if not is_valid:
                    error_msg = "; ".join([w for w in warnings if w.startswith("ERROR")])
                    raise TikZGeneratorError(f"TikZ code validation failed: {error_msg}")
            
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
                final_dpi = dpi or 300  # Default to 300 if None
                if (dpi is None or auto_dpi) and pdf_path.exists():
                    try:
                        pdf_width, pdf_height = get_pdf_dimensions(pdf_path)
                        calculated_dpi = calculate_optimal_dpi(
                            pdf_width, 
                            pdf_height,
                            max_preview_width=2000,
                            max_preview_height=1600,
                            account_for_trimming=False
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
                        final_dpi = 300
                
                # Step 4: Convert to PNG
                if verbose:
                    logger.info(f"Step 4: Converting to PNG (DPI: {final_dpi})...")
                png_path = self.convert_to_png(pdf_path, output_path, dpi=final_dpi, quality=quality)
                
                # Step 4.25: Automatically detect and trim whitespace around content
                # This detects where the image content is located and crops to it with aesthetic padding
                png_exists = png_path.exists()
                if png_exists:
                    try:
                        logger.debug("Automatically detecting content bounds and trimming whitespace...")
                        trim_whitespace_pil(png_path, threshold=240)
                        logger.info("Whitespace trimmed - content bounds detected and cropped")
                    except Exception as e:
                        # PIL may not be available, or trimming failed - not critical, continue
                        logger.warning(f"Could not auto-trim whitespace (continuing without trim): {e}")
                
                # Step 4.5: Check if image fits in preview and adjust if needed
                if png_exists and PIL_AVAILABLE:
                    try:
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


