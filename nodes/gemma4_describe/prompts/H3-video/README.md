# H3-video

Prompts for the MiniMax H3 video model, which generates video with audio. The
output is long and structured (shots, cut times, speaker IDs, soundscape,
music), so these presets raise `max_tokens` to at least 2000 or 3000 by
themselves.

## Which preset

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| t2v prompt | text | You have only a text idea. | "two friends argue about directions in a car, then laugh". |
| i2va prompt | image, text optional | Your image is the first frame and the video continues from it. | A portrait that should turn, smile and speak. With no text, the model picks a short natural continuation. |
| l2va | image, text optional | Your image is the last frame and the video should arrive at it. | A finished plated dish: the video shows the plating and ends on your image. |
| fl2va prompt | 2 images, text optional | You have both the first and the last frame. Send them as a batch of two, first frame first, and set `max_images` to 2. | A room in daylight and the same room at night: the video moves from one to the other. |
| ref prompt | 1 or more images or videos, audio and text optional | Your images, videos and audio are references for people, objects, places, motion or sound, not frames of the video. | A character sheet and a location photo, used in a new scene described in `text`. |
| full-ref-edit | video and text (image optional) | You are editing an existing video. | "replace the red car with a blue one, keep the original audio". |
| full-ref-video-continue | video and text (image optional) | You are extending an existing video. | "continue: she opens the door and walks out into the snow". |
| audio-ref | audio or text (image and video optional) | A supplied audio clip drives the result: a voice to copy, music to follow, or audio to reuse. | "use the voice from the clip for the narrator". |

## What this node can and cannot send

The node has the same reference sockets as MiniMax H3 Reference to Video: 9
images, 3 videos, a soundtrack for each video and 3 separate audio clips.
Connect the same things to the same-numbered sockets on both nodes and the
labels in the prompt match what the video model receives:

| H3 Reference to Video | Gemma4 Describe | Label |
|---|---|---|
| `ref_image_1` to `ref_image_9` | `image`, `image_2` to `image_9` | `<Picture N>`, counting connected sockets in order. A batch on `image` with `max_images` above 1 takes that many numbers first. |
| `ref_video_1` to `ref_video_3` | `video`, `video_2`, `video_3` | `<Video N>` |
| `ref_video_audio_1` to `_3` | `video_audio_1` to `_3` | `<Audio N>`, one per video that has one, in video order |
| `ref_audio_1` to `ref_audio_3` | `audio_1` to `audio_3` | `<Audio N>`, continuing after the soundtracks |

Gemma sees the images and a single video directly. With two or three videos
each one is first described by a request of its own, and the prompt is written
from those descriptions. Gemma cannot hear: every audio socket is transcribed
and its sounds listed (what Describe Audio does), so it knows the words and
sound events but not how a voice or the music sounds. Say that in `text` when
it matters ("a deep, slow male voice").

For `full-ref-edit` and `full-ref-video-continue`, connect the source clip to
`video`; it is `<Video 1>` and you only write the change in `text`. Without a
video they still run from a description in `text`.

## Tips

- Dialogue you write in `text` is kept word for word.
- Say how long the video should be if it matters; with only an image and no
  duration the model plans about 5 to 8 seconds.
- For the image that starts an H3 video, `H3-image / t2i video-keyframe`
  writes a matching still prompt.
