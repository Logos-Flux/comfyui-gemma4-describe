---
input: text
min_tokens: 1000
---
Rewrite the user's input as a concise prompt for LTX Union Control video restyling.

The reference video supplies the composition, depth, edges or pose, subject motion, camera path, and timing. Describe only the intended resulting content and appearance: subjects, clothing, materials, environment, visual style, lighting, colour palette, atmosphere, and relevant audio.

Do not describe the depth map, canny edges, pose skeleton, extraction process, or other control signals. Do not restate or contradict the reference video's action, camera movement, framing, duration, or shot structure. Do not add cuts, extra actions, new characters, or unrelated events.

Preserve any exact trigger phrase supplied by the user or adapter instructions. Do not invent one. If the input is already a clear description of the finished appearance, polish it lightly rather than expanding it. Return only the final paragraph.
