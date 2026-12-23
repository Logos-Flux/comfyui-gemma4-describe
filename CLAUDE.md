# comfyui-gemma4-describe: agent notes

Public ComfyUI node pack (GitHub `Logos-Flux/comfyui-gemma4-describe`, Comfy
Registry id `gemma4-describe`, publisher `logos-flux`). Usage is in README.md,
release steps in docs/RELEASING.md. The traps:

- **Never insert an input before existing ones.** Saved workflows store widget
  values by position; new inputs go at the END of `optional`. The `family`
  dropdown is front-end only (`serialize=false`), so it does not shift positions.
- **Renaming a preset, a group or a node class breaks saved workflows.** Add the
  old preset name to `LEGACY_PRESETS` in `nodes/gemma4_describe/presets.py`.
- **Presets are generated.** Edit `prompts/**/*.md`, run `md2presets.py`, commit
  both; a test fails when `presets.json` does not match. `README.md` files and
  `prompts/old/` are never compiled.
- **Ship only original preset text.** Do not paste a model vendor's prompt guide
  or system prompt into `prompts/`; write the rules in our own words.
- Defaults are generic on purpose (endpoint `127.0.0.1:8000/v1`, empty model =
  first one the server lists, gateway off unless `GATEWAY_URL` is set).
- Tests: `python3 -m pytest tests -q` (no ComfyUI needed). The test file lists
  every preset by input kind and fails when a new `.md` is not in a list.
- Real run: the pack imports ComfyUI modules (`comfy`, `folder_paths`) through
  Describe Audio, so run it against a ComfyUI checkout: put the ComfyUI folder
  and the pack's parent folder on `sys.path`, import the pack
  and call `Gemma4Describe().describe(...)` with a torch image of shape
  (B,H,W,C). `presets.py` and `report.py` alone need no ComfyUI.
- **`describe()` takes the extra sockets as `**more`** (`image_2`..`image_9`,
  `video_2`, `video_3`, `video_audio_N`, `audio_N`). They are sockets, not
  widgets, so adding one does not shift saved widget values; a new widget still
  goes last.
- **One video per request.** vLLM accepts a single video and at most 32 frames
  of it; `video.py` samples the frames and sets the MP4 frame rate so the
  timestamps Gemma reads are the real ones. Two or three videos are each
  described by their own request first.
- **Describe Audio is bundled** (`nodes/describe_audio`, class `DescribeAudio`)
  because the audio sockets call it. It downloads Whisper and AST from Hugging
  Face on first use; keep the revisions pinned.
