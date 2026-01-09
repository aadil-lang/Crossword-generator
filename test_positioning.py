#!/usr/bin/env python3
"""Test script to verify positioning rules are working correctly."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from tikz_generator import TikZImageGenerator
from tikz_generator.exceptions import TikZGeneratorError, ConfigurationError

def test_positioning():
    """Test that generated TikZ code centers content at (0,0)."""
    
    print("🧪 Testing Positioning Rules Implementation\n")
    
    # Check if API key is set
    has_openai = bool(os.getenv('OPENAI_API_KEY'))
    has_anthropic = bool(os.getenv('ANTHROPIC_API_KEY'))
    
    if not has_openai and not has_anthropic:
        print("⚠️  Warning: No API keys found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY")
        print("   Testing will use local provider if Ollama is running.\n")
    
    # Test descriptions that should center at (0,0)
    test_cases = [
        "A red circle with radius 2",
        "A blue rectangle with width 4 and height 3",
        "A house shape with a rectangle base and triangle roof",
    ]
    
    provider_name = "openai" if has_openai else ("anthropic" if has_anthropic else "local")
    
    try:
        generator = TikZImageGenerator(provider_name=provider_name)
        
        for i, description in enumerate(test_cases, 1):
            print(f"Test {i}: {description}")
            print("-" * 60)
            
            try:
                # Generate TikZ code only (don't compile to save time)
                tikz_code = generator.generate_tikz_code(description)
                
                # Check if code contains (0,0) or coordinates around origin
                import re
                coords = re.findall(r'\((-?\d+\.?\d*)\s*[,;]\s*(-?\d+\.?\d*)\)', tikz_code)
                
                if coords:
                    x_coords = [float(x) for x, y in coords]
                    y_coords = [float(y) for x, y in coords]
                    
                    if x_coords and y_coords:
                        min_x, max_x = min(x_coords), max(x_coords)
                        min_y, max_y = min(y_coords), max(y_coords)
                        center_x = (min_x + max_x) / 2
                        center_y = (min_y + max_y) / 2
                        
                        print(f"  ✓ TikZ code generated")
                        print(f"  ✓ Coordinate range: X=[{min_x:.2f}, {max_x:.2f}], Y=[{min_y:.2f}, {max_y:.2f}]")
                        print(f"  ✓ Content center: ({center_x:.2f}, {center_y:.2f})")
                        
                        # Check if centered (within 1 unit of origin)
                        if abs(center_x) <= 1.0 and abs(center_y) <= 1.0:
                            print(f"  ✅ PASS: Content is centered at origin (within 1 unit)")
                        else:
                            print(f"  ⚠️  WARNING: Content center is at ({center_x:.2f}, {center_y:.2f}), not at (0,0)")
                            print(f"     This may indicate positioning rules need adjustment")
                else:
                    print(f"  ⚠️  No coordinates found in TikZ code")
                
                # Show first 200 chars of code
                print(f"  Code preview: {tikz_code[:200]}...")
                print()
                
            except Exception as e:
                print(f"  ❌ ERROR: {e}\n")
        
        generator.cleanup()
        print("✅ Positioning test completed!")
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_positioning()

