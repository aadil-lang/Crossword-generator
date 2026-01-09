"""Custom exceptions for TikZ Image Generator."""


class TikZGeneratorError(Exception):
    """Base exception for all TikZ generator errors."""
    pass


class LLMProviderError(TikZGeneratorError):
    """Exception raised when LLM provider fails."""
    pass


class LaTeXCompilationError(TikZGeneratorError):
    """Exception raised when LaTeX compilation fails."""
    pass


class ImageConversionError(TikZGeneratorError):
    """Exception raised when PDF to PNG conversion fails."""
    pass


class DependencyError(TikZGeneratorError):
    """Exception raised when required system dependencies are missing."""
    pass


class ConfigurationError(TikZGeneratorError):
    """Exception raised when configuration is invalid."""
    pass



