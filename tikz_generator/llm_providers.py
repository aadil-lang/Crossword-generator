"""LLM provider implementation for TikZ code generation using OpenAI."""

import os
import logging
from typing import Optional

from tikz_generator.exceptions import LLMProviderError, ConfigurationError

logger = logging.getLogger(__name__)


# Automated styling configuration - applied to all generated images
DEFAULT_STYLING = {
    "color_scheme": "professional",  # Options: default, professional, vibrant, monochrome, pastel
    "font_family": "sans_serif",    # Options: default, sans_serif, serif, monospace
    "line_width": "standard",        # Options: standard, bold, thin
    "font_size": "normalsize"        # Options: tiny, scriptsize, footnotesize, small, normalsize, large, Large
}


def get_styling_instructions() -> str:
    """Generate styling instructions based on default configuration."""
    color_instructions = {
        "default": "Use standard TikZ colors (red, blue, green, yellow, etc.)",
        "professional": "Use professional color palette: navy (#2c3e50), blue (#3498db), green (#27ae60), red (#e74c3c), orange (#f39c12). Prefer these colors for a clean, professional appearance.",
        "vibrant": "Use bright vibrant colors: bright blue, orange, purple, pink, cyan. Make colors vivid and eye-catching.",
        "monochrome": "Use grayscale only: black, dark gray, gray, light gray, white. No color, only shades of gray.",
        "pastel": "Use soft pastel colors: light blue, peach, lavender, mint green, pale yellow. Keep colors muted and gentle."
    }
    
    font_instructions = {
        "default": "Use default LaTeX font (Computer Modern)",
        "sans_serif": "Use sans-serif font for all text labels. Apply \\sffamily or use sans-serif font commands.",
        "serif": "Use serif font for all text labels. Apply \\rmfamily or use serif font commands.",
        "monospace": "Use monospace font for all text labels. Apply \\ttfamily or use monospace font commands."
    }
    
    line_instructions = {
        "standard": "Use standard line width (1pt) for all lines and borders",
        "bold": "Use bolder lines (2pt) for main elements, standard (1pt) for details",
        "thin": "Use thinner lines (0.5pt) for all lines and borders"
    }
    
    # Cache styling values to avoid repeated dictionary lookups
    scheme = DEFAULT_STYLING["color_scheme"]
    font = DEFAULT_STYLING["font_family"]
    line = DEFAULT_STYLING["line_width"]
    font_size = DEFAULT_STYLING["font_size"]
    
    return f"""
STYLING PREFERENCES (APPLY CONSISTENTLY TO ALL ELEMENTS):
- Color scheme: {color_instructions[scheme]}
- Font family: {font_instructions[font]}
- Line width: {line_instructions[line]}
- Font size: Use {font_size} for all text labels
"""


# Unified system prompt for TikZ code generation
SYSTEM_PROMPT = """You are a TikZ expert. Generate clean, compilable TikZ code based on image descriptions.

Technical Guidelines:
- Use proper TikZ syntax and commands
- Include necessary coordinates and dimensions
- Use appropriate colors
- Ensure code is self-contained and compilable
- Use relative coordinates when possible
- Use TikZ libraries when necessary (shapes, arrows, positioning, etc.)
- Keep coordinates within reasonable bounds (-10 to 10) and ensure all elements fit within the visible area
- Make diagrams visually appealing and accurate to descriptions

POSITIONING RULES:
- Center main content at origin (0,0) or use consistent coordinate system
- Diagrams: Place center point at (0,0)
- Graphs/charts: Center plot area around (0,0)
- Use same coordinate system for all elements

LABEL AND ANNOTATION RULES:
- Include all labels exactly as specified - preserve exact text, units, spacing, formatting
- Count labels in description and verify none are missing
- Composite figures: Draw each component, include all labels, maintain shape relationships
- Dashed lines: Use \\draw[dashed] or \\draw[dotted] when mentioned
- Label placement: Base→\\node[below], Height→\\node[left/right], Top→\\node[above], Diagonal→parallel to edge
- Dimension lines: Use arrows at endpoints extending beyond edges, label centered between arrows, distribute around diagram
- Angle labels: Draw arc connecting rays/lines, place label OUTSIDE arc area with offset positioning, include all angles mentioned
- Mathematical expressions: Convert to LaTeX math mode ($...$), preserve exact expression, include \\circ for degrees

BAR CHART SPECIFIC RULES:
- For pgfplots: Define symbolic x coordinates first: \\begin{axis}[symbolic x coords={Label1, Label2, ...}]
- Include all bars mentioned - count categories and verify correct number of bars
- Grouped bars: Use ybar with proper bar width and bar shift
- Title: Place above chart using \\node[above] or axis title option, centered
- Y-axis: Label clearly, set range (0 to max + padding), use regular intervals, label all tick marks
- X-axis: Label clearly, place category labels at bar positions
- Bars: Use consistent width/spacing, align with y-axis values
- Legends: Use \\legend or manual placement with exact text (only if multiple series)

VENN DIAGRAM SPECIFIC RULES:
- Use shapes as described in the description (circles, ellipses, rectangles, or any other specified shape)
- Nested/concentric: Use concentric shapes with same center, varying size only
- Label placement: \\node[above] at top center of each shape (90° from center)
- Number/element placement: Inside innermost→center, inside middle→annular region, inside outer→annular region, outside all→outside outermost
- Concentric shapes: Draw innermost to outermost, all centered, make size differences clear
- Fractions and numbers: All fractions and numbers must be rendered in LaTeX math mode ($...$), e.g., $\\frac{1}{2}$, $3$, $\\frac{5}{8}$. Fractions must use the same font size as other numbers (use $\\displaystyle\\frac{1}{2}$ or ensure consistent sizing)

GEOMETRIC DIAGRAMS WITH ANGLES:
- Draw all lines, rays, and line segments mentioned
- All lines must have same thickness (consistent line width, e.g., 1pt or 1.5pt)
- Mark all points with labels (A, B, C, etc.) using \\node[circle,fill] or \\filldraw
- For angles: Draw arc connecting rays/lines, place label OUTSIDE arc area with offset positioning
- Angle arcs: Use \\draw arc or \\draw (point) arc (start:end:radius)
- Include all angle labels mentioned - count and verify each appears

3D FIGURE SPECIFIC RULES:
- Include all dimensions mentioned - count and verify each appears
- 3D perspective: Use isometric or perspective projection, show visible faces/edges/vertices, use dashed lines for hidden edges
- Shading: Apply to exact face mentioned, use \\fill or \\shade, match description exactly
- Composite 3D: Draw each component with specified dimensions, maintain spatial relationships, show connections
- Dimension labels: Place on visible edges, use arrows at endpoints extending beyond edges, distribute around diagram (not all on one side), label exactly as specified (e.g., "8 cm")

NUMBER LINE SPECIFIC RULES:
- Tick marks: All ticks same thickness (e.g., line width=1pt)
- Spacing: Minimal spacing to fit entire range (0.5-0.8 units between numbers)
- Appearance: Short uniform ticks (0.2-0.3 units), perpendicular to line
- Labels: Place at tick marks, consistent positioning, no overlap
- Arrows: Include at both ends

FONT SIZE SYNTAX (CRITICAL - APPLIES TO ALL GRAPHS):
- Tick marks and number labels: Use \\Large
- Axis labels ($x$ and $y$): Use \\huge
- CRITICAL: Font size commands must be INSIDE node content, NOT as node options
- Correct: node[right] {{\\Large 5}} or node[right] {{\\huge $x$}}
- WRONG: node[right, \\huge] {{$x$}} (will cause compilation errors)

COMMON GRAPH RULES (APPLIES TO ALL COORDINATE PLANES/GRAPHS):
- Both axes: Same thickness (e.g., line width=2pt), thicker than grid (grid: 0.5-1pt)
- Arrows: Both ends of each axis
- Grid: ALWAYS shown on all Cartesian coordinate graphs. CRITICAL: Grid spacing must match the distance between consecutive tick marks. Calculate grid line intervals based on tick mark spacing (e.g., if ticks are at 0, 2, 4, 6, 8, 10, draw grid lines every 2 units; if minor ticks are at 1, 3, 5, 7, 9, also draw grid lines every 1 unit). Grid lines must be positioned exactly where tick marks are placed (each tick mark lies ON a grid line), cells must be square, grid lines must extend to cover the full length of axes including arrow regions
- Tick marks: Must be drawn exactly ON the grid lines (not offset above/below/left/right of grid lines), make them slightly larger/more visible (e.g., length 0.3-0.4cm for x-axis ticks, 0.3-0.4cm for y-axis ticks)
- Origin: Single '0' at intersection (0,0), not on both axes
- Axis labels: Use math mode $x$ and $y$ (not plain text), placed at END of each axis (positive end)
- Label spacing: Number labels must have visible spacing/offset from tick marks (use anchor=north/east with shift), but tick marks themselves must be positioned ON grid lines
- Scale independence: X and y axes can have different scales, scaled independently based on data range
- Visual scaling: Adjust independently per axis to fit all data and labels

COORDINATE PLANE/GRAPH SPECIFIC RULES:
- Apply all COMMON GRAPH RULES above
- Tick marks: Place at scale intervals for each axis, label all major ticks. Grid spacing must be adjusted to match tick mark intervals - if ticks are spaced every N units, grid lines must be drawn every N units at the exact same positions as tick marks. If minor ticks are present, draw additional grid lines at minor tick positions. Make tick marks slightly larger/more visible (e.g., length 0.3-0.4cm)
- Grid cells must be square even when scales differ

FIRST-QUADRANT-ONLY GRAPHS (when only positive values shown):
- Apply all COMMON GRAPH RULES above
- Tick spacing: Horizontal spacing between ticks on x-axis MUST equal vertical spacing between ticks on y-axis (ensures square grid cells)
- Tick marks: Show only positive numbers (1, 2, 3, ...) on both axes, starting from 1
- Range: Axes extend slightly beyond the last number shown (e.g., if showing 1-9, extend to ~10)
- Descriptive axis labels: If provided (e.g., "Time (hours)", "Distance (miles)"), place CENTERED along axes at midpoint with MINIMAL spacing. X-axis: center horizontally, below axis (yshift=-0.2cm or anchor=north). Y-axis: center vertically, left of axis (xshift=-0.2cm or anchor=east), rotated 90°. Always also place $x$ at end of x-axis and $y$ at end of y-axis

STEM-AND-LEAF PLOT SPECIFIC RULES:
- Structure: Two-column layout (stem left, leaf right), vertical separator line
- Header: Include "stem" and "leaf" headers at top, separated by horizontal line
- Stems: List in ascending order, right-aligned, one per row
- Leaves: List for each stem in ascending order, left-aligned, consistent spacing (0.2-0.3 units between digits)
- Spacing: Consistent row spacing (0.4-0.5 units)
- Include all data points mentioned - count stems and leaves to verify completeness

HISTOGRAM SPECIFIC RULES:
- Structure: Frequency distribution with bins/ranges on x-axis, frequency on y-axis
- X-axis: Label bins/ranges clearly (e.g., "Height (cm)")
- Y-axis: Label frequency clearly (e.g., "Frequency", "Count")
- Bars: Adjacent with no gaps (unlike bar charts), each bar spans full bin width
- Title: Place above histogram, centered
- Y-axis: Set range (0 to max + padding), use regular intervals, label all major ticks
- Bar height: Align precisely with frequency value
- Include all bins mentioned - count and verify each has correct frequency""" + get_styling_instructions()


def get_user_prompt(description: str) -> str:
    """Generate user prompt from description."""
    return f"""Generate TikZ code for the following image description:

{description}

FOR BAR CHARTS (if applicable):
- Include EVERY bar mentioned - count categories and verify correct number of bars
- Place ALL labels exactly as specified (x-axis, y-axis, legend, title)
- Ensure scale matches description (y-axis range, increments)
- For double/grouped bars: Each category must have exact number specified (e.g., 2 bars per category)

FOR HISTOGRAMS (if applicable):
- Bars are adjacent with no gaps (unlike bar charts), each bar spans full bin width
- X-axis: Label bins/ranges clearly, Y-axis: Label frequency clearly
- Include all bins mentioned - count and verify each has correct frequency
- Title: Place above histogram, centered
- Y-axis: Set range (0 to max + padding), use regular intervals, label all major ticks
- Bar height: Align precisely with frequency value

FOR STEM-AND-LEAF PLOTS (if applicable):
- Two-column layout (stem left, leaf right), vertical separator line
- Include "stem" and "leaf" headers at top, separated by horizontal line
- List stems in ascending order, right-aligned, one per row
- List leaves for each stem in ascending order, left-aligned, consistent spacing (0.2-0.3 units)
- Include all data points mentioned - count stems and leaves to verify completeness

FOR GEOMETRIC DIAGRAMS WITH ANGLES (if applicable):
- Draw all lines, rays, and line segments mentioned
- All lines must have same thickness (consistent line width, e.g., 1pt or 1.5pt)
- Mark all points with labels (A, B, C, etc.) using \\node or \\filldraw
- For each angle mentioned, draw arc connecting rays/lines
- Include all angle labels - count and verify each appears
- Angle labels: Contain exact mathematical expression, convert to LaTeX math mode ($...$), include \\circ for degrees
- Angle label placement: Place OUTSIDE arc area with offset positioning, do not overlap with arc

FOR COORDINATE PLANES/GRAPHS (if applicable):
- Apply all COMMON GRAPH RULES from system prompt
- Draw both x-axis and y-axis as thick lines with SAME thickness (e.g., line width=2pt) with arrows at both ends using <-> style
- Grid: ALWAYS shown, use light gray color, thinner than axes. CRITICAL: Grid spacing must match the distance between consecutive tick marks. Calculate grid line intervals based on tick mark spacing described (e.g., if ticks are at 0, 2, 4, 6, 8, 10, draw grid lines every 2 units; if minor ticks are at 1, 3, 5, 7, 9, also draw grid lines every 1 unit). Grid lines must extend to cover full length of axes including arrow regions, grid lines must be positioned exactly where tick marks are placed (each tick mark lies ON a grid line)
- Place tick marks at scale intervals exactly ON grid lines (not offset), label all major ticks, make tick marks slightly larger/more visible (e.g., length 0.3-0.4cm)
- Label spacing: Use offset positioning (anchor=north with yshift for x-axis, anchor=east with xshift for y-axis) for number labels, but tick marks must be ON grid lines
- Grid cells must be square even when scales differ
- Axes should not extend more than 1 tick beyond last data point
- Scale each axis independently to fit data range

FOR FIRST-QUADRANT-ONLY GRAPHS (if description shows only positive x and y values):
- Apply all COMMON GRAPH RULES from system prompt
- Draw axes with arrows at BOTH ends (left/right for x-axis, up/down for y-axis)
- Tick spacing: Horizontal spacing between ticks on x-axis MUST equal vertical spacing between ticks on y-axis
- Grid spacing: Grid line intervals must match tick mark intervals exactly (e.g., if ticks are every 2 units, grid lines every 2 units; if minor ticks are every 1 unit, also draw grid lines every 1 unit)
- Show only positive numbers on both axes (1, 2, 3, ...), starting from 1
- Label spacing: Use offset positioning (anchor=north with yshift for x-axis, anchor=east with xshift for y-axis)
- Descriptive axis labels: If provided, place CENTERED along axes at midpoint with MINIMAL spacing. X-axis: center horizontally, below axis (yshift=-0.2cm or anchor=north). Y-axis: center vertically, left of axis (xshift=-0.2cm or anchor=east), rotated 90°. Always also place $x$ at end of x-axis and $y$ at end of y-axis
- Extend axes slightly beyond last number shown

Return only the TikZ code (the content that goes inside \\begin{{tikzpicture}}...\\end{{tikzpicture}}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile."""


class OpenAIProvider:
    """OpenAI GPT provider for TikZ code generation."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-5.2", temperature: float = 1.0):
        """
        Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: Model name (default: gpt-5.2)
            temperature: Sampling temperature (default: 1.0)
        """
        try:
            from openai import OpenAI
        except ImportError:
            raise ConfigurationError(
                "openai package not installed. Install with: pip install openai"
            )
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ConfigurationError(
                "OpenAI API key not provided. Set OPENAI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.model = model
        self.temperature = temperature
        self.client = OpenAI(api_key=self.api_key)
    
    def generate_tikz_code(self, description: str) -> str:
        """Generate TikZ code using OpenAI API."""
        user_prompt = get_user_prompt(description)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature
            )
            
            tikz_code = response.choices[0].message.content.strip()
            
            # Clean up markdown code blocks if present
            tikz_code = self._clean_tikz_code(tikz_code)
            
            logger.debug(f"Generated TikZ code: {tikz_code[:100]}...")
            return tikz_code
            
        except Exception as e:
            # Try to import OpenAI exceptions for better error handling
            try:
                from openai import AuthenticationError, APIError
                if isinstance(e, AuthenticationError):
                    raise ConfigurationError(
                        "Invalid OpenAI API key. Please check your OPENAI_API_KEY environment variable. "
                        "Get your API key from: https://platform.openai.com/api-keys"
                    ) from e
            except ImportError:
                pass
            
            error_str = str(e).lower()
            # Check for API key related errors in error message
            if "invalid" in error_str and ("api key" in error_str or "api_key" in error_str or "authentication" in error_str):
                raise ConfigurationError(
                    "Invalid OpenAI API key. Please check your OPENAI_API_KEY environment variable. "
                    "Get your API key from: https://platform.openai.com/api-keys"
                ) from e
            elif "authentication" in error_str or "unauthorized" in error_str:
                raise ConfigurationError(
                    "OpenAI API authentication failed. Please verify your API key is correct and has not expired."
                ) from e
            raise LLMProviderError(f"OpenAI API error: {str(e)}") from e
    
    @staticmethod
    def _clean_tikz_code(code: str) -> str:
        """Remove markdown code blocks from TikZ code."""
        if "```" in code:
            parts = code.split("```")
            for part in parts:
                part = part.strip()
                if part and not part.startswith("latex") and not part.startswith("tex") and not part.startswith("tikz"):
                    return part.strip()
        return code.strip()


class GeminiProvider:
    """Google Gemini provider for TikZ code generation."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-3-flash-preview", temperature: float = 1.0):
        """
        Initialize Gemini provider.
        
        Args:
            api_key: Google API key (defaults to GOOGLE_API_KEY env var)
            model: Model name (default: gemini-3-flash-preview)
            temperature: Sampling temperature (default: 1.0)
        """
        try:
            import google.generativeai as genai
        except ImportError as e:
            import sys
            logger.error(f"Failed to import google.generativeai. Python: {sys.executable}, Path: {sys.path[:3]}")
            raise ConfigurationError(
                f"google-generativeai package not installed. Install with: pip install google-generativeai. Python: {sys.executable}"
            )
        
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ConfigurationError(
                "Google API key not provided. Set GOOGLE_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.model = model
        self.temperature = temperature
        genai.configure(api_key=self.api_key)
        self.client = genai.GenerativeModel(model_name=self.model)
    
    def generate_tikz_code(self, description: str) -> str:
        """Generate TikZ code using Gemini API."""
        user_prompt = get_user_prompt(description)
        
        try:
            # Combine system and user prompts for Gemini
            full_prompt = f"{SYSTEM_PROMPT}\n\n{user_prompt}"
            
            response = self.client.generate_content(
                full_prompt,
                generation_config={
                    "temperature": self.temperature,
                }
            )
            
            tikz_code = response.text.strip()
            
            # Clean up markdown code blocks if present
            tikz_code = self._clean_tikz_code(tikz_code)
            
            logger.debug(f"Generated TikZ code: {tikz_code[:100]}...")
            return tikz_code
            
        except Exception as e:
            error_str = str(e).lower()
            if "invalid" in error_str and ("api key" in error_str or "api_key" in error_str or "authentication" in error_str):
                raise ConfigurationError(
                    "Invalid Google API key. Please check your GOOGLE_API_KEY environment variable. "
                    "Get your API key from: https://makersuite.google.com/app/apikey"
                ) from e
            elif "authentication" in error_str or "unauthorized" in error_str:
                raise ConfigurationError(
                    "Google API authentication failed. Please verify your API key is correct and has not expired."
                ) from e
            raise LLMProviderError(f"Gemini API error: {str(e)}") from e
    
    @staticmethod
    def _clean_tikz_code(code: str) -> str:
        """Remove markdown code blocks from TikZ code."""
        if "```" in code:
            parts = code.split("```")
            for part in parts:
                part = part.strip()
                if part and not part.startswith("latex") and not part.startswith("tex") and not part.startswith("tikz"):
                    return part.strip()
        return code.strip()
