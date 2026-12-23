"""Describe Audio: what is said and what is heard in a clip, as timed text.

Whisper large-v3-turbo transcribes; AST (87M parameters, AudioSet's 527
labels) names the sounds and finds where anyone is speaking, so that Whisper is
not given the rain or silence it would invent lines for. Both run through the
transformers package ComfyUI already has.
"""
import os
from collections.abc import Mapping

import numpy as np
import torch

import comfy.model_management as mm
import folder_paths

from . import report

RATE = 16000
# models/<folder>: (Hugging Face repo, pinned revision).
WHISPER = ("stt/whisper-large-v3-turbo", "openai/whisper-large-v3-turbo",
           "41f01f3fe87f28c78e2fbf8b568835947dd65ed9")
AST = ("audio_tagging/ast-finetuned-audioset", "MIT/ast-finetuned-audioset-10-10-0.4593",
       "f826b80d28226b62986cc218e5cec390b1096902")


def model_path(spec):
    folder, repo, revision = spec
    path = os.path.join(folder_paths.models_dir, *folder.split("/"))
    if not os.path.isfile(os.path.join(path, "model.safetensors")):
        from huggingface_hub import snapshot_download
        print(f"[DescribeAudio] downloading {repo} to {path} (first use only)")
        snapshot_download(repo, revision=revision, local_dir=path,
                          allow_patterns=["*.json", "merges.txt", "model.safetensors"])
    return path


def _video_waveform(video):
    """Decode only the sound of a VIDEO; None when it has no audio track."""
    from comfy_api.latest import InputImpl
    if not isinstance(video, InputImpl.VideoFromFile):
        audio = video.get_components().audio
        return _audio_waveform(audio) if audio else None
    import av
    start, length = video.get_active_trim_window()
    with av.open(video.get_stream_source()) as container:
        if not container.streams.audio:
            return None
        resampler = av.AudioResampler(format="flt", layout="mono", rate=RATE)
        chunks = []
        for frame in container.decode(container.streams.audio[0]):
            chunks += [f.to_ndarray()[0] for f in resampler.resample(frame)]
        chunks += [f.to_ndarray()[0] for f in resampler.resample(None)]
    if not chunks:
        return None
    first = round(start * RATE)
    return np.concatenate(chunks)[first:first + round(length * RATE) if length else None]


def _audio_waveform(audio):
    import torchaudio
    wave = audio["waveform"][0].float().mean(dim=0)
    return torchaudio.functional.resample(wave, audio["sample_rate"], RATE).cpu().numpy()


def tag_sounds(wave, device):
    from transformers import ASTForAudioClassification, AutoFeatureExtractor
    path = model_path(AST)
    extractor = AutoFeatureExtractor.from_pretrained(path)
    model = ASTForAudioClassification.from_pretrained(path).to(device).eval()
    labels = model.config.id2label
    starts = report.window_starts(len(wave) / RATE)
    scores = []
    for i in range(0, len(starts), 16):
        mm.throw_exception_if_processing_interrupted()
        clips = [wave[round(t * RATE):round((t + report.WINDOW) * RATE)] for t in starts[i:i + 16]]
        inputs = extractor(clips, sampling_rate=RATE, return_tensors="pt").to(device)
        probs = model(**inputs).logits.sigmoid().float().cpu()
        # 0.02 keeps the lists short; both node thresholds start above it
        scores += [{labels[j]: float(p) for j, p in enumerate(row) if p >= 0.02} for row in probs]
    return scores


def transcribe(wave, spans, language, device):
    """[(start, end, text)] for the given stretches. Word timestamps would be
    finer but take 40 times longer and 5 GB instead of 2."""
    from transformers import WhisperForConditionalGeneration, WhisperProcessor, pipeline
    path = model_path(WHISPER)
    dtype = torch.float16 if device.type == "cuda" else torch.float32
    processor = WhisperProcessor.from_pretrained(path)
    # .to(dtype=...) and not a dtype keyword: transformers before 4.56 does not take one
    model = WhisperForConditionalGeneration.from_pretrained(path).to(device=device, dtype=dtype).eval()
    asr = pipeline("automatic-speech-recognition", model=model, tokenizer=processor.tokenizer,
                   feature_extractor=processor.feature_extractor, device=device)
    options = {"task": "transcribe"}
    if language.strip():
        options["language"] = language.strip()
    lines = []
    for first, last in spans:
        mm.throw_exception_if_processing_interrupted()
        result = asr({"raw": wave[round(first * RATE):round(last * RATE)], "sampling_rate": RATE},
                     return_timestamps=True, generate_kwargs=options)
        for chunk in result["chunks"]:
            start, end = chunk["timestamp"]
            if chunk["text"].strip():
                lines.append((first + (start or 0.0), min(last, first + end) if end else last,
                              chunk["text"].strip()))
    return lines


class DescribeAudio:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO,VIDEO", {"tooltip": "An AUDIO, or a VIDEO (Load Video) to use its "
                                                     "sound track."}),
                "language": ("STRING", {"default": "", "tooltip": "Two-letter code such as en. Empty "
                                                                  "detects it."}),
                "sound_threshold": ("FLOAT", {"default": 0.15, "min": 0.02, "max": 0.9, "step": 0.01,
                                              "tooltip": "How sure the tagger must be to list a "
                                                         "sound. Lower finds quieter sounds and "
                                                         "more wrong ones."}),
                "speech_threshold": ("FLOAT", {"default": 0.15, "min": 0.0, "max": 0.9, "step": 0.01,
                                               "tooltip": "Only parts where the tagger hears a voice "
                                                          "are transcribed, because Whisper invents "
                                                          "lines over noise. Lower it if whispered or "
                                                          "quiet lines go missing; 0 transcribes everything."}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("report", "dialogue", "sounds")
    FUNCTION = "describe"
    CATEGORY = "audio"
    DESCRIPTION = ("Timed dialogue and sound labels for a clip. Connect `report` to the `sound` "
                   "input of Gemma4 Describe. Downloads about 2 GB of models on first use.")

    def describe(self, audio, language, sound_threshold, speech_threshold):
        # VHS loaders pass AUDIO as a lazy Mapping, not a dict
        wave = _audio_waveform(audio) if isinstance(audio, Mapping) else _video_waveform(audio)
        if wave is None or len(wave) < RATE // 10:
            return ("The clip has no sound.", "", "")
        wave = np.ascontiguousarray(wave, dtype=np.float32)
        device = mm.get_torch_device()
        mm.free_memory(3 * 1024 ** 3, device)
        try:
            scores = tag_sounds(wave, device)
            spans = report.voice_spans(scores, len(wave) / RATE, speech_threshold)
            lines = transcribe(wave, spans, language, device) if spans else []
        finally:
            mm.soft_empty_cache()
        sounds = report.sound_spans(scores, len(wave) / RATE, sound_threshold)
        dialogue, heard, both = report.format_report(lines, sounds)
        return (both, dialogue, heard)


NODE_CLASS_MAPPINGS = {"DescribeAudio": DescribeAudio}
NODE_DISPLAY_NAME_MAPPINGS = {"DescribeAudio": "Describe Audio (dialogue + sounds)"}
