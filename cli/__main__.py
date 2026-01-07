"""CLI interface for TikZ Image Generator."""

import argparse
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

from tikz_generator import TikZImageGenerator
from tikz_generator.exceptions import TikZGeneratorError, ConfigurationError, DependencyError

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate PNG images from text descriptions using TikZ and LLM",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with OpenAI
  python -m cli "A red circle with a blue square inside" output.png

  # Use Anthropic provider
  python -m cli "A flowchart" output.png --provider anthropic

  # Use local Ollama
  python -m cli "A graph" output.png --provider local --model llama2

  # High resolution output
  python -m cli "A diagram" output.png --dpi 600

  # Verbose mode
  python -m cli "A diagram" output.png --verbose
        """
    )
    
    parser.add_argument(
        "description",
        type=str,
        help="Image description text"
    )
    
    parser.add_argument(
        "output",
        type=str,
        help="Output PNG file path"
    )
    
    parser.add_argument(
        "--provider",
        type=str,
        choices=["openai", "anthropic", "local"],
        default="openai",
        help="LLM provider to use (default: openai)"
    )
    
    parser.add_argument(
        "--model",
        type=str,
        help="Model name (provider-specific, e.g., 'gpt-4', 'claude-3-opus-20240229', 'llama2')"
    )
    
    parser.add_argument(
        "--api-key",
        type=str,
        help="API key (overrides environment variable)"
    )
    
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="PNG resolution in DPI (default: 300)"
    )
    
    parser.add_argument(
        "--quality",
        type=int,
        default=100,
        choices=range(1, 101),
        metavar="[1-100]",
        help="Image quality 1-100 (default: 100)"
    )
    
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.3,
        help="LLM temperature (default: 0.3)"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--retries",
        type=int,
        default=1,
        help="Maximum number of retries on failure (default: 1)"
    )
    
    parser.add_argument(
        "--ollama-url",
        type=str,
        default="http://localhost:11434",
        help="Ollama API URL (for local provider, default: http://localhost:11434)"
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Prepare provider kwargs
        provider_kwargs = {
            "temperature": args.temperature
        }
        
        if args.api_key:
            provider_kwargs["api_key"] = args.api_key
        
        if args.model:
            provider_kwargs["model"] = args.model
        
        if args.provider == "local":
            provider_kwargs["base_url"] = args.ollama_url
        
        # Initialize generator
        if args.verbose:
            logger.info(f"Initializing generator with provider: {args.provider}")
        
        generator = TikZImageGenerator(
            provider_name=args.provider,
            **provider_kwargs
        )
        
        # Generate image
        if args.verbose:
            logger.info(f"Generating image from description: {args.description}")
            logger.info(f"Output path: {args.output}")
        
        png_path, tikz_code = generator.generate_image(
            description=args.description,
            output_path=args.output,
            dpi=args.dpi,
            quality=args.quality,
            verbose=args.verbose,
            max_retries=args.retries
        )
        
        # Cleanup
        generator.cleanup()
        
        # Print results
        print(f"\n✅ Success! Image generated at: {png_path}")
        if args.verbose:
            print(f"\nGenerated TikZ Code:\n{tikz_code}\n")
        
        sys.exit(0)
        
    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        print(f"\n❌ Configuration error: {e}", file=sys.stderr)
        print("\nPlease check your API keys and provider settings.", file=sys.stderr)
        sys.exit(1)
        
    except DependencyError as e:
        logger.error(f"Dependency error: {e}")
        print(f"\n❌ Missing dependency: {e}", file=sys.stderr)
        print("\nPlease install the required system dependencies.", file=sys.stderr)
        sys.exit(1)
        
    except TikZGeneratorError as e:
        logger.error(f"Generation error: {e}")
        print(f"\n❌ Failed to generate image: {e}", file=sys.stderr)
        sys.exit(1)
        
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        print("\n⚠️  Interrupted by user", file=sys.stderr)
        sys.exit(130)
        
    except Exception as e:
        logger.exception("Unexpected error")
        print(f"\n❌ Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()


