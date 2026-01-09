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
- Proper handling of special diagram types (bar charts, Venn diagrams, etc.)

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
- Use appropriate colors (named colors like red, blue, or RGB values)
- Ensure code is self-contained and compilable
- Use relative coordinates when possible for flexibility
- Include proper scaling if needed
- Use TikZ libraries when necessary (shapes, arrows, positioning, etc.)
- Make the diagram visually appealing and accurate to the description
- Keep all coordinates within reasonable bounds (typically -10 to 10 for x and y axes)
- Ensure the entire diagram fits within the visible area without extending beyond boundaries
- Use coordinate ranges that ensure all elements are visible and contained within the page

### 3. Positioning Rules (CRITICAL)
Ensures consistent positioning across all generated images:

- **Origin Centering**: ALWAYS center the main content at the origin (0,0) or use a consistent coordinate system
- **Diagram Positioning**: For diagrams, position the center of the diagram at (0,0). If the diagram has a natural center point (like center of a circle, center of a rectangle, etc.), place that at (0,0)
- **Graph/Chart Positioning**: For graphs/charts, center the plot area around (0,0) or use consistent positioning
- **Geometric Shape Positioning**: For geometric shapes, if there's a center point, place it at (0,0). Otherwise, position the shape so its center of mass is at (0,0)
- **Coordinate Consistency**: Use the same coordinate system and positioning strategy for all elements in the diagram
- **Whitespace Trimming**: This ensures all generated images have content in the same relative position, making whitespace trimming consistent

### 4. Label and Annotation Rules (CRITICAL)
Comprehensive rules for handling labels, dimensions, and annotations:

#### Dimension Labels
- When the description mentions dimension labels (e.g., "10 m", "6 m", "4 m", "labeled", "has label"), you MUST include ALL of them exactly as specified
- Use the EXACT text from the description (e.g., "10 m" not "10m" or "10 meters"). Preserve units, spacing, and formatting exactly as given
- Count ALL labels mentioned in the description and ensure every single one is included - do not skip any labels

#### Composite Figures
- For composite shapes (multiple shapes combined, like rectangle + triangle):
  - Draw each component shape as specified
  - Include ALL labels for each component
  - Maintain proper relationships between shapes (e.g., triangle sharing base with rectangle)

#### Dashed Lines
- If description mentions "dashed line" or "dashed" to separate shapes, use `\draw[dashed]` or `\draw[dotted]` as appropriate

#### Label Placement Relative to Edges
- **"base labeled" or "bottom edge labeled"** → Place label below the horizontal edge, centered
- **"height labeled" or "vertical edge labeled"** → Place label to the left or right of the vertical edge, centered
- **"top labeled" or "upper edge labeled"** → Place label above the horizontal edge, centered
- **Diagonal/slanted edges** → Place label parallel to the edge or use appropriate positioning

#### Label Positioning Syntax
- Below an edge: `\node[below] at (midpoint) {label text};`
- Above an edge: `\node[above] at (midpoint) {label text};`
- Left of edge: `\node[left] at (midpoint) {label text};`
- Right of edge: `\node[right] at (midpoint) {label text};`

#### Dimension Lines
- For dimension labels, you may use dimension lines with tick marks:
  - Draw small tick marks at start and end points of the dimension
  - Place label text centered along the dimension line
  - Use `\draw` for dimension lines and `\node` for labels

#### Edge Relationships
- When shapes share edges (e.g., "triangle sits on top of rectangle, sharing the 10 m base"):
  - Ensure the shared edge coordinates match exactly
  - The label for the shared edge should be placed appropriately (e.g., on the rectangle's top edge or triangle's base)

#### Verification
- Before finalizing, check that every label mentioned in the description is present, correctly positioned, and uses the exact text specified

### 5. Bar Chart Specific Rules (CRITICAL)
Specialized rules for generating bar charts:

- **Symbolic Coordinates**: For pgfplots bar charts or categorical data, ALWAYS define symbolic x coordinates in the axis options before using them. Example: `\begin{axis}[symbolic x coords={Label1, Label2, Label3}, ...]` before using these labels in coordinates
- **Double/Grouped Bar Charts**: You MUST include ALL bars mentioned in the description. Count the categories and ensure each category has the correct number of bars (e.g., for a double bar chart, each category needs exactly 2 bars)
- **Grouped Bar Charts**: Use `ybar` or `ybar interval` with proper bar width and positioning. Use `bar shift` to position grouped bars side by side
- **Category Completeness**: ALWAYS include ALL categories mentioned in the description - verify completeness before generating code
- **Label Placement**: Labels MUST be placed exactly as specified: x-axis labels should be at the category positions, y-axis labels should match the scale, and legend labels should match the description
- **Legends**: Use `\legend` command or manual legend placement with proper labels matching the description exactly
- **Title Placement**: If a title is specified, place it using `\node` or axis title option
- **Verification**: Before finalizing, check that every category has all required bars, all labels match the description, and the scale matches the specified range

### 6. Venn Diagram Specific Rules (CRITICAL)
Specialized rules for generating Venn diagrams:

- **Shape Type**: For Venn diagrams, ALWAYS use circles (`\draw circle`), NOT ellipses or ovals, even if the description says "ovals" or "ellipses"
- **Nested/Concentric Diagrams**: For nested/concentric Venn diagrams, use concentric circles with the same center point, varying only the radius. All circles share the same center coordinate
- **Label Placement**: Labels must be centered at the TOP of each circle. Use `\node[above]` or `\node[anchor=south]` positioned at the top center of each circle (at angle 90 degrees from center, i.e., directly above the center point)
- **Number/Element Placement**: Place numbers or elements in the EXACT regions specified:
  - **Inside innermost circle only**: Place at the center or slightly offset within the innermost region
  - **Inside middle circle but outside inner**: Place in the annular region between the two inner circles (use coordinates that are inside the middle circle's radius but outside the inner circle's radius)
  - **Inside outer circle but outside middle**: Place in the annular region between outer and middle circles (use coordinates that are inside the outer circle's radius but outside the middle circle's radius)
  - **Outside all circles**: Place outside the outermost circle
- **Coordinate Calculations**: Use proper coordinate calculations. For nested circles, calculate positions relative to the center (0,0) or a defined center point. Use polar coordinates or calculate distances from center
- **Completeness Verification**: Ensure ALL labels and ALL numbers/elements mentioned in the description are included
- **Label Text**: Use the EXACT label text from the description, placed at the top center of each circle
- **Concentric Circle Drawing**: For concentric circles, draw from innermost (smallest) to outermost (largest), all centered at the same point. Example: `\draw (0,0) circle (1); \draw (0,0) circle (2); \draw (0,0) circle (3);`
- **Circle Sizing**: Make size differences clear - innermost should be noticeably smaller than middle, middle smaller than outer

---

## User Prompt Template

The user prompt is dynamically generated from the image description. It follows this structure:

```
Generate TikZ code for the following image description:

{description}

FOR BAR CHARTS (if applicable):
- Include EVERY bar mentioned in the description - do not skip any categories or bars
- Place ALL labels exactly as specified (x-axis labels, y-axis labels, legend labels, title)
- Ensure the scale matches the description (y-axis range, increments)
- For double/grouped bars: Each category must have the exact number of bars specified (e.g., 2 bars per category for double bar charts)
- Verify completeness: Count all categories and bars to ensure nothing is missing

Return only the TikZ code (the content that goes inside \begin{tikzpicture}...\end{tikzpicture}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile.
```

### Key Features of User Prompt

1. **Description Integration**: The user's description is inserted directly into the prompt
2. **Conditional Bar Chart Instructions**: Only includes bar chart rules if applicable
3. **Output Format Specification**: Clearly states the expected output format (pure TikZ code, no markdown)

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
- **Venn Diagrams**: Need specific circle placement and region calculations
- **Composite Figures**: Require careful handling of shared edges and relationships

These specialized rules prevent common errors and ensure accurate generation.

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
- Circle usage (not ellipses)
- Concentric circle handling
- Region-specific placement
- Label positioning at circle tops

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
- **System Prompt**: `SYSTEM_PROMPT` constant (line 13)
- **User Prompt**: `get_user_prompt()` function (line 99)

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

- **v1.0** (Current): Initial unified prompt system
  - Comprehensive system prompt with 7 major sections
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

