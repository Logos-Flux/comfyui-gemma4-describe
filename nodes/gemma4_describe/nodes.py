"""Gemma4 Describe: image and/or text to prompt, using a Gemma 4 model you serve.

Talks OpenAI-compatible `/v1/chat/completions` to any server that hosts a
vision-capable Gemma 4 (vLLM, llama.cpp's llama-server, LM Studio, ...).
Outputs a STRING, so it drops straight into CLIPTextEncode or any other
prompt input.

Two nodes:
  Gemma4Describe        image and/or text -> prompt, with presets tuned per
                        downstream model (prompts/*.md compiled to presets.json,
                        grouped by model family, edited without a restart; the
                        preset logic lives in presets.py)
  Gemma4ServiceControl  optional start/stop gate for people who run the model
                        behind the Logos-Flux GPU gateway
                        (https://github.com/Logos-Flux/gateway)

No extra Python dependencies: requests, Pillow, torch and numpy all ship with
ComfyUI.
"""
import base64
import io
import json
import os
import time

import numpy as np
import requests
from PIL import Image

from . import presets as _presets
from .presets import CUSTOM, DEFAULT_PRESET, PRESETS_FILE, load_presets, resolve_preset

# Every default can be set per ComfyUI process with an environment variable
# and overridden per node. 127.0.0.1:8000 is where `vllm serve` listens.
DEFAULT_ENDPOINT = os.environ.get("GEMMA4_VLM_ENDPOINT", "http://127.0.0.1:8000/v1")
# Empty = use the first model the server lists at /v1/models.
DEFAULT_MODEL = os.environ.get("GEMMA4_VLM_MODEL", "")
# Sent as "Authorization: Bearer ..." to the model server when set.
API_KEY = os.environ.get("GEMMA4_VLM_API_KEY", "")
# Optional: a Logos-Flux gateway (https://github.com/Logos-Flux/gateway) that
# can start and stop the model server. Empty = no gateway; the node then only
# checks that the endpoint answers.
GATEWAY_URL = os.environ.get("GATEWAY_URL", "").rstrip("/")
GATEWAY_TOKEN = os.environ.get("GATEWAY_API_TOKEN", "")
# Gateway service to boot when the endpoint is down. Per-node `service` input
# overrides it; it must be the gateway service that serves `endpoint`.
SERVICE_NAME = os.environ.get("GEMMA4_VLM_SERVICE", "")
# Gateway service name of ComfyUI itself, released once to make room for the model.
COMFY_SERVICE = os.environ.get("GEMMA4_COMFY_SERVICE", "")


def _tensor_to_data_url(image, max_side, quality=90, index=0):
    """ComfyUI IMAGE tensor (B,H,W,C float 0-1) -> JPEG data URL of frame `index`."""
    frame = image[index]
    arr = frame.detach().cpu().numpy() if hasattr(frame, "detach") else np.asarray(frame)
    arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(arr).convert("RGB")
    if max_side and max(pil.size) > max_side:
        scale = max_side / max(pil.size)
        pil = pil.resize((max(1, round(pil.width * scale)),
                          max(1, round(pil.height * scale))), Image.LANCZOS)
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _gateway_headers():
    return {"Authorization": f"Bearer {GATEWAY_TOKEN}"} if GATEWAY_TOKEN else {}


def _api_headers():
    return {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}


def _service_healthy(endpoint, timeout=4):
    """True when the server answers /health (vLLM, llama-server) or lists its
    models at /v1/models (servers with no /health, such as LM Studio)."""
    base = endpoint.rstrip("/")
    for url in (base.removesuffix("/v1") + "/health", base + "/models"):
        try:
            if requests.get(url, headers=_api_headers(), timeout=timeout).status_code == 200:
                return True
        except requests.RequestException:
            pass
    return False


def _first_model(endpoint, timeout=10):
    """Id of the first model the server lists, for an empty `model` input."""
    try:
        r = requests.get(endpoint.rstrip("/") + "/models", headers=_api_headers(), timeout=timeout)
        return r.json()["data"][0]["id"]
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as e:
        raise RuntimeError(
            f"`model` is empty and {endpoint} did not list a model at /models ({e}). "
            f"Fill in `model` with the name your server serves.") from e


def _release_comfyui():
    """Drop ComfyUI's resident models via the gateway (its gateway.release -> /free).

    The server keeps running; only cached model weights are freed, and they
    reload on the next sample. Captioning always precedes sampling in these
    graphs, so reclaiming here costs one model reload and nothing else.
    """
    if not COMFY_SERVICE:
        return False
    try:
        r = requests.post(f"{GATEWAY_URL}/services/{COMFY_SERVICE}/release",
                          headers=_gateway_headers(), timeout=120)
        return r.status_code < 400
    except requests.RequestException:
        return False


def ensure_service(endpoint, service=None, wait_seconds=600, free_comfyui_if_needed=True):
    """Make sure `endpoint` answers, starting `service` through the gateway if needed.

    Without a gateway (GATEWAY_URL unset, or no service name) this only checks
    the endpoint and raises a clear error when it is down.

    With one, the gateway owns the lifecycle, so it checks the model fits in
    free memory before anything allocates. One retry path matters in practice:
    with a large diffusion model resident, ComfyUI holds the memory and the
    gateway returns 409 insufficient_vram. Releasing ComfyUI's model cache
    first (GEMMA4_COMFY_SERVICE) is often enough to fit, so do that once and
    retry rather than failing the graph.
    """
    service = (service or "").strip() or SERVICE_NAME
    if _service_healthy(endpoint):
        return "already running"
    if not GATEWAY_URL or not service:
        raise RuntimeError(
            f"No model server is answering at {endpoint}. Start your Gemma 4 server "
            f"(for example `vllm serve <model>` or `llama-server -m <model>.gguf --mmproj "
            f"<mmproj>.gguf --jinja`) and set the node's `endpoint` to its /v1 URL.")

    def _start():
        """POST /start. The gateway blocks until the container is up (a minute
        or two for a model this size), so the timeout must exceed that. A read timeout does NOT
        mean failure — the start is already underway server-side, so report it
        as such and let the health poll below decide."""
        try:
            return requests.post(f"{GATEWAY_URL}/services/{service}/start",
                                 headers=_gateway_headers(), timeout=300)
        except requests.Timeout:
            return None

    try:
        r = _start()
        if r is None:
            r = type("_R", (), {"status_code": 202, "text": "start in progress"})()
        if r.status_code == 401:
            raise RuntimeError(
                "gateway rejected the token. Set GATEWAY_API_TOKEN on the ComfyUI "
                "container, or start the service manually:\n"
                f"  curl -X POST -H 'Authorization: Bearer <token>' "
                f"{GATEWAY_URL}/services/{service}/start")
        if r.status_code == 409 and "insufficient_vram" in r.text and free_comfyui_if_needed:
            if _release_comfyui():
                time.sleep(3)
                r = _start()
        if r.status_code >= 400:
            detail = r.text[:300]
            if "insufficient_vram" in detail:
                raise RuntimeError(
                    f"not enough free VRAM to start {service} even after releasing "
                    f"ComfyUI's models: {detail}\nStop another GPU service and retry — "
                    f"see the gateway's /services list.")
            raise RuntimeError(f"gateway refused to start {service}: "
                               f"{r.status_code} {detail}")
    except requests.RequestException as e:
        raise RuntimeError(f"could not reach the gateway at {GATEWAY_URL}: {e}") from e

    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        if _service_healthy(endpoint):
            return "started"
        time.sleep(5)
    raise RuntimeError(
        f"{service} did not become healthy within {wait_seconds}s. "
        f"Check: GET {GATEWAY_URL}/services/{service}")


class Gemma4Describe:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "preset": (list(load_presets().keys()) + [CUSTOM], {
                    "default": DEFAULT_PRESET,
                    "tooltip": "Instruction sent with the image or text, from presets.json "
                               "('<group> / <name>'). Pick 'custom' to use the "
                               "custom_instruction box instead."}),
                "custom_instruction": ("STRING", {
                    "multiline": True, "default": "",
                    "tooltip": "Used when preset is 'custom'. Also appended as an "
                               "extra constraint to any other preset if non-empty."}),
                "max_tokens": ("INT", {"default": 512, "min": 16, "max": 8192, "step": 8,
                                        "tooltip": "Reply length cap. Long-form presets raise "
                                                   "it to their own minimum automatically."}),
                "temperature": ("FLOAT", {"default": 0.3, "min": 0.0, "max": 2.0, "step": 0.05,
                                          "tooltip": "0.0-0.4 for captioning. Higher only if "
                                                     "you want prompt variety across seeds."}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFF,
                                 "control_after_generate": True,
                                 "tooltip": "Changing this re-runs the node instead of "
                                            "serving ComfyUI's cached result."}),
            },
            "optional": {
                "image": ("IMAGE", {"tooltip": "Image to describe. Optional: text presets "
                                               "work from the `text` input alone."}),
                "prefix": ("STRING", {"multiline": False, "default": "",
                                      "tooltip": "Prepended to the caption verbatim, "
                                                 "e.g. a LoRA trigger word."}),
                "suffix": ("STRING", {"multiline": False, "default": ""}),
                "max_image_side": ("INT", {"default": 1024, "min": 256, "max": 2048, "step": 64,
                                           "tooltip": "Image is downscaled to this before "
                                                      "encoding. 1024 is plenty and keeps "
                                                      "requests fast."}),
                "auto_start_service": ("BOOLEAN", {"default": True,
                                                   "tooltip": "Only with a gateway "
                                                              "(GATEWAY_URL): ask it to boot "
                                                              "`service` if the endpoint is "
                                                              "down. No effect otherwise."}),
                "endpoint": ("STRING", {"multiline": False, "default": DEFAULT_ENDPOINT,
                                        "tooltip": "OpenAI-compatible base URL of your Gemma 4 "
                                                   "server, ending in /v1."}),
                "model": ("STRING", {"multiline": False, "default": DEFAULT_MODEL,
                                     "tooltip": "Model name the server serves. Empty = the "
                                                "first model it lists."}),
                "service": ("STRING", {"multiline": False, "default": SERVICE_NAME,
                                       "tooltip": "Only with a gateway: the gateway service "
                                                  "that serves `endpoint`. Started by "
                                                  "auto_start_service."}),
                # New widgets go at the END: saved workflows store widgets positionally.
                "text": ("STRING", {"multiline": True, "default": "",
                                    "tooltip": "Prompt to enhance (text presets), or with an "
                                               "image, what you want the result to show."}),
                "max_images": ("INT", {"default": 1, "min": 1, "max": 10,
                                       "tooltip": "How many images of a batch to send, in "
                                                  "order, as <Picture 1>, <Picture 2>, ... "
                                                  "1 sends only the first. Raise it for "
                                                  "multi-reference presets (first and last "
                                                  "frame, several reference images)."}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, preset=None):
        # Replaces ComfyUI's "value not in list" check for `preset` so workflows
        # saved with pre-presets.json names keep running. A `preset` wired from
        # another node has no value yet at validation time (None or absent);
        # describe() checks the real value at run time.
        if preset is not None and resolve_preset(preset) is None:
            return f"Unknown preset {preset!r}; add it to presets.json or pick another"
        return True

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # Re-run when presets.json changes, so an edited preset is not served
        # from ComfyUI's cache when the seed and other inputs are unchanged.
        try:
            return os.path.getmtime(PRESETS_FILE)
        except OSError:
            return 0.0

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("caption",)
    FUNCTION = "describe"
    CATEGORY = "gemma4"
    DESCRIPTION = ("Turn an image and/or a text prompt into a prompt with a Gemma 4 "
                   "model you serve, using presets from presets.json.")

    def describe(self, preset, custom_instruction, max_tokens, temperature, seed,
                 image=None, prefix="", suffix="", max_image_side=1024,
                 auto_start_service=True, endpoint=DEFAULT_ENDPOINT, model=DEFAULT_MODEL,
                 service=SERVICE_NAME, text="", max_images=1):
        req = _presets.build_request(preset, custom_instruction, text,
                                     has_image=image is not None, max_tokens=max_tokens)
        system, instruction = req["system"], req["instruction"]
        use_image, max_tokens = req["use_image"], req["max_tokens"]

        service = (service or "").strip() or SERVICE_NAME
        if auto_start_service:
            ensure_service(endpoint, service)
        elif not _service_healthy(endpoint):
            raise RuntimeError(f"No model server is answering at {endpoint}. Start it, or "
                               f"enable auto_start_service if a gateway manages it.")
        model = (model or "").strip() or _first_model(endpoint)

        payload = {
            "model": model,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "seed": int(seed),
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": (
                    [{"type": "image_url",
                      "image_url": {"url": _tensor_to_data_url(image, max_image_side, index=i)}}
                     for i in range(min(len(image), max(1, int(max_images))))]
                    if use_image else []) + [{"type": "text", "text": instruction}]},
            ],
        }
        try:
            r = requests.post(f"{endpoint.rstrip('/')}/chat/completions",
                              json=payload, headers=_api_headers(), timeout=300)
        except requests.RequestException as e:
            raise RuntimeError(f"request to {endpoint} failed: {e}") from e
        if r.status_code >= 400:
            raise RuntimeError(f"{endpoint} returned {r.status_code}: {r.text[:500]}")

        try:
            choice = r.json()["choices"][0]
            caption = (choice["message"]["content"] or "").strip()
            if choice.get("finish_reason") == "length":
                print(f"[Gemma4Describe] WARNING: reply hit max_tokens={max_tokens} and is "
                      f"truncated (preset {preset!r}); raise max_tokens.")
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise RuntimeError(f"unexpected response from {endpoint}: {r.text[:500]}") from e
        if not caption:
            raise RuntimeError(
                f"The model returned no text (finish_reason "
                f"{choice.get('finish_reason')!r}). If it spent the whole budget on "
                f"reasoning, raise max_tokens.")

        caption = _presets.clean_caption(caption)
        return (f"{prefix}{caption}{suffix}",)


class Gemma4ServiceControl:
    """Explicit start/stop gate for a model served behind a Logos-Flux gateway,
    for batch runs that want it up once up front (or stopped before a big
    diffusion job) rather than per-node. Needs GATEWAY_URL."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "action": (["ensure running", "stop"], {"default": "ensure running"}),
                "passthrough": ("STRING", {"multiline": False, "default": "",
                                           "forceInput": False}),
            },
            "optional": {
                "service": ("STRING", {"multiline": False, "default": SERVICE_NAME}),
                "endpoint": ("STRING", {"multiline": False, "default": DEFAULT_ENDPOINT}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("passthrough", "status")
    FUNCTION = "control"
    CATEGORY = "gemma4"
    OUTPUT_NODE = False

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return time.time()

    def control(self, action, passthrough, service=SERVICE_NAME, endpoint=DEFAULT_ENDPOINT):
        service = (service or "").strip() or SERVICE_NAME
        if action == "stop":
            if not GATEWAY_URL or not service:
                raise RuntimeError("Stopping a service needs a gateway: set GATEWAY_URL "
                                   "and the node's `service`.")
            try:
                r = requests.post(f"{GATEWAY_URL}/services/{service}/stop",
                                  headers=_gateway_headers(), timeout=60)
                status = f"stop -> {r.status_code}"
            except requests.RequestException as e:
                status = f"stop failed: {e}"
        else:
            status = ensure_service(endpoint, service)
        return (passthrough, status)


NODE_CLASS_MAPPINGS = {
    "Gemma4Describe": Gemma4Describe,
    "Gemma4ServiceControl": Gemma4ServiceControl,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "Gemma4Describe": "Gemma4 Describe (image/text → prompt)",
    "Gemma4ServiceControl": "Gemma4 Service (start/stop)",
}
