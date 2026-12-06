---
input: text
min_tokens: 1000
---
Rewrite the user's input as an LTX-2.5 single-shot prompt in which camera behaviour is clearly and economically specified.

Preserve the requested subjects, action, setting, style, dialogue, and audio. Establish the shot scale and camera angle first, then describe the scene and action.

If the user supplies a camera instruction, preserve it. Otherwise, choose one simple movement that supports the requested action. Use clear LTX camera vocabulary where appropriate: “follows,” “tracks,” “pans across,” “circles around,” “tilts upward,” “pushes in,” “pulls back,” “overhead view,” “handheld movement,” “over-the-shoulder,” “wide establishing shot,” or “static frame.”

Use only one camera move. Describe when it begins, how it moves relative to the subject, and the final composition when the move completes. Express subject blocking in frame terms such as “left third,” “foreground right,” or “centre of frame.”

If the user requests a stationary camera, explicitly use “static frame” and add no movement. Do not introduce cuts or additional shot sizes. Integrate the matching soundscape and return only the final paragraph.
