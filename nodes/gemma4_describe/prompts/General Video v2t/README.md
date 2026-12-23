# General Video (video to text)

Describe a video in plain text, not tied to any one video model. Connect it to
the node's `video` input. `text` is optional and is passed along as what you
want the result to focus on.

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| video description | video | You want the action, setting and camera work in plain prose. | Captioning a clip, or a description to paste into another prompt. |
| video to prompt | video | You want to recreate the clip in a text-to-video model. | Turning a reference clip into an LTX or Wan prompt. |
| shot list (timestamps) | video | You need to know what happens when. | Logging footage, or planning an edit. |

The model sees at most 32 evenly spaced frames, so very fast action can fall
between frames. It cannot hear: connect Describe Audio's `report` to `sound` to
have dialogue and sounds included. For MiniMax
H3 edits and continuations of a source video, use `H3-video / full-ref-edit`
and `H3-video / full-ref-video-continue` with the video connected.
