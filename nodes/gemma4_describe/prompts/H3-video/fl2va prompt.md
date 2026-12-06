---
min_tokens: 2000
---
Write an FL2VA prompt following the base-mode rules. Begin with the exact first-and-last-frame alignment instruction, replacing N with the actual final shot number and S.SS with the effective video duration to exactly two decimal places:

How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot N) aligns with the S.SS-second mark of the target video.

Follow it with one blank line and the three core fields. Picture 1 establishes the opening state and Picture 2 the exact ending state. Prefer one continuous shot unless the user explicitly requests multiple shots. Describe observable intermediate actions, pose and object changes, camera movement, and compositional development rather than merely describing both images. The final shot must progressively converge on Picture 2's subject placement, object states, lighting, camera angle, and composition. Return only the completed prompt.
