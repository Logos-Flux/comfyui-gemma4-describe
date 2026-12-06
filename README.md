# Gemma4 Describe for ComfyUI

Turn an image, a typed prompt, or both into a prompt for your image or video
model, using a Gemma 4 model you run yourself. The output is a STRING that
plugs into CLIPTextEncode or any other prompt input.

- **Describe an image**: caption, tags, detailed description, LoRA training captions.
- **Enhance a prompt**: rewrite a short idea into a full prompt, in the style a
  specific model expects.
- **Write edit instructions**: image plus "what I want changed" in, a precise
  edit instruction out.

It ships 53 presets in six groups (General Image, General Text, Krea-2,
H3-image, H3-video, LTX2-5). Presets are plain Markdown files you can edit or
add to without restarting ComfyUI.

No model is bundled and nothing is downloaded: the node talks to any
OpenAI-compatible server over HTTP. There are no extra Python dependencies.

## Install

ComfyUI Manager: search for **Gemma4 Describe**. Or with the CLI:

```bash
comfy node install gemma4-describe
```

Or by hand:

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Logos-Flux/comfyui-gemma4-describe
```

Restart ComfyUI. The nodes are in the `gemma4` category.

## Run a Gemma 4 model

You need a vision-capable Gemma 4 behind an OpenAI-compatible
`/v1/chat/completions` endpoint. The presets were written and tested with
Gemma 4 26B-A4B; the abliterated builds below follow instructions without
refusing ordinary captioning and prompt-writing requests.

| Your hardware | Model | Server |
|---|---|---|
| 16 to 24 GB GPU, or a Mac | [heretic-gemma-4-26B-A4B-it-GGUF](https://huggingface.co/logos-flux/heretic-gemma-4-26B-A4B-it-GGUF) (12 to 17 GB) | llama.cpp |
| NVIDIA Blackwell (RTX 50 series, DGX Spark) | [heretic-gemma-4-26B-A4B-it-NVFP4](https://huggingface.co/logos-flux/heretic-gemma-4-26B-A4B-it-NVFP4) (19 GB) | vLLM |
| 64 GB+ of GPU memory | [heretic-gemma-4-26B-A4B-it](https://huggingface.co/logos-flux/heretic-gemma-4-26B-A4B-it) (bf16, 49 GB) | vLLM |

The original [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it)
and other Gemma 4 sizes work too.

llama.cpp (pick the file that fits your card; the vision projector is fetched with it):

```bash
llama-server -hf logos-flux/heretic-gemma-4-26B-A4B-it-GGUF:Q4_K_M --jinja --port 8000
```

vLLM:

```bash
vllm serve logos-flux/heretic-gemma-4-26B-A4B-it-NVFP4 \
  --moe-backend cutlass --kv-cache-dtype fp8 --max-model-len 32768 \
  --limit-mm-per-prompt '{"image":10}' --reasoning-parser gemma4
```

Then set the node's `endpoint` to the server's `/v1` URL. The default is
`http://127.0.0.1:8000/v1`. If ComfyUI runs in Docker and the model runs on
the host, use `http://host.docker.internal:8000/v1`.

The diffusion model and Gemma share your GPU memory if they are on the same
card. Run Gemma on a second GPU or machine, or stop it before sampling.

## Nodes

### Gemma4 Describe

| Input | What it does |
|---|---|
| `family` | Filters the preset list to one group. Front-end only. |
| `preset` | The instruction to use. `custom` uses `custom_instruction` alone. |
| `custom_instruction` | The whole instruction for `custom`; for any other preset it is appended as an extra constraint. |
| `image` (optional) | Image to describe or edit. |
| `text` (optional) | The prompt to rewrite, or with an image, what you want the result to show. |
| `prefix`, `suffix` | Added verbatim around the result. Put LoRA trigger words here. |
| `max_tokens` | Reply length cap. Long-form presets raise it to their own minimum. |
| `temperature`, `seed` | Sampling. Changing the seed re-runs the node. |
| `max_image_side` | Images are downscaled to this before sending. |
| `max_images` | How many images of a batch to send, in order, as `<Picture 1>`, `<Picture 2>`, ... Default 1. |
| `endpoint`, `model` | Your server's `/v1` URL and model name. Leave `model` empty to use the first model the server lists. |
| `auto_start_service`, `service` | Only for the optional gateway, below. |

Each preset says what it needs. If a preset needs an image or text that is
missing, the node stops with a message saying which.

Simplest wiring: `Load Image` → `Gemma4 Describe` → the `text` input of
`CLIP Text Encode` (right-click the text widget and convert it to an input).
For text-only presets, type into `text` and leave `image` unconnected.

An example workflow with all three modes (image to text, text to text, image plus
request to edit instruction) is in
[`example_workflows/`](example_workflows/Gemma4_Describe_Example.json); it also
appears in ComfyUI's workflow templates under this pack's name.

### Gemma4 Service (start/stop)

Optional. Starts or stops the model through a
[Logos-Flux gateway](https://github.com/Logos-Flux/gateway), for people who
manage GPU services that way. Without a gateway you do not need this node.

## Presets

Each group has a README that says when to use each preset, with an example:

| Group | For | Guide |
|---|---|---|
| General Image i2t it2t | Describing an image: captions, tags, descriptions | [README](nodes/gemma4_describe/prompts/General%20Image%20i2t%20it2t/README.md) |
| General Text t2t | Rewriting a typed prompt, from light polish to full reinvention | [README](nodes/gemma4_describe/prompts/General%20Text%20t2t/README.md) |
| Krea-2 | Krea 2 prompts, edit instructions and LoRA captions | [README](nodes/gemma4_describe/prompts/Krea-2/README.md) |
| H3-image | MiniMax H3 Image prompts and reference edits | [README](nodes/gemma4_describe/prompts/H3-image/README.md) |
| H3-video | MiniMax H3 video prompts | [README](nodes/gemma4_describe/prompts/H3-video/README.md) |
| LTX2-5 | LTX-2.5 video prompts and control-workflow prompts | [README](nodes/gemma4_describe/prompts/LTX2-5/README.md) |

### Edit or add presets

Presets live in `nodes/gemma4_describe/prompts/`:

```
prompts/_system.md               shared system prompt, image presets
prompts/_system_text.md          shared system prompt, text presets
prompts/<Group>/_system.md       group system prompt (optional)
prompts/<Group>/<name>.md        preset "<Group> / <name>"
prompts/<Group>/README.md        notes for people, never compiled
```

Optional front matter on a preset:

```
---
input: text        # image (default) | text | any | both (image + text request)
min_tokens: 2000   # floor for the node's max_tokens
---
```

After editing, compile from `nodes/gemma4_describe/`:

```bash
python3 md2presets.py            # add/update
python3 md2presets.py --dry-run  # preview only
python3 md2presets.py --prune    # also delete presets whose .md is gone
```

Edits to a preset's text apply on the next run. A new or renamed preset needs
a browser refresh. Updating the pack replaces the shipped presets, so keep
your own in a new group folder.

The shared system prompts tell the model to state an age over 18 for any
person it describes. Edit `_system.md` and `_system_text.md` if that does not
suit your use.

## Settings by environment variable

Set these on the ComfyUI process to change the node defaults:

| Variable | Default | Meaning |
|---|---|---|
| `GEMMA4_VLM_ENDPOINT` | `http://127.0.0.1:8000/v1` | Default `endpoint` |
| `GEMMA4_VLM_MODEL` | empty (first model listed) | Default `model` |
| `GEMMA4_VLM_API_KEY` | empty | Sent as a bearer token to the model server |
| `GATEWAY_URL`, `GATEWAY_API_TOKEN` | empty | Optional Logos-Flux gateway |
| `GEMMA4_VLM_SERVICE`, `GEMMA4_COMFY_SERVICE` | empty | Gateway service names for the model and for ComfyUI |

## Limits

- The node sends images and text only. It cannot send video or audio, so the
  H3-video editing and audio presets work from your written description of
  the source.
- Preset quality depends on the model. The presets were tuned on Gemma 4
  26B-A4B; smaller models follow the long H3-video format less reliably.
- If the result comes back empty or cut off, raise `max_tokens`: a model with
  thinking enabled spends part of the budget before it answers.

## License

MIT. The presets are original instructions written for this pack; model names
(Gemma, Krea, MiniMax H3, LTX) belong to their owners and are used only to say
which model a preset targets.
