"""Preset loading and request building for Gemma4 Describe.

Pure standard-library logic (no ComfyUI imports) so it can be unit-tested
outside a ComfyUI install. The editable sources live in prompts/ as Markdown;
md2presets.py compiles them into presets.json, which this module re-reads on
mtime change every time the UI asks for the preset list and every time the
node runs, so preset edits need no restart. presets.json layout:

  {"system": "...", "system_text": "...",
   "groups": {"<Group>": {"system"?: "...", "presets": {name: text}}}}

A preset may also be {"text": "...", "min_tokens": N, "input": "image|video|text|any|both"}:
  min_tokens  long-form presets (H3) raise max_tokens to at least N
  input       what the preset needs (default "image"); "text" presets enhance
              the `text` input instead of describing an image; "both" needs an
              image and a text request (e.g. turning "make it night" into an
              edit instruction grounded in the image). A video can stand in for
              the image everywhere; "video" presets accept only a video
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
                if kind not in ("image", "video", "text", "any", "both"):
                    raise ValueError(f"{group} / {name}: input must be image, video, text, any or both")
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


VIDEO_REPORT_SYSTEM = (
    "You describe a video for a writer who cannot see it. Answer with the description only, "
    "in plain prose with no preamble and no markdown. Describe only what is visible."
)
VIDEO_REPORT_INSTRUCTION = (
    "A video is attached. It is {seconds:.1f} seconds long. You cannot hear its sound. Describe "
    "it so that it can be used as a reference: the visual style, the setting and lighting, every "
    "person (apparent age, build, face, hair, clothing) and important object, then what happens "
    "from start to end with times in seconds, including each cut and every camera movement."
)


def _tag(kind, number, labelled):
    """`labelled` is the preset's text: formats with reference labels (H3) name that kind in it."""
    return f"<{kind} {number}>" if f"<{kind} " in labelled else f"{kind.lower()} {number}"


def _media_note(images, videos, described, audios, labelled, has_sound):
    """Tell the model what is attached and how it is numbered; presets are mostly written for stills.

    `described` means the videos are not attached but described further down.
    """
    lines = []
    if images > 1:
        lines.append(f"{images} images are attached, in this order"
                     + (f": <Picture 1> to <Picture {images}>." if "<Picture " in labelled else "."))
    elif images and "<Picture " in labelled:
        lines.append("One image is attached. It is <Picture 1>.")
    if videos and not described:
        note = f"A video is attached. It is {videos[0]:.1f} seconds long. "
        note += "Its sound is reported at the end." if has_sound else "You cannot hear its sound."
        if "<Video " in labelled:
            note += " It is <Video 1>."
        elif not images:
            note += (" Where these instructions say image, they mean this video: cover what "
                     "happens from start to end, including subject and camera movement.")
        lines.append(note)
    elif videos:
        listed = ", ".join(f"{_tag('Video', n, labelled)} ({seconds:.1f} seconds)"
                           for n, seconds in enumerate(videos, 1))
        note = (f"{len(videos)} videos were supplied: {listed}. They are not attached; each is "
                f"described below by a viewer who watched it.")
        if "<Video " not in labelled and not images:
            note += " Where these instructions say image, they mean these videos."
        lines.append(note)
    if audios:
        listed = ", ".join(
            _tag("Audio", n, labelled) + (f" (the soundtrack of {_tag('Video', video, labelled)})"
                                          if video else " (a separate audio clip)")
            for n, (video, _) in enumerate(audios, 1))
        lines.append(f"Audio was supplied: {listed}. You cannot hear it; what is heard in each is "
                     f"reported at the end.")
    return " ".join(lines)


def build_request(preset, custom_instruction="", text="", images=0, max_tokens=512,
                  videos=(), sound="", video_reports=(), audios=(), duration=0):
    """Work out what to send for one run.

    `images` is how many pictures are connected and `videos` the length in
    seconds of each connected video. One video is attached to the request;
    several are each described by a request of their own first, and those
    descriptions come in as `video_reports`, in the same order.
    `audios` is one (video number or None, report) per connected audio, in
    label order: the number says which video it is the soundtrack of.
    `sound` is an unlabelled timed report of what is heard (Describe Audio's output).
    `duration` is the length in seconds of the video the prompt is for; 0 leaves it unstated.
    Returns {"system", "instruction", "use_image", "use_video", "max_tokens"}. Raises
    RuntimeError with a message for the node UI when the preset is unknown or
    its inputs (image, video and/or text) are missing.
    """
    resolved = resolve_preset(preset)
    if resolved is None:
        raise RuntimeError(f"Unknown preset {preset!r}; check {PRESETS_FILE}"
                           + (f" ({_presets_cache['error']})" if _presets_cache["error"] else ""))
    instruction, kind = resolved["text"], resolved["input"]
    max_tokens = max(int(max_tokens), resolved["min_tokens"])
    user_text = (text or "").strip()
    sound = (sound or "").strip()
    if kind == "video" and not videos:
        raise RuntimeError(f"Preset {preset!r} describes a video, but no video is connected.")
    if kind in ("image", "both") and not (images or videos):
        raise RuntimeError(f"Preset {preset!r} describes an image, but no image or video is "
                           f"connected. Connect one, or pick a text preset.")
    if kind == "text" and not user_text:
        raise RuntimeError(f"Preset {preset!r} enhances a text prompt, but `text` is empty.")
    if kind == "both" and not user_text:
        raise RuntimeError(f"Preset {preset!r} needs a request in `text` as well as the image or video.")
    if not (images or videos or user_text or sound or audios):
        raise RuntimeError("Nothing to work from: connect an image or video, or fill in `text`.")
    # Text presets ignore connected pictures and videos; the others use whatever is present.
    if kind == "text":
        images, videos = 0, ()
    described = len(videos) > 1
    use_image, use_video = images > 0, bool(videos) and not described
    system = resolved["system"] if images or videos else resolved["system_text"]

    extra = (custom_instruction or "").strip()
    if preset == CUSTOM:
        if not (extra or user_text):
            raise RuntimeError("preset is 'custom' but custom_instruction is empty")
        instruction = extra
    elif extra:
        instruction = f"{instruction}\n\nAdditional constraint: {extra}"
    labelled = system + instruction
    note = _media_note(images, videos, described, audios, labelled,
                       sound or any(video == 1 for video, _ in audios))
    if note:
        instruction = f"{note}\n\n{instruction}"
    if duration > 0:
        instruction += (f"\n\nThe video this prompt is for is {duration} seconds long. Plan the "
                        f"prompt to fill all {duration} seconds, and keep every time and cut "
                        f"inside that length.")
    if user_text:
        label = "User's intent for the result" if images or videos else "User prompt"
        instruction = f"{instruction}\n\n{label}:\n{user_text}".strip()
    if described:
        instruction += "\n\nThe supplied videos, with times in seconds:" + "".join(
            f"\n\n{_tag('Video', n, labelled)} ({seconds:.1f} seconds):\n{report.strip()}"
            for n, (seconds, report) in enumerate(zip(videos, video_reports), 1))
    if audios:
        instruction += (
            "\n\nThe supplied audio, from a transcriber and a sound detector, with times in "
            "seconds. Use it for speech and sounds and keep quoted words exactly. Voice timbre "
            "and musical style are not reported:" + "".join(
                f"\n\n{_tag('Audio', n, labelled)}:\n{report.strip()}"
                for n, (_, report) in enumerate(audios, 1)))
    if sound:
        instruction = (f"{instruction}\n\nSound of the source clip, from a transcriber and a sound "
                       f"detector, with times in seconds. Use it for speech and sounds, keep quoted "
                       f"words exactly, and do not invent other dialogue:\n{sound}").strip()
    return {"system": system, "instruction": instruction,
            "use_image": use_image, "use_video": use_video, "max_tokens": max_tokens}


def clean_caption(caption):
    """Strip the lead-ins Gemma still occasionally adds despite the system turn."""
    caption = caption.strip()
    for lead in ("Here is a description", "Here's a description", "Description:",
                 "Sure,", "Certainly,"):
        if caption.startswith(lead):
            caption = caption.split(":", 1)[-1].strip() if ":" in caption[:60] else caption
            break
    return caption.strip().strip('"')
