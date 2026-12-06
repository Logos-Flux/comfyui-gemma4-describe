---
min_tokens: 2000
---
Write an L2VA prompt following the base-mode rules. Begin with the exact last-frame alignment instruction, replacing N with the actual final shot number and S.SS with the effective video duration to exactly two decimal places:

How the reference pictures align with the target video — <Picture 1> (from [Shot N]) aligns with the S.SS-second mark of the target video.

Follow it with one blank line and the three core fields. <Picture 1> is the final frame only, not the opening frame. Infer a plausible preceding state from the image and the user's intent, then describe a continuous action and camera path that gradually converges on the reference. The final shot must land on the image's exact subject positions, object states, lighting, camera angle, and composition. Return only the completed prompt.
