# Describe Audio

**Describe Audio** (`DescribeAudio`) writes down what is said and heard in a
clip, with times:

```
Dialogue:
[0.0-10.4s] "And so, my fellow Americans, ask not ..."

Sounds:
[0.0-17.0s] rain
[12.0-15.0s] dog
```

## Use

Connect an AUDIO, or a VIDEO from Load Video, to `audio`. Outputs: `report`
(both parts), `dialogue`, `sounds`. To give Gemma ears, connect `report` to the
`sound` input of Gemma4 Describe, and the same clip to its `video`. The audio
sockets of Gemma4 Describe (`video_audio_1`, `audio_1`, ...) run the same
analysis themselves, so this node is only needed for `sound` or on its own.

| Input | Meaning |
|---|---|
| `language` | Two-letter code; empty detects it. |
| `sound_threshold` | Lower lists quieter sounds, and more wrong ones. |
| `speech_threshold` | Only parts where a voice is heard are transcribed. Lower it if whispers go missing; 0 transcribes everything. |

## How it works

- **Whisper large-v3-turbo** (MIT, 1.6 GB, `models/stt/`) transcribes, one
  timed line per phrase.
- **AST** (BSD-3, 0.35 GB, `models/audio_tagging/`) scores AudioSet's 527 sound
  labels over 2-second windows, one second apart.
- Whisper invents lines over noise and silence, so it only gets the parts where
  AST hears a voice. `report.py` finds those, merges labels for the same sound,
  ignores weak hits that only one window hears, and joins windows into spans.

Both download from Hugging Face on first use, into ComfyUI's `models` folder,
and are released from memory after each run. They run on the same device as
ComfyUI and need transformers, torchaudio and huggingface_hub, which ComfyUI
already installs.

## Limits

For a video that may have no sound track, use Load Video's VIDEO output. A VHS
loader stops with "VHS failed to extract audio" when its `audio` output is
connected and the file has no sound.

Sounds are labels, not descriptions, and their times are good to about a second.
It does not say who is speaking or how. A short sound under louder ones may get
only a general label ("animal") or be missed.
