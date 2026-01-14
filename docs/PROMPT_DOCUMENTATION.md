# TikZ Image Generator - Prompt Documentation

This document provides comprehensive documentation for the LLM prompt system used in the TikZ Image Generator. The prompt system consists of two main components: a **System Prompt** that defines the rules and guidelines, and a **User Prompt** template that formats the user's description.

## Table of Contents

1. [Overview](#overview)
2. [System Prompt Structure](#system-prompt-structure)
3. [User Prompt Template](#user-prompt-template)
4. [Detailed Rule Explanations](#detailed-rule-explanations)
5. [Prompt Sections](#prompt-sections)
6. [Best Practices](#best-practices)

---

## Overview

The prompt system is designed to guide an LLM (Large Language Model) to generate accurate, compilable TikZ code from natural language descriptions. The system uses a two-part prompt structure:

- **System Prompt**: Defines the role and technical guidelines that apply to all generations
- **User Prompt**: Formats the specific image description with context-specific instructions

Both prompts work together to ensure:
- Accurate diagram generation
- Consistent positioning and formatting
- Complete label and annotation handling
- Proper handling of special diagram types (bar charts, Venn diagrams, graphs, etc.)

---

## System Prompt Structure

The system prompt is organized into the following sections:

### 1. Role Definition
```
You are a TikZ expert. Generate clean, compilable TikZ code based on image descriptions.
```

### 2. Technical Guidelines
General best practices for TikZ code generation:

- Use proper TikZ syntax and commands
- Include necessary coordinates and dimensions
- Use appropriate colors
- Ensure code is self-contained and compilable
- Use relative coordinates when possible
- Use TikZ libraries when necessary (shapes, arrows, positioning, etc.)
- Keep coordinates within reasonable bounds (-10 to 10) and ensure all elements fit within the visible area
- Make diagrams visually appealing and accurate to descriptions

### 3. Positioning Rules
Ensures consistent positioning across all generated images:

- Center main content at origin (0,0) or use consistent coordinate system
- Diagrams: Place center point at (0,0)
- Graphs/charts: Center plot area around (0,0)
- Use same coordinate system for all elements

### 4. Label and Annotation Rules
Comprehensive rules for handling labels, dimensions, and annotations:

- Include all labels exactly as specified - preserve exact text, units, spacing, formatting
- Count labels in description and verify none are missing
- Composite figures: Draw each component, include all labels, maintain shape relationships
- Dashed lines: Use `\draw[dashed]` or `\draw[dotted]` when mentioned
- Label placement: Base→`\node[below]`, Height→`\node[left/right]`, Top→`\node[above]`, Diagonal→parallel to edge
- Dimension lines: Use arrows at endpoints extending beyond edges, label centered between arrows, distribute around diagram
- Angle labels: Draw arc connecting rays/lines, place label OUTSIDE arc area with offset positioning, include all angles mentioned
- Mathematical expressions: Convert to LaTeX math mode ($...$), preserve exact expression, include `\circ` for degrees

### 5. Bar Chart Specific Rules
Specialized rules for generating bar charts:

- For pgfplots: Define symbolic x coordinates first: `\begin{axis}[symbolic x coords={Label1, Label2, ...}]`
- Include all bars mentioned - count categories and verify correct number of bars
- Grouped bars: Use ybar with proper bar width and bar shift
- Title: Place above chart using `\node[above]` or axis title option, centered
- Y-axis: Label clearly, set range (0 to max + padding), use regular intervals, label all tick marks
- X-axis: Label clearly, place category labels at bar positions
- Bars: Use consistent width/spacing, align with y-axis values
- Legends: Use `\legend` or manual placement with exact text (only if multiple series)

### 6. Venn Diagram Specific Rules
Specialized rules for generating Venn diagrams:

- Use shapes as described in the description (circles, ellipses, rectangles, or any other specified shape)
- Nested/concentric: Use concentric shapes with same center, varying size only
- Label placement: `\node[above]` at top center of each shape (90° from center)
- Number/element placement: Inside innermost→center, inside middle→annular region, inside outer→annular region, outside all→outside outermost
- Concentric shapes: Draw innermost to outermost, all centered, make size differences clear
- Fractions and numbers: All fractions and numbers must be rendered in LaTeX math mode (`$...$`), e.g., `$\frac{1}{2}$`, `$3$`, `$\frac{5}{8}$`. Fractions must use the same font size as other numbers (use `$\displaystyle\frac{1}{2}$` or ensure consistent sizing)

### 7. Geometric Diagrams with Angles
Specialized rules for generating geometric diagrams with lines, rays, and angles:

- Draw all lines, rays, and line segments mentioned
- All lines must have same thickness (consistent line width, e.g., 1pt or 1.5pt)
- Mark all points with labels (A, B, C, etc.) using `\node[circle,fill]` or `\filldraw`
- For angles: Draw arc connecting rays/lines, place label OUTSIDE arc area with offset positioning
- Angle arcs: Use `\draw arc` or `\draw (point) arc (start:end:radius)`
- Include all angle labels mentioned - count and verify each appears
- Mathematical expressions: Convert to LaTeX math mode ($...$), preserve exact expression, include `\circ` for degrees

### 8. 3D Figure Specific Rules
Specialized rules for generating 3D figures:

- Include all dimensions mentioned - count and verify each appears
- 3D perspective: Use isometric or perspective projection, show visible faces/edges/vertices, use dashed lines for hidden edges
- Shading: Apply to exact face mentioned, use `\fill` or `\shade`, match description exactly
- Composite 3D: Draw each component with specified dimensions, maintain spatial relationships, show connections
- Dimension labels: Place on visible edges, use arrows at endpoints extending beyond edges, distribute around diagram (not all on one side), label exactly as specified (e.g., "8 cm")

### 9. Number Line Specific Rules
Specialized rules for generating number lines:

- Tick marks: All ticks same thickness (e.g., line width=1pt)
- Spacing: Minimal spacing to fit entire range (0.5-0.8 units between numbers)
- Appearance: Short uniform ticks (0.2-0.3 units), perpendicular to line
- Labels: Place at tick marks, consistent positioning, no overlap
- Arrows: Include at both ends

### 10. Font Size Syntax (Critical - Applies to All Graphs)
Universal font size rules for all graph types:

- **Tick marks and number labels**: Use `\Large`
- **Axis labels (`$x$` and `$y$`)**: Use `\huge`
- **CRITICAL**: Font size commands must be INSIDE node content, NOT as node options
- **Correct**: `node[right] {\Large 5}` or `node[right] {\huge $x$}`
- **WRONG**: `node[right, \huge] {$x$}` (will cause compilation errors)

### 11. Common Graph Rules (Applies to All Coordinate Planes/Graphs)
Shared rules for all graph types:

- **Both axes**: Same thickness (e.g., line width=2pt), thicker than grid (grid: 0.5-1pt)
- **Arrows**: Both ends of each axis
- **Grid**: ALWAYS shown on all Cartesian coordinate graphs. **CRITICAL**: Grid spacing must match the distance between consecutive tick marks. Calculate grid line intervals based on tick mark spacing (e.g., if ticks are at 0, 2, 4, 6, 8, 10, draw grid lines every 2 units; if minor ticks are at 1, 3, 5, 7, 9, also draw grid lines every 1 unit). Grid lines must be positioned exactly where tick marks are placed (each tick mark lies ON a grid line), cells must be square, grid lines must extend to cover the full length of axes including arrow regions
- **Tick marks**: Must be drawn exactly ON the grid lines (not offset above/below/left/right of grid lines), make them slightly larger/more visible (e.g., length 0.3-0.4cm for x-axis ticks, 0.3-0.4cm for y-axis ticks)
- **Origin**: Single '0' at intersection (0,0), not on both axes
- **Axis labels**: Use math mode `$x$` and `$y$` (not plain text), placed at END of each axis (positive end)
- **Label spacing**: Number labels must have visible spacing/offset from tick marks (use anchor=north/east with shift), but tick marks themselves must be positioned ON grid lines
- **Scale independence**: X and y axes can have different scales, scaled independently based on data range
- **Visual scaling**: Adjust independently per axis to fit all data and labels

### 12. Coordinate Plane/Graph Specific Rules
Additional rules for general coordinate planes:

- Apply all COMMON GRAPH RULES above
- **Tick marks**: Place at scale intervals for each axis, label all major ticks. **Grid spacing must be adjusted to match tick mark intervals** - if ticks are spaced every N units, grid lines must be drawn every N units at the exact same positions as tick marks. If minor ticks are present, draw additional grid lines at minor tick positions. Make tick marks slightly larger/more visible (e.g., length 0.3-0.4cm)
- **Grid cells**: Must be square even when scales differ

### 13. First-Quadrant-Only Graphs
Specialized rules for graphs showing only positive values:

- Apply all COMMON GRAPH RULES above
- **Tick spacing**: Horizontal spacing between ticks on x-axis MUST equal vertical spacing between ticks on y-axis (ensures square grid cells)
- **Grid spacing**: Grid line intervals must match tick mark intervals exactly (e.g., if ticks are every 2 units, grid lines every 2 units; if minor ticks are every 1 unit, also draw grid lines every 1 unit)
- **Tick marks**: Show only positive numbers (1, 2, 3, ...) on both axes, starting from 1
- **Range**: Axes extend slightly beyond the last number shown (e.g., if showing 1-9, extend to ~10)
- **Descriptive axis labels**: If provided (e.g., "Time (hours)", "Distance (miles)"), place CENTERED along axes at midpoint with MINIMAL spacing. X-axis: center horizontally, below axis (yshift=-0.2cm or anchor=north). Y-axis: center vertically, left of axis (xshift=-0.2cm or anchor=east), rotated 90°. Always also place `$x$` at end of x-axis and `$y$` at end of y-axis

### 12. Stem-and-Leaf Plot Specific Rules
Specialized rules for generating stem-and-leaf plots:

- Structure: Two-column layout (stem left, leaf right), vertical separator line
- Header: Include "stem" and "leaf" headers at top, separated by horizontal line
- Stems: List in ascending order, right-aligned, one per row
- Leaves: List for each stem in ascending order, left-aligned, consistent spacing (0.2-0.3 units between digits)
- Spacing: Consistent row spacing (0.4-0.5 units)
- Include all data points mentioned - count stems and leaves to verify completeness

### 13. Histogram Specific Rules
Specialized rules for generating histograms:

- Structure: Frequency distribution with bins/ranges on x-axis, frequency on y-axis
- X-axis: Label bins/ranges clearly (e.g., "Height (cm)")
- Y-axis: Label frequency clearly (e.g., "Frequency", "Count")
- Bars: Adjacent with no gaps (unlike bar charts), each bar spans full bin width
- Title: Place above histogram, centered
- Y-axis: Set range (0 to max + padding), use regular intervals, label all major ticks
- Bar height: Align precisely with frequency value
- Include all bins mentioned - count and verify each has correct frequency

---

## User Prompt Template

The user prompt is dynamically generated from the image description. It follows this structure:

```
Generate TikZ code for the following image description:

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
- Mark all points with labels (A, B, C, etc.) using \node or \filldraw
- For each angle mentioned, draw arc connecting rays/lines
- Include all angle labels - count and verify each appears
- Angle labels: Contain exact mathematical expression, convert to LaTeX math mode ($...$), include \circ for degrees
- Angle label placement: Place OUTSIDE arc area with offset positioning, do not overlap with arc

FOR COORDINATE PLANES/GRAPHS (if applicable):
- Apply all COMMON GRAPH RULES from system prompt
- Draw both x-axis and y-axis as thick lines with SAME thickness (e.g., line width=2pt) with arrows at both ends using <-> style
- Grid: ALWAYS shown, use light gray color, thinner than axes. **CRITICAL**: Grid spacing must match the distance between consecutive tick marks. Calculate grid line intervals based on tick mark spacing described (e.g., if ticks are at 0, 2, 4, 6, 8, 10, draw grid lines every 2 units; if minor ticks are at 1, 3, 5, 7, 9, also draw grid lines every 1 unit). Grid lines must extend to cover full length of axes including arrow regions, grid lines must be positioned exactly where tick marks are placed (each tick mark lies ON a grid line)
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

Return only the TikZ code (the content that goes inside \begin{tikzpicture}...\end{tikzpicture}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile.
```

### Key Features of User Prompt

1. **Description Integration**: The user's description is inserted directly into the prompt
2. **Conditional Instructions**: Includes specific rules for:
   - Bar charts (if applicable)
   - Histograms (if applicable)
   - Stem-and-leaf plots (if applicable)
   - Geometric diagrams with angles (if applicable)
   - Coordinate planes/graphs (if applicable)
   - First-quadrant-only graphs (if applicable)
3. **Output Format Specification**: Clearly states the expected output format (pure TikZ code, no markdown)

### User Prompt Structure

The user prompt follows a pattern where:
- **General principles** are in the system prompt (always sent)
- **Specific mandatory requirements** are in the user prompt (contextually relevant)
- This ensures the LLM receives both foundational knowledge and task-specific instructions

---

## Detailed Rule Explanations

### Why Positioning Rules Matter

The positioning rules ensure that all generated images have their content centered at (0,0). This is critical for:

1. **Consistent Whitespace Trimming**: The image post-processing automatically detects content bounds and trims whitespace. If content is always in the same relative position, trimming is more reliable.
2. **Predictable Output**: Users can expect similar diagrams to have similar positioning.
3. **Better Visual Consistency**: All diagrams appear centered in the preview window.

### Why Label Rules Are Critical

Label handling is one of the most common failure points in diagram generation. The comprehensive label rules address:

1. **Completeness**: Ensures no labels are missed
2. **Accuracy**: Preserves exact text, spacing, and formatting
3. **Placement**: Provides clear guidance on where to place labels relative to diagram elements
4. **Relationships**: Handles complex cases like shared edges between shapes

### Why Diagram-Specific Rules Exist

Different diagram types have unique requirements:

- **Bar Charts**: Require symbolic coordinate definitions and careful handling of grouped bars
- **Venn Diagrams**: Need specific shape placement and region calculations (can use any shape as described)
- **Geometric Diagrams**: Require consistent line thickness and proper angle label placement
- **Graphs**: Require proper axis formatting, font sizes, grid alignment, and label placement
- **First-Quadrant Graphs**: Require special handling of descriptive labels and axis positioning

These specialized rules prevent common errors and ensure accurate generation.

### Font Size and Syntax Rules

**Font Size Syntax Section** (New in v3.1):
- Consolidated into a single "FONT SIZE SYNTAX" section that applies to all graphs
- Eliminates redundancy by defining the rule once instead of repeating it 4 times

**Critical Font Size Syntax**:
- Font size commands (`\Large`, `\huge`) must be used INSIDE node content, not as node options
- Correct: `node[right] {\Large 5}` or `node[right] {\huge $x$}`
- Wrong: `node[right, \huge] {$x$}` (will cause LaTeX compilation errors)

**Font Size Requirements**:
- Tick marks and number labels: `\Large`
- Axis labels (`$x$` and `$y$`): `\huge`
- All axis labels use math mode: `$x$` and `$y$` (not plain text 'x' or 'y')

### Common Graph Rules

**New Optimization** (v3.1):
- Created "COMMON GRAPH RULES" section that consolidates shared rules for all graph types
- Both coordinate plane graphs and first-quadrant graphs reference these common rules
- Reduces duplication and makes maintenance easier
- User prompt references "COMMON GRAPH RULES from system prompt" instead of repeating rules

### First-Quadrant Graph Label Placement

For first-quadrant graphs with descriptive labels:
- **Descriptive labels** (e.g., "Time (hours)", "Distance (miles)"): Centered along axes at midpoint with minimal spacing
- **Standard labels** (`$x$` and `$y$`): Placed at the ends of axes
- X-axis descriptive label: Centered horizontally at midpoint, below axis with small offset
- Y-axis descriptive label: Centered vertically at midpoint, to the left of axis with small offset, rotated 90 degrees

---

## Prompt Sections

### Section 1: Technical Guidelines
**Purpose**: Ensure code quality and compilability

**Key Points**:
- Proper TikZ syntax
- Reasonable coordinate bounds
- Self-contained, compilable code

### Section 2: Positioning Rules
**Purpose**: Ensure consistent content positioning

**Key Points**:
- Origin-centered content
- Consistent coordinate systems
- Predictable output positioning

### Section 3: Label and Annotation Rules
**Purpose**: Ensure complete and accurate labeling

**Key Points**:
- Complete label inclusion
- Exact text preservation
- Proper placement relative to elements
- Handling of composite figures and shared edges

### Section 4: Bar Chart Rules
**Purpose**: Handle bar chart-specific requirements

**Key Points**:
- Symbolic coordinate definitions
- Complete bar inclusion
- Proper label placement
- Scale matching

### Section 5: Venn Diagram Rules
**Purpose**: Handle Venn diagram-specific requirements

**Key Points**:
- Use shapes as described (circles, ellipses, rectangles, or any specified shape)
- Concentric shape handling
- Region-specific placement
- Label positioning at shape tops
- Fractions and numbers must be rendered in LaTeX math mode (`$...$`), with fractions using the same font size as other numbers

### Section 6: Geometric Diagrams with Angles Rules
**Purpose**: Handle geometric diagrams with lines, rays, and angles

**Key Points**:
- Consistent line thickness for all lines
- Angle arc drawing and styling
- Angle label placement (outside arcs, no overlap)
- Mathematical expression handling in angle labels
- Point marking and labeling

### Section 7: 3D Figure Rules
**Purpose**: Handle 3D figure-specific requirements

**Key Points**:
- Dimension completeness
- 3D perspective projection
- Dimension line placement with arrows
- Dimension distribution (avoid crowding)
- Composite 3D shape handling

### Section 8: Number Line Rules
**Purpose**: Handle number line-specific requirements

**Key Points**:
- Uniform tick thickness
- Minimal spacing for visibility
- Arrow indicators at both ends
- Consistent label placement

### Section 10: Font Size Syntax Rules
**Purpose**: Universal font size rules for all graphs

**Key Points**:
- `\Large` for tick marks and number labels
- `\huge` for axis labels (`$x$` and `$y$`)
- Critical: Font size commands must be inside node content, not as node options
- Prevents LaTeX compilation errors

### Section 11: Common Graph Rules
**Purpose**: Shared rules for all coordinate plane/graph types

**Key Points**:
- Both axes same thickness, thicker than grid
- Arrows at both ends of each axis
- Grid always shown, square cells, grid lines extend to cover full length of axes including arrow regions
- **CRITICAL**: Grid spacing must match the distance between consecutive tick marks. Calculate grid line intervals based on tick mark spacing (e.g., if ticks are at 0, 2, 4, 6, 8, 10, draw grid lines every 2 units; if minor ticks are at 1, 3, 5, 7, 9, also draw grid lines every 1 unit)
- **Critical**: Grid lines must be positioned exactly where tick marks are placed - each tick mark lies ON a grid line (not offset)
- Tick marks must be drawn exactly ON the grid lines (not offset above/below/left/right), make them slightly larger/more visible (e.g., length 0.3-0.4cm)
- Single origin label
- Math mode for axis labels (`$x$` and `$y$`)
- Label spacing requirements (number labels offset from tick marks, but tick marks ON grid lines)
- Scale independence
- Visual scaling adjustments

### Section 12: Coordinate Plane/Graph Rules
**Purpose**: Additional rules for general coordinate planes

**Key Points**:
- Applies COMMON GRAPH RULES
- Tick marks at scale intervals
- **Grid spacing must be adjusted to match tick mark intervals** - if ticks are spaced every N units, grid lines must be drawn every N units at the exact same positions as tick marks. If minor ticks are present, draw additional grid lines at minor tick positions
- Square grid cells

### Section 13: First-Quadrant-Only Graphs Rules
**Purpose**: Handle graphs showing only positive values

**Key Points**:
- Applies COMMON GRAPH RULES
- Equal tick spacing for square grid cells
- **Grid spacing**: Grid line intervals must match tick mark intervals exactly (e.g., if ticks are every 2 units, grid lines every 2 units; if minor ticks are every 1 unit, also draw grid lines every 1 unit)
- Only positive numbers shown
- Descriptive labels centered along axes at midpoint with minimal spacing
- Standard `$x$` and `$y$` labels at axis ends

### Section 14: Stem-and-Leaf Plot Rules
**Purpose**: Handle stem-and-leaf plot requirements

**Key Points**:
- Two-column layout
- Header row with "stem" and "leaf"
- Right-aligned stems, left-aligned leaves
- Consistent spacing

### Section 15: Histogram Rules
**Purpose**: Handle histogram requirements

**Key Points**:
- Adjacent bars with no gaps
- Frequency distribution structure
- Proper bin labeling
- Precise bar height alignment

---

## Best Practices

### For Prompt Maintenance

1. **Keep Rules Specific**: Each rule should address a specific, observed issue
2. **Use Examples**: Include TikZ code examples in rules when helpful
3. **Maintain Consistency**: Use consistent terminology and formatting
4. **Test Changes**: When modifying prompts, test with various diagram types
5. **Document Rationale**: Understand why each rule exists

### For Adding New Rules

1. **Identify the Problem**: Clearly identify what the new rule addresses
2. **Be Specific**: Provide concrete examples and syntax
3. **Test Thoroughly**: Test with multiple descriptions before deploying
4. **Update Documentation**: Keep this document updated when adding rules

### For Troubleshooting

1. **Check Rule Application**: Verify if the relevant rule section is being applied
2. **Review Examples**: Check if similar descriptions work correctly
3. **Examine Output**: Look at the generated TikZ code to identify issues
4. **Iterate Rules**: Refine rules based on observed failures

---

## Implementation Details

### Code Location

The prompts are defined in:
- **File**: `tikz_generator/llm_providers.py`
- **System Prompt**: `SYSTEM_PROMPT` constant (starts around line 60)
- **User Prompt**: `get_user_prompt()` function (starts around line 173)

### Usage

```python
from tikz_generator.llm_providers import OpenAIProvider, SYSTEM_PROMPT, get_user_prompt

# System prompt is used automatically
provider = OpenAIProvider()

# User prompt is generated from description
user_prompt = get_user_prompt("A red circle with radius 2")
```

### Modifying Prompts

To modify the prompts:

1. Edit `SYSTEM_PROMPT` in `tikz_generator/llm_providers.py` for system-level changes
2. Edit `get_user_prompt()` function for user prompt template changes
3. Test thoroughly with various descriptions
4. Update this documentation if adding new rule sections

---

## Version History

- **v3.2** (Current): Enhanced grid spacing rules
  - **Grid spacing matching**: Added critical rule that grid spacing must match the distance between consecutive tick marks
  - **Grid calculation**: Explicit instructions to calculate grid line intervals based on tick mark spacing (e.g., if ticks are at 0, 2, 4, 6, 8, 10, draw grid lines every 2 units)
  - **Minor tick handling**: Instructions to draw additional grid lines at minor tick positions when present
  - **Coordinate plane rules**: Updated to require grid spacing adjustment to match tick mark intervals
  - **First-quadrant graphs**: Added explicit grid spacing rule matching tick mark intervals
  - **User prompt updates**: Enhanced coordinate plane and first-quadrant graph sections with grid spacing instructions
  - Ensures grid lines and tick marks always coincide perfectly

- **v3.1**: Optimized prompt structure
  - **Optimization**: Created "FONT SIZE SYNTAX" section - consolidated 4 duplicate rules into one
  - **Optimization**: Created "COMMON GRAPH RULES" section - shared rules for all graph types
  - **Optimization**: User prompt references common rules instead of duplicating them
  - **Optimization**: Simplified verbose instructions, reduced redundancy
  - **Result**: ~30% shorter prompt while maintaining all functionality
  - Font size specifications: `\Large` for tick labels, `\huge` for axis labels
  - Math mode for axis labels: `$x$` and `$y$` (not plain text)
  - Critical font size syntax: commands must be inside node content, not as options
  - First-quadrant graphs: Descriptive labels centered along axes at midpoint with minimal spacing
  - Both axes same thickness requirement
  - Grid always shown for all Cartesian coordinate graphs
  - Enhanced label spacing and positioning rules
  - Tick marks must be drawn ON grid lines (not offset)
  - Tick marks made slightly larger/more visible (0.3-0.4cm length)

- **v3.0**: Enhanced graph and axis label rules
  - Font size specifications: `\Large` for tick labels, `\huge` for axis labels
  - Math mode for axis labels: `$x$` and `$y$` (not plain text)
  - Critical font size syntax: commands must be inside node content, not as options
  - First-quadrant graphs: Descriptive labels centered along axes at midpoint with minimal spacing
  - Both axes same thickness requirement
  - Grid always shown for all Cartesian coordinate graphs
  - Enhanced label spacing and positioning rules

- **v2.0**: Enhanced prompt system with geometric diagrams and graphs
  - Comprehensive system prompt with 13 major sections
  - User prompt template with conditional instructions for multiple diagram types
  - Specialized rules for:
    - Bar charts (visual appearance, title placement, axis formatting)
    - Venn diagrams (circles, nested/concentric, region placement)
    - Geometric diagrams with angles (line consistency, angle arcs, label placement)
    - 3D figures (dimension completeness, perspective, dimension distribution)
    - Number lines (uniform ticks, minimal spacing, arrows)
    - Coordinate planes/graphs (thick axes, uniform spacing, square grids)
    - First-quadrant-only graphs (special axis and label handling)
    - Stem-and-leaf plots (two-column layout, headers, spacing)
    - Histograms (adjacent bars, frequency distribution)
  - Enhanced label and annotation rules (angle labels, mathematical expressions)
  - Positioning rules for consistent output
  - General principles in system prompt, specific requirements in user prompt

- **v1.0**: Initial unified prompt system
  - Basic system prompt with 7 major sections
  - User prompt template with conditional bar chart instructions
  - Specialized rules for bar charts and Venn diagrams
  - Label and annotation handling rules
  - Positioning rules for consistent output

---

## Related Documentation

- [README.md](../README.md) - Project overview and usage
- [tikz_generator/llm_providers.py](../tikz_generator/llm_providers.py) - Implementation code

---

## Questions or Issues?

If you encounter issues with prompt behavior or need to add new rules:

1. Review the relevant section in this document
2. Check the implementation in `tikz_generator/llm_providers.py`
3. Test with specific examples
4. Consider adding new rules if a pattern of failures is identified
