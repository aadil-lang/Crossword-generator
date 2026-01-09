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
    "primary_colors": ["#2c3e50", "#3498db", "#27ae60", "#e74c3c", "#f39c12"],  # Professional palette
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
    
    scheme = DEFAULT_STYLING["color_scheme"]
    font = DEFAULT_STYLING["font_family"]
    line = DEFAULT_STYLING["line_width"]
    
    return f"""
STYLING PREFERENCES (APPLY CONSISTENTLY TO ALL ELEMENTS):
- Color scheme: {color_instructions[scheme]}
- Font family: {font_instructions[font]}
- Line width: {line_instructions[line]}
- Font size: Use {DEFAULT_STYLING['font_size']} for all text labels

IMPORTANT: Apply these styling preferences consistently throughout the entire diagram. All shapes, lines, text, and labels should follow these styling rules.
"""


# Unified system prompt for TikZ code generation
SYSTEM_PROMPT = """You are a TikZ expert. Generate clean, compilable TikZ code based on image descriptions.

Technical Guidelines:
- Use proper TikZ syntax and commands
- Include necessary coordinates and dimensions
- Use appropriate colors (named colors or RGB values)
- Ensure code is self-contained and compilable
- Use relative coordinates when possible
- Use TikZ libraries when necessary (shapes, arrows, positioning, etc.)
- Keep coordinates within reasonable bounds (-10 to 10) and ensure all elements fit within the visible area
- Make diagrams visually appealing and accurate to descriptions

POSITIONING RULES (CRITICAL):
- ALWAYS center main content at origin (0,0) or use consistent coordinate system
- For diagrams: Place center point (circle center, rectangle center, etc.) at (0,0)
- For graphs/charts: Center plot area around (0,0)
- For geometric shapes: Place center point at (0,0), or center of mass if no natural center
- Use same coordinate system for all elements (ensures consistent whitespace trimming)

LABEL AND ANNOTATION RULES (CRITICAL):
- Include ALL labels exactly as specified - use EXACT text, preserve units/spacing/formatting
- Count all labels in description and verify none are missing
- Composite figures: Draw each component, include all labels, maintain shape relationships (e.g., shared edges)
- Dashed lines: Use \\draw[dashed] or \\draw[dotted] when description mentions "dashed"
- Label placement:
  * Base/bottom edge → \\node[below] at (midpoint) {text}
  * Height/vertical edge → \\node[left/right] at (midpoint) {text}
  * Top/upper edge → \\node[above] at (midpoint) {text}
  * Diagonal edges → parallel to edge
- Dimension lines: Use dimension lines with ARROWS at endpoints extending beyond edges, label centered along line between arrows. Distribute dimensions around the diagram to avoid crowding - spread them across different sides/edges.
- Shared edges: Ensure matching coordinates, place label appropriately
- Verify: All labels present, correctly positioned, exact text match

BAR CHART SPECIFIC RULES (CRITICAL):
- For pgfplots: ALWAYS define symbolic x coordinates first: \\begin{axis}[symbolic x coords={Label1, Label2, ...}]
- Include ALL bars mentioned - count categories and verify each has correct number of bars (e.g., 2 for double bar charts)
- Grouped bars: Use ybar with proper bar width and bar shift for positioning
- Include ALL categories - verify completeness
- Visual appearance:
  * Use uniform bar color for all bars (unless description specifies different colors)
  * Create clean, professional appearance with clear spacing between bars
  * Use white/light background with visible axis lines
  * Ensure bars are clearly visible and properly aligned with y-axis scale
- Title placement:
  * If title is specified, place it above the chart using \\node[above] or axis title option
  * Use colored text for title (e.g., blue) to make it stand out
  * Position title centered above the chart area
- Axis formatting:
  * Y-axis: Label clearly (e.g., "Number of books"), set appropriate range (0 to max value + padding)
  * Y-axis tick marks: Use regular intervals (e.g., every 5, every 10) and label ALL tick marks
  * X-axis: Label clearly (e.g., "Grade"), place category labels at bar positions
  * Ensure all axis labels are clearly visible and readable
- Scale and intervals:
  * Set y-axis range to include all data values with appropriate padding (e.g., if max is 35, range 0-40)
  * Use regular tick mark intervals (every 5, every 10, etc.) - avoid irregular intervals
  * Label ALL major tick marks on y-axis
  * Ensure bars align correctly with y-axis scale values
- Bar appearance:
  * Use consistent bar width and spacing
  * Bars should be clearly visible and distinct
  * Bars should align precisely with their corresponding y-axis values
  * Use appropriate fill color (light blue, light gray, etc.) unless specified
- Labels: x-axis at category positions, y-axis matches scale, legend matches description
- Legends: Use \\legend or manual placement with exact label text (only if multiple series)
- Verify: All categories have required bars, labels match, scale matches range, tick marks are regular and labeled

VENN DIAGRAM SPECIFIC RULES (CRITICAL):
- ALWAYS use circles (\\draw circle), NOT ellipses/ovals, even if description says "ovals"
- Nested/concentric: Use concentric circles with same center, varying radius only
- Label placement: \\node[above] or \\node[anchor=south] at top center of each circle (90° from center)
- Number/element placement in EXACT regions:
  * Inside innermost only → center or slightly offset within innermost region
  * Inside middle but outside inner → annular region between inner circles
  * Inside outer but outside middle → annular region between outer and middle
  * Outside all → outside outermost circle
- Coordinate calculations: Use polar coordinates or distance calculations from center (0,0)
- Verify: ALL labels and numbers/elements included
- Label text: EXACT text from description at top center of circle
- Concentric circles: Draw innermost to outermost, all centered: \\draw (0,0) circle (1); \\draw (0,0) circle (2); etc.
- Circle sizing: Make size differences clear (innermost < middle < outer)

3D FIGURE SPECIFIC RULES (CRITICAL):
- For 3D figures (rectangular prisms, cubes, composite 3D shapes): Include ALL dimensions mentioned in description
- Dimension completeness: When description mentions dimensions (length, width, height), you MUST include ALL of them:
  * Count every dimension mentioned (e.g., "length 8 cm, width 4 cm, height 3 cm" = 3 dimensions)
  * Include dimensions for EACH component in composite 3D figures
  * Verify: Every dimension mentioned in description must appear in the diagram
- 3D perspective: Use isometric or perspective projection to show 3D structure:
  * Use coordinate transformations or 3D TikZ libraries
  * Show visible faces, edges, and vertices
  * Use dashed lines for hidden edges if needed
- Shading/coloring: If description mentions shading or coloring (e.g., "front face is shaded gray"):
  * Apply shading/color to the EXACT face mentioned
  * Use \\fill or \\shade commands with appropriate colors
  * Match the description exactly
- Composite 3D figures: For multiple 3D shapes combined (e.g., L-shape, T-shape):
  * Draw EACH component shape with its specified dimensions
  * Include ALL dimensions for EACH component
  * Maintain proper spatial relationships (e.g., "sits on top of", "attached to")
  * Show how components connect (shared faces, edges)
- Dimension labels for 3D figures:
  * Place labels on visible edges in the perspective view
  * Use dimension lines with ARROWS at endpoints (not just tick marks) - arrows clearly indicate measurement span
  * Extend dimension lines beyond the edges being measured - lines should extend past the edge endpoints
  * Place dimension text centered along the dimension line, between the arrows
  * For clarity, you may use multiple arrows/indicators for the same dimension (e.g., two arrows on opposite sides)
  * Dimension lines should be clearly visible and distinct from the figure edges (use different line style if needed)
  * DISTRIBUTE dimension labels around the diagram - do NOT place all dimensions on one side (e.g., all on right side or all on front)
  * Spread dimensions across different edges/faces to avoid crowding and improve readability
  * Use different sides/edges for different dimensions (e.g., height on right, width on front, length on top)
  * Ensure adequate spacing between dimension lines - they should not overlap or crowd together
  * Label each dimension exactly as specified (e.g., "8 cm" not "8cm" or "8")
  * For composite shapes: Label dimensions of each component separately
  * Place labels on the edges specified in the description (e.g., "bottom front edge" → place on that edge)
  * Ensure dimension lines don't overlap with figure edges - use offset positioning if needed
- Verification checklist for 3D figures:
  * Count all dimensions mentioned in description
  * Verify each dimension appears in the diagram
  * Check that all components are drawn
  * Verify shading/coloring matches description
  * Ensure spatial relationships are correct""" + get_styling_instructions()


def get_user_prompt(description: str) -> str:
    """Generate user prompt from description."""
    return f"""Generate TikZ code for the following image description:

{description}

FOR BAR CHARTS (if applicable):
- Include EVERY bar mentioned in the description - do not skip any categories or bars
- Place ALL labels exactly as specified (x-axis labels, y-axis labels, legend labels, title)
- Ensure the scale matches the description (y-axis range, increments)
- For double/grouped bars: Each category must have the exact number of bars specified (e.g., 2 bars per category for double bar charts)
- Verify completeness: Count all categories and bars to ensure nothing is missing

Return only the TikZ code (the content that goes inside \\begin{{tikzpicture}}...\\end{{tikzpicture}}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile."""


class OpenAIProvider:
    """OpenAI GPT provider for TikZ code generation."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-5.2", temperature: float = 0.3):
        """
        Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: Model name (default: gpt-5.2)
            temperature: Sampling temperature (default: 0.3)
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
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-3-flash-preview", temperature: float = 0.3):
        """
        Initialize Gemini provider.
        
        Args:
            api_key: Google API key (defaults to GOOGLE_API_KEY env var)
            model: Model name (default: gemini-3-flash-preview)
            temperature: Sampling temperature (default: 0.3)
        """
        try:
            import google.generativeai as genai
        except ImportError:
            raise ConfigurationError(
                "google-generativeai package not installed. Install with: pip install google-generativeai"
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
