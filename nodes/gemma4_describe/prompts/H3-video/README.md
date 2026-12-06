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
| ref prompt | 1 or more images, text optional | Your images are references for people, objects or places, not frames of the video. Raise `max_images` for more than one. | A character sheet and a location photo, used in a new scene described in `text`. |
| full-ref-edit | text (image optional) | You are editing an existing video. | "replace the red car with a blue one, keep the original audio". |
| full-ref-video-continue | text (image optional) | You are extending an existing video. | "continue: she opens the door and walks out into the snow". |
| audio-ref | text (image optional) | A supplied audio clip drives the result: a voice to copy, music to follow, or audio to reuse. | "use the voice from the clip for the narrator". |

## What this node can and cannot send

The node sends images and text to Gemma. It does not send video or audio. For
`full-ref-edit`, `full-ref-video-continue` and `audio-ref`, describe the source
video or audio in `text` (what it shows, how long it is, what is said), and
optionally connect a frame or two. Gemma writes the prompt from your
description, so it cannot transcribe dialogue it has not been given.

## Tips

- Dialogue you write in `text` is kept word for word.
- Say how long the video should be if it matters; with only an image and no
  duration the model plans about 5 to 8 seconds.
- For the image that starts an H3 video, `H3-image / t2i video-keyframe`
  writes a matching still prompt.
