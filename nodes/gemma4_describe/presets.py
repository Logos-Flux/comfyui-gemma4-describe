"""Preset loading and request building for Gemma4 Describe.

Pure standard-library logic (no ComfyUI imports) so it can be unit-tested
outside a ComfyUI install. The editable sources live in prompts/ as Markdown;
md2presets.py compiles them into presets.json, which this module re-reads on
mtime change every time the UI asks for the preset list and every time the
node runs, so preset edits need no restart. presets.json layout:

  {"system": "...", "system_text": "...",
   "groups": {"<Group>": {"system"?: "...", "presets": {name: text}}}}

A preset may also be {"text": "...", "min_tokens": N, "input": "image|text|any|both"}:
  min_tokens  long-form presets (H3) raise max_tokens to at least N
  input       what the preset needs (default "image"); "text" presets enhance
              the `text` input instead of describing an image; "both" needs an
              image and a text request (e.g. turning "make it night" into an
              edit instruction grounded in the image)
Text mode uses "system_text" (group, then top level) when a group has no
system of its own, because the shared image system says "describe only what
is visible", which is wrong for prompt enhancement.
Dropdown values are "<Group> / <name>"; web/gemma4_family.js adds the `family`
filter on top. The system turn carries the "no preamble" rule, which is what
stops Gemma prefixing every answer with "Here is a description of the image:".
"""
import json
import os

PRESETS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presets.json")
GROUP_SEP = " / "
CUSTOM = "custom"
DEFAULT_PRESET = "Krea-2 / i2i detail prompt"
FALLBACK_SYSTEM = (
    "You are a precise visual describer. Answer with the description only — no "
    "preamble, no commentary, no markdown, no bullet points, and never refer to "
    "'the image' or 'this picture'. Describe only what is actually visible."
)
FALLBACK_SYSTEM_TEXT = (
    "You are an expert prompt writer for image and video generation models. Rewrite "
    "the user's prompt as instructed, preserving their intent and every specific "
    "detail. Output only the final prompt, with no preface or commentary."
)
# Older preset names, still stored in saved workflows and blueprints. Renaming
# a preset or a group breaks those unless the old name is added here. Each
# value must be a current name (no chains).
LEGACY_PRESETS = {
    "i2i detail prompt (Krea2)": "Krea-2 / i2i detail prompt",
    "edit instruction (Krea2 Edit)": "Krea-2 / identity edit",
    "Krea 2 / edit instruction": "Krea-2 / identity edit",
    "detailed description": "General Image i2t it2t / detailed description",
    "short caption": "General Image i2t it2t / short caption",
    "subject only": "General Image i2t it2t / subject only",
    "background only": "General Image i2t it2t / background only",
    "style and medium": "General Image i2t it2t / style and medium",
    "General / background only": "General Image i2t it2t / background only",
    "General / cinematic description": "General Image i2t it2t / cinematic description",
    "General / detailed analysis": "General Image i2t it2t / detailed analysis",
    "General / detailed description": "General Image i2t it2t / detailed description",
    "General / interior background (exhaustive)": "General Image i2t it2t / interior background (exhaustive)",
    "General / refine (text)": "General Text t2t / refine (text)",
    "General Image i2t it2t / refine (text)": "General Text t2t / refine (text)",
    "H3-image / plus-test": "H3-image / t2i design-layout",
    "General / short caption": "General Image i2t it2t / short caption",
    "General / style and medium": "General Image i2t it2t / style and medium",
    "General / subject only": "General Image i2t it2t / subject only",
    "General / tags": "General Image i2t it2t / tags",
    "General / ultra detailed description": "General Image i2t it2t / ultra detailed description",
    "General / artistic style (text)": "General Text t2t / artistic style (text)",
    "General / creative rewrite (text)": "General Text t2t / creative rewrite (text)",
    "General / detailed visual (text)": "General Text t2t / detailed visual (text)",
    "General / enhance (text)": "General Text t2t / enhance (text)",
    "General / technical specs (text)": "General Text t2t / technical specs (text)",
    "Krea 2 / general edit": "Krea-2 / general edit",
    "Krea 2 / i2i detail prompt": "Krea-2 / i2i detail prompt",
    "Krea 2 / identity edit": "Krea-2 / identity edit",
    "Krea 2 / t2i prompt": "Krea-2 / t2i prompt",
    "Krea 2 / lora caption": "Krea-2 / subject lora caption",
    "H3 / i2v prompt": "H3-video / i2va prompt",
    "H3 / ref prompt": "H3-video / ref prompt",
    "H3 / t2v prompt": "H3-video / t2v prompt",
    "LTX / i2v prompt": "LTX2-5 / i2v prompt",
    "LTX / t2v prompt": "LTX2-5 / t2v prompt",
}

_presets_cache = {"mtime": None, "table": {}, "system": FALLBACK_SYSTEM,
                  "system_text": FALLBACK_SYSTEM_TEXT, "error": None}


def load_presets():
    """Return {"<Group> / <name>": preset dict}; last good copy on error.

    Preset dict: text, min_tokens, input, system (image mode), system_text (text mode).
    """
    try:
        mtime = os.path.getmtime(PRESETS_FILE)
        if mtime == _presets_cache["mtime"]:
            return _presets_cache["table"]
        with open(PRESETS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        system = data.get("system") or FALLBACK_SYSTEM
        system_text = data.get("system_text") or FALLBACK_SYSTEM_TEXT
        table = {}
        for group, body in (data.get("groups") or {}).items():
            gsys = body.get("system") or system
            # A group's own system (H3, LTX) covers both modes unless it also
            # ships a system_text; otherwise text mode gets the shared text system.
            gsys_text = body.get("system_text") or body.get("system") or system_text
            for name, val in (body.get("presets") or {}).items():
                val = val if isinstance(val, dict) else {"text": val}
                kind = (val.get("input") or "image").lower()
                if kind not in ("image", "text", "any", "both"):
                    raise ValueError(f"{group} / {name}: input must be image, text, any or both")
                table[f"{group}{GROUP_SEP}{name}"] = {
                    "text": val.get("text", ""), "min_tokens": int(val.get("min_tokens") or 0),
                    "input": kind, "system": gsys, "system_text": gsys_text}
        _presets_cache.update(mtime=mtime, table=table, system=system,
                              system_text=system_text, error=None)
    except (OSError, ValueError, AttributeError, TypeError) as e:
        _presets_cache["error"] = f"{PRESETS_FILE}: {e}"
        print(f"[Gemma4Describe] could not load presets, using last good copy: {e}")
    return _presets_cache["table"]


def resolve_preset(preset):
    """Map a dropdown value (or a legacy name) to its preset dict, or None."""
    table = load_presets()
    if preset == CUSTOM:
        return {"text": "", "min_tokens": 0, "input": "any",
                "system": _presets_cache["system"], "system_text": _presets_cache["system_text"]}
    key = LEGACY_PRESETS.get(preset, preset)
    return table.get(key)


def build_request(preset, custom_instruction="", text="", has_image=False, max_tokens=512):
    """Work out what to send for one run.

    Returns {"system", "instruction", "use_image", "max_tokens"}. Raises
    RuntimeError with a message for the node UI when the preset is unknown or
    its inputs (image and/or text) are missing.
    """
    resolved = resolve_preset(preset)
    if resolved is None:
        raise RuntimeError(f"Unknown preset {preset!r}; check {PRESETS_FILE}"
                           + (f" ({_presets_cache['error']})" if _presets_cache["error"] else ""))
    instruction, kind = resolved["text"], resolved["input"]
    max_tokens = max(int(max_tokens), resolved["min_tokens"])
    user_text = (text or "").strip()
    if kind in ("image", "both") and not has_image:
        raise RuntimeError(f"Preset {preset!r} describes an image, but no image is "
                           f"connected. Connect one, or pick a text preset.")
    if kind == "text" and not user_text:
        raise RuntimeError(f"Preset {preset!r} enhances a text prompt, but `text` is empty.")
    if kind == "both" and not user_text:
        raise RuntimeError(f"Preset {preset!r} needs a request in `text` as well as the image.")
    if not has_image and not user_text:
        raise RuntimeError("Nothing to work from: connect an image or fill in `text`.")
    # Text presets ignore a connected image; image/any presets use it when present.
    use_image = has_image and kind != "text"
    system = resolved["system"] if use_image else resolved["system_text"]

    extra = (custom_instruction or "").strip()
    if preset == CUSTOM:
        if not extra and not user_text:
            raise RuntimeError("preset is 'custom' but custom_instruction is empty")
        instruction = extra
    elif extra:
        instruction = f"{instruction}\n\nAdditional constraint: {extra}"
    if user_text:
        label = "User's intent for the result" if use_image else "User prompt"
        instruction = f"{instruction}\n\n{label}:\n{user_text}".strip()
    return {"system": system, "instruction": instruction,
            "use_image": use_image, "max_tokens": max_tokens}


def clean_caption(caption):
    """Strip the lead-ins Gemma still occasionally adds despite the system turn."""
    caption = caption.strip()
    for lead in ("Here is a description", "Here's a description", "Description:",
                 "Sure,", "Certainly,"):
        if caption.startswith(lead):
            caption = caption.split(":", 1)[-1].strip() if ":" in caption[:60] else caption
            break
    return caption.strip().strip('"')
