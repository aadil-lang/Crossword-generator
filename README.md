# TikZ Image Generator

Generate PNG images from text descriptions using Large Language Models (LLMs) and TikZ (LaTeX).

## Overview

This tool converts natural language descriptions into high-quality PNG images by:
1. Using an LLM to generate TikZ code from your description
2. Compiling the TikZ code to PDF using LaTeX
3. Converting the PDF to PNG format

## Features

- **Multiple LLM Providers**: Support for OpenAI, Anthropic Claude, and local LLMs (Ollama)
- **Automatic Conversion**: Seamless pipeline from description to PNG
- **High Quality Output**: Configurable DPI and quality settings
- **CLI and Python API**: Use from command line or import as a library
- **Error Handling**: Comprehensive error messages and retry logic
- **Flexible Configuration**: Environment variables and command-line options

## System Requirements

### Required

- **Python 3.8+**
- **LaTeX Distribution** (for compiling TikZ code)
  - macOS: `brew install --cask mactex` or `brew install --cask basictex`
  - Linux: `sudo apt-get install texlive-full` or `sudo apt-get install texlive-latex-base`
  - Windows: Install [MiKTeX](https://miktex.org/) or [TeX Live](https://www.tug.org/texlive/windows.html)

- **PDF to PNG Converter** (one of the following):
  - ImageMagick: `brew install imagemagick` (macOS) or `sudo apt-get install imagemagick` (Linux)
  - poppler-utils: `brew install poppler` (macOS) or `sudo apt-get install poppler-utils` (Linux)

### Optional

- **LLM API Key** (for cloud providers):
  - OpenAI: Get from [OpenAI Platform](https://platform.openai.com/api-keys)
  - Anthropic: Get from [Anthropic Console](https://console.anthropic.com/)

## Installation

### 1. Install System Dependencies

**macOS:**
```bash
# Install LaTeX
brew install --cask mactex
# OR for smaller installation:
brew install --cask basictex
sudo tlmgr update --self
sudo tlmgr install standalone tikz pgfplots

# Install ImageMagick
brew install imagemagick
```

**Linux (Ubuntu/Debian):**
```bash
# Install LaTeX
sudo apt-get update
sudo apt-get install texlive-full

# Install ImageMagick
sudo apt-get install imagemagick
```

**Linux (Fedora/RHEL):**
```bash
sudo dnf install texlive-scheme-full ImageMagick
```

### 2. Install Python Package

```bash
# Clone or download the repository
cd tikz-image-generator

# Install the package
pip install -e .

# Install LLM provider dependencies (choose based on your provider)
pip install openai          # For OpenAI
# OR
pip install anthropic       # For Anthropic
# OR
pip install requests        # For local Ollama
# OR install all
pip install -e ".[all]"
```

### 3. Set Up API Keys (for cloud providers)

```bash
# For OpenAI
export OPENAI_API_KEY="your-api-key-here"

# For Anthropic
export ANTHROPIC_API_KEY="your-api-key-here"
```

Or create a `.env` file:
```
OPENAI_API_KEY=your-api-key-here
ANTHROPIC_API_KEY=your-api-key-here
```

## Usage

### Command Line Interface

Basic usage:
```bash
python -m cli "A red circle with a blue square inside" output.png
```

With OpenAI provider:
```bash
python -m cli "A flowchart showing user authentication" diagram.png --provider openai
```

With Anthropic provider:
```bash
python -m cli "A network diagram" network.png --provider anthropic --model claude-3-opus-20240229
```

With local Ollama:
```bash
python -m cli "A graph" graph.png --provider local --model llama2
```

High resolution output:
```bash
python -m cli "A diagram" output.png --dpi 600
```

Verbose mode:
```bash
python -m cli "A diagram" output.png --verbose
```

All options:
```bash
python -m cli --help
```

### Python API

```python
from tikz_generator import TikZImageGenerator

# Initialize generator
generator = TikZImageGenerator(provider_name="openai")

# Generate image
png_path, tikz_code = generator.generate_image(
    description="A red circle with a blue square inside it",
    output_path="output.png",
    dpi=300,
    verbose=True
)

print(f"Image saved to: {png_path}")
print(f"Generated TikZ code:\n{tikz_code}")

# Cleanup
generator.cleanup()
```

Using context manager:
```python
from tikz_generator import TikZImageGenerator

with TikZImageGenerator(provider_name="openai") as generator:
    png_path, tikz_code = generator.generate_image(
        description="A flowchart showing the process",
        output_path="flowchart.png"
    )
    # Cleanup happens automatically
```

Using different providers:
```python
# OpenAI
generator = TikZImageGenerator(
    provider_name="openai",
    model="gpt-4",
    temperature=0.3
)

# Anthropic
generator = TikZImageGenerator(
    provider_name="anthropic",
    model="claude-3-opus-20240229",
    temperature=0.3
)

# Local Ollama
generator = TikZImageGenerator(
    provider_name="local",
    base_url="http://localhost:11434",
    model="llama2",
    temperature=0.3
)
```

## Examples

### Example 1: Simple Geometric Shapes

```python
from tikz_generator import TikZImageGenerator

generator = TikZImageGenerator(provider_name="openai")
png_path, _ = generator.generate_image(
    description="A red circle with radius 2cm, and inside it a blue square with side length 1.5cm, centered",
    output_path="geometric_shapes.png",
    dpi=300
)
generator.cleanup()
```

### Example 2: Flowchart

```python
from tikz_generator import TikZImageGenerator

generator = TikZImageGenerator(provider_name="openai")
png_path, _ = generator.generate_image(
    description="A flowchart with three boxes: Start, Process, End. Arrows connecting them in sequence",
    output_path="flowchart.png"
)
generator.cleanup()
```

### Example 3: Graph

```python
from tikz_generator import TikZImageGenerator

generator = TikZImageGenerator(provider_name="openai")
png_path, _ = generator.generate_image(
    description="A line graph showing sales over 12 months, with x-axis labeled 'Month' and y-axis labeled 'Sales'",
    output_path="sales_graph.png",
    dpi=600
)
generator.cleanup()
```

## Architecture

The system follows this pipeline:

```
User Description → LLM (TikZ Generation) → LaTeX Compilation → PDF to PNG Conversion
```

1. **LLM Layer**: Converts natural language description to TikZ code
2. **LaTeX Compiler**: Compiles TikZ code to PDF using `pdflatex`
3. **Image Converter**: Converts PDF to PNG using ImageMagick or pdftoppm

## Configuration

### Environment Variables

- `OPENAI_API_KEY`: OpenAI API key
- `ANTHROPIC_API_KEY`: Anthropic API key

### CLI Options

- `--provider`: LLM provider (`openai`, `anthropic`, `local`)
- `--model`: Model name (provider-specific)
- `--dpi`: PNG resolution (default: 300)
- `--quality`: Image quality 1-100 (default: 100)
- `--temperature`: LLM temperature (default: 0.3)
- `--verbose`: Enable verbose output
- `--retries`: Maximum retries on failure (default: 1)

## Troubleshooting

### LaTeX Compilation Errors

If you get LaTeX compilation errors:
1. Ensure LaTeX is properly installed: `pdflatex --version`
2. Check that required packages are installed: `tlmgr list --only-installed | grep tikz`
3. Try with verbose mode to see detailed error messages

### Missing Dependencies

If you get dependency errors:
1. Check that `pdflatex` is in your PATH
2. Check that ImageMagick or pdftoppm is installed
3. Verify installation: `convert --version` or `pdftoppm -h`

### API Key Issues

If you get API key errors:
1. Verify your API key is set: `echo $OPENAI_API_KEY`
2. Check that the key is valid and has credits
3. For local providers, ensure Ollama is running: `curl http://localhost:11434/api/tags`

### Poor Quality TikZ Code

If the generated TikZ code is incorrect:
1. Try a more detailed description
2. Adjust temperature (lower = more consistent, higher = more creative)
3. Try a different model
4. Use verbose mode to see generated code and refine description

## Project Structure

```
tikz-image-generator/
├── tikz_generator/
│   ├── __init__.py
│   ├── core.py              # Main TikZImageGenerator class
│   ├── llm_providers.py     # LLM provider implementations
│   ├── latex_compiler.py    # LaTeX compilation utilities
│   ├── image_converter.py   # PDF to PNG conversion
│   └── exceptions.py        # Custom exceptions
├── cli/
│   └── __main__.py          # CLI entry point
├── examples/
│   └── example_usage.py     # Usage examples
├── docs/
│   └── PROMPT_DOCUMENTATION.md  # Comprehensive prompt system documentation
├── requirements.txt
├── setup.py
└── README.md
```

## Documentation

### Prompt System Documentation

For detailed information about the LLM prompt system, including:
- System prompt structure and rules
- User prompt template
- Diagram-specific rules (bar charts, Venn diagrams, etc.)
- Label and annotation handling
- Best practices for prompt maintenance

See: **[docs/PROMPT_DOCUMENTATION.md](docs/PROMPT_DOCUMENTATION.md)**

This documentation is essential for:
- Understanding how the system generates TikZ code
- Troubleshooting generation issues
- Modifying or extending the prompt system
- Contributing improvements to the prompt rules

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License

## Acknowledgments

- Built with [TikZ](https://github.com/pgf-tikz/pgf) for diagram generation
- Supports multiple LLM providers for flexibility
- Inspired by the need for programmatic diagram generation



