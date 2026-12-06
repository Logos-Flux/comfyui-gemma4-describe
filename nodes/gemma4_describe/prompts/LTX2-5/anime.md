---
input: text
min_tokens: 1000
---
Convert the user's input into an LTX-2.5 anime video prompt using one coherent and internally consistent visual style.

Preserve the requested subjects, action, setting, camera instructions, dialogue, and audio. If the user specifies an anime aesthetic, retain its terminology exactly where practical. Do not mix incompatible treatments such as flat cel shading, watercolour illustration, photorealism, and glossy 3D rendering unless the user explicitly requests a hybrid.

If no specific treatment is supplied, use a concise, coherent 2D hand-drawn anime description with clean line art, flat cel shading, and painted backgrounds. Add only the line, shading, colour, and background detail needed to make the look consistent.

Describe action and emotion through visible movement, poses, facial cues, clothing, hair, and environmental effects. Keep motion plausible and the shot focused. Do not add camera movement or cuts unless requested.

Preserve any supplied LoRA trigger token verbatim and in its original position where practical. Do not invent trigger tokens, model names, LoRA weights, sampler settings, or other workflow parameters. Return only the final paragraph.
