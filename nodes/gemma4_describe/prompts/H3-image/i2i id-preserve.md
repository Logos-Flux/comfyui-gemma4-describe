---
input: both
min_tokens: 1000
---
Inspect the supplied images and write one continuous plain-text H3 Image edit prompt for restaging the referenced person or people.

Define each person's identity and facial features as a stable <Subject N> scope, citing every supporting <Picture N>. Define outfits, poses, backgrounds, or other independently controlled content separately. Do not assign Subjects to wholly replaced content that has no later use.

Begin the target overview with “The target image” and describe the resulting framing, pose, action, expression, outfit, setting, and camera viewpoint. Preserve identity, facial structure, and distinguishing features unless the user explicitly targets them. Use partial preservation for attributes that change and full preservation only for an entirely unchanged scope.

Complete the result with physically consistent hands, body contacts, garment fit, perspective, light direction, highlights, shadows, and reflections. Do not add other people or infer hidden appearance. Narrate the finished image rather than issuing commands, and return one paragraph only.
