"""LLM provider implementations for TikZ code generation."""

import os
import logging
from abc import ABC, abstractmethod
from typing import Optional

from tikz_generator.exceptions import LLMProviderError, ConfigurationError

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def generate_tikz_code(self, description: str) -> str:
        """
        Generate TikZ code from image description.
        
        Args:
            description: Image description text
            
        Returns:
            TikZ code as string
            
        Raises:
            LLMProviderError: If generation fails
        """
        pass


class OpenAIProvider(LLMProvider):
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
        system_prompt = """You are a TikZ expert. Generate clean, compilable TikZ code based on image descriptions.

CRITICAL RULES - MUST FOLLOW:
1. Generate ONLY mathematical, scientific, or diagrammatic content
2. NEVER include UI elements, buttons, icons, download symbols, clipboard symbols, zoom icons, reset icons, or ANY interface components
3. NEVER include arrows pointing down (download icons), clipboard shapes, magnifying glass icons, refresh icons, or any application UI elements
4. NEVER include emoji symbols like 🔍, ↺, ⬇️, 📋, or any other UI-related symbols
5. Generate pure TikZ graphics only - no interface elements whatsoever
6. If the description mentions UI elements, buttons, icons, or controls, completely ignore those parts and generate only the core mathematical/diagrammatic content
7. Do NOT create any decorative elements that look like buttons, icons, or controls

Technical Guidelines:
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
- Center the diagram around the origin (0,0) when possible
- Use coordinate ranges that ensure all elements are visible and contained within the page
- For pgfplots bar charts or categorical data: ALWAYS define symbolic x coordinates in the axis options before using them. Example: \\begin{axis}[symbolic x coords={Label1, Label2, Label3}, ...] before using these labels in coordinates"""
        
        user_prompt = f"""Generate TikZ code for the following image description:

{description}

IMPORTANT: Generate ONLY the mathematical/diagrammatic content. 
- Do NOT include any UI elements, buttons, icons, download symbols, zoom icons, reset icons, or interface components
- Do NOT include emoji symbols (🔍, ↺, ⬇️, 📋, etc.)
- Do NOT create any decorative boxes, buttons, or controls
- Generate ONLY the core diagram (e.g., if asked for a number line, generate ONLY the number line, nothing else)

Return only the TikZ code (the content that goes inside \\begin{{tikzpicture}}...\\end{{tikzpicture}}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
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


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider for TikZ code generation."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-opus-20240229", temperature: float = 0.3):
        """
        Initialize Anthropic provider.
        
        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Model name (default: claude-3-opus-20240229)
            temperature: Sampling temperature (default: 0.3)
        """
        try:
            import anthropic
        except ImportError:
            raise ConfigurationError(
                "anthropic package not installed. Install with: pip install anthropic"
            )
        
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ConfigurationError(
                "Anthropic API key not provided. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.model = model
        self.temperature = temperature
        self.client = anthropic.Anthropic(api_key=self.api_key)
    
    def generate_tikz_code(self, description: str) -> str:
        """Generate TikZ code using Anthropic API."""
        system_prompt = """You are a TikZ expert. Generate clean, compilable TikZ code based on image descriptions.

CRITICAL RULES - MUST FOLLOW:
1. Generate ONLY mathematical, scientific, or diagrammatic content
2. NEVER include UI elements, buttons, icons, download symbols, clipboard symbols, zoom icons, reset icons, or ANY interface components
3. NEVER include arrows pointing down (download icons), clipboard shapes, magnifying glass icons, refresh icons, or any application UI elements
4. NEVER include emoji symbols like 🔍, ↺, ⬇️, 📋, or any other UI-related symbols
5. Generate pure TikZ graphics only - no interface elements whatsoever
6. If the description mentions UI elements, buttons, icons, or controls, completely ignore those parts and generate only the core mathematical/diagrammatic content
7. Do NOT create any decorative elements that look like buttons, icons, or controls

Technical Guidelines:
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
- Center the diagram around the origin (0,0) when possible
- Use coordinate ranges that ensure all elements are visible and contained within the page
- For pgfplots bar charts or categorical data: ALWAYS define symbolic x coordinates in the axis options before using them. Example: \\begin{axis}[symbolic x coords={Label1, Label2, Label3}, ...] before using these labels in coordinates"""
        
        user_prompt = f"""Generate TikZ code for the following image description:

{description}

IMPORTANT: Generate ONLY the mathematical/diagrammatic content. 
- Do NOT include any UI elements, buttons, icons, download symbols, zoom icons, reset icons, or interface components
- Do NOT include emoji symbols (🔍, ↺, ⬇️, 📋, etc.)
- Do NOT create any decorative boxes, buttons, or controls
- Generate ONLY the core diagram (e.g., if asked for a number line, generate ONLY the number line, nothing else)

Return only the TikZ code (the content that goes inside \\begin{{tikzpicture}}...\\end{{tikzpicture}}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile."""
        
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                temperature=self.temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            tikz_code = message.content[0].text.strip()
            
            # Clean up markdown code blocks if present
            tikz_code = OpenAIProvider._clean_tikz_code(tikz_code)
            
            logger.debug(f"Generated TikZ code: {tikz_code[:100]}...")
            return tikz_code
            
        except Exception as e:
            # Try to import Anthropic exceptions for better error handling
            try:
                import anthropic
                if isinstance(e, anthropic.AuthenticationError):
                    raise ConfigurationError(
                        "Invalid Anthropic API key. Please check your ANTHROPIC_API_KEY environment variable. "
                        "Get your API key from: https://console.anthropic.com/"
                    ) from e
            except (ImportError, AttributeError):
                pass
            
            error_str = str(e).lower()
            # Check for API key related errors in error message
            if "invalid" in error_str and ("api key" in error_str or "api_key" in error_str or "authentication" in error_str):
                raise ConfigurationError(
                    "Invalid Anthropic API key. Please check your ANTHROPIC_API_KEY environment variable. "
                    "Get your API key from: https://console.anthropic.com/"
                ) from e
            elif "authentication" in error_str or "unauthorized" in error_str:
                raise ConfigurationError(
                    "Anthropic API authentication failed. Please verify your API key is correct and has not expired."
                ) from e
            raise LLMProviderError(f"Anthropic API error: {str(e)}") from e


class LocalLLMProvider(LLMProvider):
    """Local LLM provider using Ollama for TikZ code generation."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama2", temperature: float = 0.3):
        """
        Initialize Local LLM provider (Ollama).
        
        Args:
            base_url: Ollama API base URL (default: http://localhost:11434)
            model: Model name (default: llama2)
            temperature: Sampling temperature (default: 0.3)
        """
        try:
            import requests
        except ImportError:
            raise ConfigurationError(
                "requests package not installed. Install with: pip install requests"
            )
        
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.requests = requests
    
    def generate_tikz_code(self, description: str) -> str:
        """Generate TikZ code using local Ollama API."""
        system_prompt = """You are a TikZ expert. Generate clean, compilable TikZ code based on image descriptions.

CRITICAL RULES - MUST FOLLOW:
1. Generate ONLY mathematical, scientific, or diagrammatic content
2. NEVER include UI elements, buttons, icons, download symbols, clipboard symbols, zoom icons, reset icons, or ANY interface components
3. NEVER include arrows pointing down (download icons), clipboard shapes, magnifying glass icons, refresh icons, or any application UI elements
4. NEVER include emoji symbols like 🔍, ↺, ⬇️, 📋, or any other UI-related symbols
5. Generate pure TikZ graphics only - no interface elements whatsoever
6. If the description mentions UI elements, buttons, icons, or controls, completely ignore those parts and generate only the core mathematical/diagrammatic content
7. Do NOT create any decorative elements that look like buttons, icons, or controls

Technical Guidelines:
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
- Center the diagram around the origin (0,0) when possible
- Use coordinate ranges that ensure all elements are visible and contained within the page
- For pgfplots bar charts or categorical data: ALWAYS define symbolic x coordinates in the axis options before using them. Example: \\begin{axis}[symbolic x coords={Label1, Label2, Label3}, ...] before using these labels in coordinates"""
        
        user_prompt = f"""Generate TikZ code for the following image description:

{description}

IMPORTANT: Generate ONLY the mathematical/diagrammatic content. 
- Do NOT include any UI elements, buttons, icons, download symbols, zoom icons, reset icons, or interface components
- Do NOT include emoji symbols (🔍, ↺, ⬇️, 📋, etc.)
- Do NOT create any decorative boxes, buttons, or controls
- Generate ONLY the core diagram (e.g., if asked for a number line, generate ONLY the number line, nothing else)

Return only the TikZ code (the content that goes inside \\begin{{tikzpicture}}...\\end{{tikzpicture}}), 
without any markdown formatting, explanations, or code blocks. The code should be ready to compile."""
        
        try:
            response = self.requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                    "options": {
                        "temperature": self.temperature
                    }
                },
                timeout=120
            )
            response.raise_for_status()
            
            result = response.json()
            tikz_code = result.get("response", "").strip()
            
            if not tikz_code:
                raise LLMProviderError("Empty response from Ollama API")
            
            # Clean up markdown code blocks if present
            tikz_code = OpenAIProvider._clean_tikz_code(tikz_code)
            
            logger.debug(f"Generated TikZ code: {tikz_code[:100]}...")
            return tikz_code
            
        except self.requests.exceptions.RequestException as e:
            raise LLMProviderError(f"Ollama API error: {str(e)}") from e
        except Exception as e:
            raise LLMProviderError(f"Local LLM error: {str(e)}") from e


def get_provider(provider_name: str, **kwargs) -> LLMProvider:
    """
    Factory function to get LLM provider by name.
    
    Args:
        provider_name: Name of provider ('openai', 'anthropic', 'local')
        **kwargs: Provider-specific arguments
        
    Returns:
        LLMProvider instance
        
    Raises:
        ConfigurationError: If provider name is invalid
    """
    providers = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "local": LocalLLMProvider,
    }
    
    provider_class = providers.get(provider_name.lower())
    if not provider_class:
        raise ConfigurationError(
            f"Unknown provider: {provider_name}. "
            f"Available providers: {', '.join(providers.keys())}"
        )
    
    return provider_class(**kwargs)

