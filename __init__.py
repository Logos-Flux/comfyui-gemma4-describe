"""Gemma4 Describe: turn an image and/or a text prompt into a prompt for a
downstream model, using a Gemma 4 model you serve.

Node class names (Gemma4Describe, Gemma4ServiceControl) are the
saved-workflow contract and stay stable across releases.
"""

from .nodes.gemma4_describe import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
