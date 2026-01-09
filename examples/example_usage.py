"""Example usage scripts for TikZ Image Generator."""

import os
from pathlib import Path
from tikz_generator import TikZImageGenerator
from tikz_generator.exceptions import TikZGeneratorError, ConfigurationError, DependencyError

# Set up output directory
output_dir = Path("examples/output")
output_dir.mkdir(parents=True, exist_ok=True)


def example_1_simple_shapes():
    """Example 1: Simple geometric shapes."""
    print("\n" + "="*60)
    print("Example 1: Simple Geometric Shapes")
    print("="*60)
    
    try:
        generator = TikZImageGenerator(provider_name="openai")
        
        description = "A red circle with radius 2cm, and inside it a blue square with side length 1.5cm, centered"
        output_path = output_dir / "example1_geometric_shapes.png"
        
        print(f"Description: {description}")
        print(f"Generating image...")
        
        png_path, tikz_code = generator.generate_image(
            description=description,
            output_path=str(output_path),
            dpi=300,
            verbose=True
        )
        
        print(f"\n✅ Success! Image saved to: {png_path}")
        print(f"\nGenerated TikZ Code:\n{tikz_code}\n")
        
        generator.cleanup()
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
        print("Make sure OPENAI_API_KEY is set in your environment.")
    except DependencyError as e:
        print(f"❌ Dependency error: {e}")
    except TikZGeneratorError as e:
        print(f"❌ Generation error: {e}")


def example_2_flowchart():
    """Example 2: Flowchart."""
    print("\n" + "="*60)
    print("Example 2: Flowchart")
    print("="*60)
    
    try:
        generator = TikZImageGenerator(provider_name="openai")
        
        description = """A flowchart with the following steps:
1. Start (rounded rectangle at top)
2. Input username (rectangle)
3. Validate (diamond shape)
4. If valid: Show success message (rectangle)
5. If invalid: Show error message (rectangle)
6. End (rounded rectangle at bottom)
All connected with arrows"""
        
        output_path = output_dir / "example2_flowchart.png"
        
        print(f"Description: {description[:100]}...")
        print(f"Generating image...")
        
        png_path, tikz_code = generator.generate_image(
            description=description,
            output_path=str(output_path),
            dpi=300
        )
        
        print(f"\n✅ Success! Image saved to: {png_path}")
        
        generator.cleanup()
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
    except DependencyError as e:
        print(f"❌ Dependency error: {e}")
    except TikZGeneratorError as e:
        print(f"❌ Generation error: {e}")


def example_3_graph():
    """Example 3: Line graph."""
    print("\n" + "="*60)
    print("Example 3: Line Graph")
    print("="*60)
    
    try:
        generator = TikZImageGenerator(provider_name="openai")
        
        description = "A line graph showing sales over 12 months, with x-axis labeled 'Month' and y-axis labeled 'Sales', with a smooth increasing trend"
        output_path = output_dir / "example3_sales_graph.png"
        
        print(f"Description: {description}")
        print(f"Generating image...")
        
        png_path, tikz_code = generator.generate_image(
            description=description,
            output_path=str(output_path),
            dpi=600  # Higher resolution for graphs
        )
        
        print(f"\n✅ Success! Image saved to: {png_path}")
        
        generator.cleanup()
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
    except DependencyError as e:
        print(f"❌ Dependency error: {e}")
    except TikZGeneratorError as e:
        print(f"❌ Generation error: {e}")


def example_4_network_diagram():
    """Example 4: Network diagram."""
    print("\n" + "="*60)
    print("Example 4: Network Diagram")
    print("="*60)
    
    try:
        generator = TikZImageGenerator(provider_name="openai")
        
        description = "A network diagram with 5 nodes arranged in a star topology, center node connected to all others with lines, nodes labeled A through E"
        output_path = output_dir / "example4_network.png"
        
        print(f"Description: {description}")
        print(f"Generating image...")
        
        png_path, tikz_code = generator.generate_image(
            description=description,
            output_path=str(output_path),
            dpi=300
        )
        
        print(f"\n✅ Success! Image saved to: {png_path}")
        
        generator.cleanup()
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
    except DependencyError as e:
        print(f"❌ Dependency error: {e}")
    except TikZGeneratorError as e:
        print(f"❌ Generation error: {e}")


def example_5_context_manager():
    """Example 5: Using context manager for automatic cleanup."""
    print("\n" + "="*60)
    print("Example 5: Context Manager Usage")
    print("="*60)
    
    try:
        description = "A simple diagram with a circle and a square side by side"
        output_path = output_dir / "example5_context_manager.png"
        
        print(f"Description: {description}")
        print(f"Generating image with context manager...")
        
        # Using context manager ensures cleanup happens automatically
        with TikZImageGenerator(provider_name="openai") as generator:
            png_path, tikz_code = generator.generate_image(
                description=description,
                output_path=str(output_path),
                dpi=300
            )
        
        print(f"\n✅ Success! Image saved to: {png_path}")
        print("(Cleanup happened automatically)")
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
    except DependencyError as e:
        print(f"❌ Dependency error: {e}")
    except TikZGeneratorError as e:
        print(f"❌ Generation error: {e}")


def example_6_custom_provider():
    """Example 6: Using custom provider settings."""
    print("\n" + "="*60)
    print("Example 6: Custom Provider Settings")
    print("="*60)
    
    try:
        # Custom provider with specific model and temperature
        generator = TikZImageGenerator(
            provider_name="openai",
            model="gpt-5.2",  # Use latest model
            temperature=0.2  # Lower temperature for more consistent output
        )
        
        description = "A blue triangle pointing upward"
        output_path = output_dir / "example6_custom_provider.png"
        
        print(f"Description: {description}")
        print(f"Using model: gpt-5.2, temperature: 0.2")
        print(f"Generating image...")
        
        png_path, tikz_code = generator.generate_image(
            description=description,
            output_path=str(output_path),
            dpi=300
        )
        
        print(f"\n✅ Success! Image saved to: {png_path}")
        
        generator.cleanup()
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
    except DependencyError as e:
        print(f"❌ Dependency error: {e}")
    except TikZGeneratorError as e:
        print(f"❌ Generation error: {e}")


def main():
    """Run all examples."""
    print("\n" + "="*60)
    print("TikZ Image Generator - Example Usage")
    print("="*60)
    print("\nNote: Make sure you have:")
    print("  1. Set OPENAI_API_KEY or GOOGLE_API_KEY environment variable")
    print("  2. Installed LaTeX (pdflatex)")
    print("  3. Installed ImageMagick or pdftoppm")
    print("\nRunning examples...")
    
    # Check for API keys
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    has_gemini = bool(os.getenv("GOOGLE_API_KEY"))
    
    if not has_openai and not has_gemini:
        print("\n⚠️  Warning: No API keys found. Examples may fail.")
        print("Set OPENAI_API_KEY or GOOGLE_API_KEY environment variable\n")
    
    # Run examples
    example_1_simple_shapes()
    example_2_flowchart()
    example_3_graph()
    example_4_network_diagram()
    example_5_context_manager()
    example_6_custom_provider()
    
    print("\n" + "="*60)
    print("All examples completed!")
    print(f"Check output directory: {output_dir}")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()



