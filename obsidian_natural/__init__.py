"""Deterministic .obs translator; compiling never executes the source."""

from .compiler import NaturalSyntaxError, Translation, translate

__all__ = ["NaturalSyntaxError", "Translation", "translate"]
