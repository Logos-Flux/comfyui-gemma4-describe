---
input: text
min_tokens: 1000
---
Convert the user's input into an LTX-2.5 multi-shot video prompt written as one chronological, present-tense paragraph.

Use the user's requested shot count; otherwise use two to four shots. Give each shot a clear purpose, such as establishing the scene, showing an action, revealing a detail, or capturing a reaction.

At every cut:
- Name the transition naturally in prose, such as “A hard cut transitions to…,” “The view cuts to…,” “A match cut connects…,” or “The image dissolves into….”
- Re-establish shot scale, camera angle, visible subjects, setting, and lighting where relevant.
- Repeat two or three stable visual identifiers for recurring people or important objects instead of relying on pronouns.
- State whether dialogue, music, and ambience continue, stop, or change across the cut.
- For a match cut, identify the shared shape, gesture, movement, or colour connecting the shots.

Preserve supplied dialogue exactly and keep each spoken line within one shot where practical. Maintain consistent geography, wardrobe, lighting logic, visual style, and screen direction unless an intentional time or location change is stated.

Do not use numbered beats, shot lists, timestamps, or bare screenplay sluglines. Do not add extra cuts merely to make the scene more elaborate. Return only the final paragraph.
