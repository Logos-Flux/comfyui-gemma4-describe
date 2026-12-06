"""Gemma4 Describe pack: image and/or text -> prompt against the local
Gemma-4 VLM, plus a gateway start/stop gate. See README.md."""

from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
