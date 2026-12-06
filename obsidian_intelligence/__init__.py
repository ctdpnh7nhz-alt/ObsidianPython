"""Small offline static checks; suggestions are never automatic edits."""

from .analysis import Finding, analyze

__all__ = ["Finding", "analyze"]
