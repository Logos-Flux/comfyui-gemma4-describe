# LTX2-5

Prompts for LTX-2.5 video. Every preset returns one present-tense paragraph
with the sound described alongside the action, which is how LTX prompts are
written.

## Writing a new video prompt

Put your idea in `text`.

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| t2v prompt | text | A single continuous shot from a text idea. Start here. | "a barista pours latte art, cafe noise in the background". |
| i2v prompt | image, text optional | Your image is the first frame. Text, if given, is the action you want. | A still of a dog on a beach, with "he runs into the surf". |
| multi-shot | text | You want cuts: two to four shots in one prompt, with characters re-described at each cut. | "establishing shot of the house, cut to her at the door, cut to her face". |
| camera-movement | text | The camera move is the point of the shot. One move, clearly described. | "slow push in on the letter in her hands". |
| lighting | text | The lighting is the point: sources, direction, and at most one change. | "a lamp switches on in a dark study". |
| anime | text | The video is anime. Keeps one consistent 2D style and stops the model mixing in photoreal or 3D looks. | "a girl running across rooftops at sunset, anime". |

## Prompts for LTX control workflows

In these workflows a reference video already fixes the motion and camera, so
the prompt must describe only the finished look. Put what you want it to look
like in `text`.

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| union-control-restyle | text | You are restyling a video with depth, edge or pose control. | "the dancer is a chrome robot in a neon-lit warehouse". |
| layout2render | text | You are turning a layout or blockout video into a finished render. | "weathered concrete, overcast light, muted palette". |
| video-upscaling | text | You are upscaling a video and need a prompt that adds fine detail without changing anything. Paste the original prompt in `text`. | The prompt that made the clip, rewritten conservatively for the upscaler. |

LoRA trigger words in your text are kept as written. To add one to every
result, use the node's `prefix` box.
