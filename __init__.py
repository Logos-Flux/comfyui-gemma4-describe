"""Gemma4 Describe: turn an image, a video and/or a text prompt into a prompt
for a downstream model, using a Gemma 4 model you serve. Describe Audio gives
it the words and sounds of a clip.

Node class names (Gemma4Describe, Gemma4ServiceControl, DescribeAudio) are the
saved-workflow contract and stay stable across releases.
"""

from .nodes import describe_audio, gemma4_describe

NODE_CLASS_MAPPINGS = {**gemma4_describe.NODE_CLASS_MAPPINGS,
                       **describe_audio.NODE_CLASS_MAPPINGS}
NODE_DISPLAY_NAME_MAPPINGS = {**gemma4_describe.NODE_DISPLAY_NAME_MAPPINGS,
                              **describe_audio.NODE_DISPLAY_NAME_MAPPINGS}

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
