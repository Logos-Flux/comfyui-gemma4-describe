# Gemma4 Describe for ComfyUI

Turn an image, a video, a typed prompt, or a mix of them into a prompt for your
image or video model, using a Gemma 4 model you run yourself. The output is a STRING that
plugs into CLIPTextEncode or any other prompt input.

- **Describe an image**: caption, tags, detailed description, LoRA training captions.
- **Describe a video**: description, shot list with times, or a prompt that
  recreates the clip.
- **Enhance a prompt**: rewrite a short idea into a full prompt, in the style a
  specific model expects.
- **Write edit instructions**: image plus "what I want changed" in, a precise
  edit instruction out.
- **Write reference prompts**: up to 9 images, 3 videos with their soundtracks and 3 audio clips in,
  one MiniMax H3 reference prompt out, with the labels the video model expects.

It ships 56 presets in seven groups (General Image, General Video, General
Text, Krea-2, H3-image, H3-video, LTX2-5). Presets are plain Markdown files you can edit or
add to without restarting ComfyUI.

No Gemma model is bundled: the node talks to any OpenAI-compatible server over
HTTP. There are no extra Python dependencies. Only the audio inputs download
anything: about 2 GB of speech and sound models, the first time audio is
connected (see Describe Audio below).

Write-up with sample outputs:
[Gemma4 Describe: Prompts From Images, Video and Audio](https://voltagelabs.net/studio/gemma4-describe/).
For the reference-prompt workflow, see
[Writing MiniMax H3 Reference Prompts With a Local Gemma](https://voltagelabs.net/studio/h3-reference-prompts/).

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

The video and audio inputs need ComfyUI v0.23.0 or newer. Restart ComfyUI. The nodes are in the `gemma4` category; Describe Audio is under `audio`.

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
  --limit-mm-per-prompt '{"image":10,"video":1}' --reasoning-parser gemma4
```

The `"video":1` part is what lets the server accept a video. Without it, or on
a server with no video input, everything except the `video` sockets still works.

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
| `image_2` to `image_9` (optional) | More images, sent after `image` in socket order. |
| `video` (optional) | Video to describe or use as a reference: a VIDEO from Load Video, or an IMAGE batch of frames. Works with every preset except text ones. |
| `video_2`, `video_3` (optional) | More videos. With two or three connected, each is first described by a request of its own. |
| `video_frames`, `video_fps` | How many evenly spaced frames of a video to send (up to 32), and the frame rate of an IMAGE batch on `video`. |
| `video_audio_1` to `_3` (optional) | Soundtrack of the same-numbered video. Transcribed and its sounds listed, because Gemma cannot hear. |
| `audio_1` to `audio_3` (optional) | Separate audio clips, handled the same way. |
| `sound` (optional) | A ready-made sound report: connect `report` from Describe Audio. |
| `duration` | Length in seconds of the video the prompt is for, so a video preset plans the whole clip. 0 leaves it to the preset. |
| `text` (optional) | The prompt to rewrite, or with an image, what you want the result to show. |
| `prefix`, `suffix` | Added verbatim around the result. Put LoRA trigger words here. |
| `max_tokens` | Reply length cap. Long-form presets raise it to their own minimum. |
| `temperature`, `seed` | Sampling. Changing the seed re-runs the node. |
| `max_image_side` | Images are downscaled to this before sending. |
| `max_images` | How many images of a batch to send, in order, as `<Picture 1>`, `<Picture 2>`, ... Default 1. |
| `endpoint`, `model` | Your server's `/v1` URL and model name. Leave `model` empty to use the first model the server lists. |
| `auto_start_service`, `service` | Only for the optional gateway, below. |

Each preset says what it needs. If a preset needs an image, a video or text
that is missing, the node stops with a message saying which.

The image, video and audio sockets match MiniMax H3 Reference to Video, so the
same references can feed both nodes and the labels agree: images are
`<Picture N>`, videos `<Video N>`, and audio `<Audio N>` with video soundtracks
numbered first. The [H3-video guide](nodes/gemma4_describe/prompts/H3-video/README.md)
has the table.

Simplest wiring: `Load Image` → `Gemma4 Describe` → the `text` input of
`CLIP Text Encode` (right-click the text widget and convert it to an input).
For text-only presets, type into `text` and leave `image` unconnected.

An example workflow with all three modes (image to text, text to text, image plus
request to edit instruction) is in
[`example_workflows/`](example_workflows/Gemma4_Describe_Example.json); it also
appears in ComfyUI's workflow templates under this pack's name.

### Describe Audio

Writes down what is said and heard in an AUDIO or a VIDEO, with times:
`report` (both parts), `dialogue` and `sounds`. Connect `report` to the `sound`
input of Gemma4 Describe to have dialogue and sounds included in the prompt.
It uses Whisper large-v3-turbo and an AudioSet sound tagger, which download to
ComfyUI's `models` folder on first use (about 2 GB) and run on your own
machine. Details: [nodes/describe_audio/README.md](nodes/describe_audio/README.md).

### Gemma4 Service (start/stop)

Optional. Starts or stops the model through a
[Logos-Flux gateway](https://github.com/Logos-Flux/gateway), for people who
manage GPU services that way. Without a gateway you do not need this node.

## Presets

Each group has a README that says when to use each preset, with an example:

| Group | For | Guide |
|---|---|---|
| General Image i2t it2t | Describing an image: captions, tags, descriptions | [README](nodes/gemma4_describe/prompts/General%20Image%20i2t%20it2t/README.md) |
| General Video v2t | Describing a video: description, shot list, recreate prompt | [README](nodes/gemma4_describe/prompts/General%20Video%20v2t/README.md) |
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
input: text        # image (default) | video | text | any | both (image + text request)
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

- Gemma sees at most 32 evenly spaced frames of a video, so very fast action
  can fall between frames. The server takes one video per request; two or
  three are each described first and the prompt is written from those
  descriptions.
- Gemma cannot hear. Audio is turned into a timed list of words and sound
  labels, so the prompt knows what is said and what happens, but not how a
  voice or the music sounds. Say that in `text` when it matters.
- Video input needs a server that accepts it (vLLM with a video limit, above).
- Preset quality depends on the model. The presets were tuned on Gemma 4
  26B-A4B; smaller models follow the long H3-video format less reliably.
- If the result comes back empty or cut off, raise `max_tokens`: a model with
  thinking enabled spends part of the budget before it answers.

## License

MIT. The presets are original instructions written for this pack; model names
(Gemma, Krea, MiniMax H3, LTX) belong to their owners and are used only to say
which model a preset targets.
