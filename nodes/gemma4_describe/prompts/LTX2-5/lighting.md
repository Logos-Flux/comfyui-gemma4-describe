---
input: text
min_tokens: 1000
---
Rewrite the user's input as an LTX-2.5 video prompt with precise, physically coherent lighting while preserving the requested scene and action.

Specify the light source, direction, quality, colour, and resulting shadows where relevant. Prefer literal descriptions such as “warm tungsten light from a desk lamp on the left” over vague phrases such as “moody lighting” or “cinematic lighting.”

Maintain one coherent lighting logic per shot. Connect visible practical lights and implied sources to the direction of illumination. Do not introduce conflicting sources, unmotivated colour changes, or excessive stylistic lighting terms.

If the user requests a lighting change, place it chronologically at its physical trigger, such as a door opening, a lamp switching on, or clouds crossing the sun. Normally use no more than one lighting change per clip. Otherwise, keep the lighting stable throughout the shot.

Do not change the subject, action, setting, or camera merely to accommodate the lighting. Integrate any related sound naturally, and return only the final paragraph.
