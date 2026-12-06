"""Small offline static checks; suggestions are never automatic edits."""

from .analysis import Finding, analyze, analyze_project

__all__ = ["Finding", "analyze", "analyze_project"]
