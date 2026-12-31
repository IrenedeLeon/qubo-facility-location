"""Custom exceptions for the application layer."""


class OptimizationValidationError(ValueError):
    """Raised when optimization inputs violate application constraints."""
