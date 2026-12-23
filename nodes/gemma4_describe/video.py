"""Turn a VIDEO or an IMAGE batch into one small MP4 data URL for Gemma-4.

vLLM decodes at most 32 frames per video and its encoder cache rejects more,
so frames are sampled here: evenly spaced, always including the first and the
last one. The MP4's frame rate is set so each frame keeps its real timestamp,
which is what Gemma uses to say when something happens. Audio is not sent; the
model has no audio input.
"""
import base64
import io
from fractions import Fraction

import av
import numpy as np
from PIL import Image

MAX_FRAMES = 32
MAX_SIDE = 768  # Gemma spends ~70 tokens per video frame, so more pixels add nothing


def sample_times(duration, fps, count):
    """`count` evenly spaced times from the first to the last frame."""
    total = max(1, round(duration * fps))
    count = max(1, min(int(count), MAX_FRAMES, total))
    last = (total - 1) / fps
    return [last * i / (count - 1) for i in range(count)] if count > 1 else [0.0]


def _batch_frames(images, fps, count):
    times = sample_times(len(images) / fps, fps, count)
    frames = []
    for t in times:
        arr = images[min(len(images) - 1, round(t * fps))].detach().cpu().numpy()
        frames.append(Image.fromarray(np.clip(arr[..., :3] * 255.0, 0, 255).astype(np.uint8)))
    return frames, times, len(images) / fps


def _file_frames(video, count):
    """Stream the file and keep only the sampled frames (a decoded clip can be many GB)."""
    fps, duration = float(video.get_frame_rate()), float(video.get_duration())
    start = video.get_active_trim_window()[0]
    times = sample_times(duration, fps, count)
    frames, previous = [], None
    with av.open(video.get_stream_source()) as container:
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"
        offset = float((stream.start_time or 0) * stream.time_base) + start
        if start > 0:
            container.seek(int(offset / stream.time_base), stream=stream)
        for frame in container.decode(stream):
            t = frame.time - offset
            if t < -0.5 / fps:
                continue
            previous = frame
            while len(frames) < len(times) and t >= times[len(frames)] - 0.5 / fps:
                frames.append(_to_pil(frame))
            if len(frames) == len(times):
                break
    if previous is None:
        raise RuntimeError("the connected video has no readable frames")
    while len(frames) < len(times):  # container duration slightly longer than the stream
        frames.append(_to_pil(previous))
    return frames, times, duration


def _to_pil(frame):
    image = frame.to_image()
    return image.rotate(frame.rotation, expand=True) if frame.rotation else image


def sample_video(video, fps=24.0, count=24):
    """VIDEO or IMAGE batch -> (PIL frames, their times in seconds, duration)."""
    if hasattr(video, "shape"):
        return _batch_frames(video, float(fps), count)
    from comfy_api.latest import InputImpl
    if isinstance(video, InputImpl.VideoFromFile):
        with av.open(video.get_stream_source()) as container:
            stream = container.streams.video[0]
            uncropped = video.get_dimensions() == (stream.width, stream.height)
        if uncropped:
            return _file_frames(video, count)
    parts = video.get_components()
    return _batch_frames(parts.images, float(parts.frame_rate), count)


def encode_data_url(frames, times, max_side=MAX_SIDE):
    side = min(max_side or MAX_SIDE, MAX_SIDE)
    w, h = frames[0].size
    scale = min(1.0, side / max(w, h))
    size = tuple(max(2, round(v * scale / 2) * 2) for v in (w, h))
    # never 0: a few frames spread over hours would otherwise round down to it
    rate = (Fraction((len(times) - 1) / times[-1]).limit_denominator(1000) or Fraction(1, 1000)
            if len(times) > 1 else 1)
    buf = io.BytesIO()
    with av.open(buf, "w", format="mp4") as out:
        stream = out.add_stream("libx264", rate=rate)
        stream.width, stream.height = size
        stream.pix_fmt = "yuv420p"
        stream.options = {"crf": "18"}
        for image in frames:
            image = image.convert("RGB").resize(size, Image.LANCZOS)
            out.mux(stream.encode(av.VideoFrame.from_image(image)))
        out.mux(stream.encode())
    return "data:video/mp4;base64," + base64.b64encode(buf.getvalue()).decode()
