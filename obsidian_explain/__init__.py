"""Deterministic, offline explanations of ordinary Python exceptions."""

from .core import explain, format_explanation, register_rule

__all__ = ["explain", "format_explanation", "register_rule"]
