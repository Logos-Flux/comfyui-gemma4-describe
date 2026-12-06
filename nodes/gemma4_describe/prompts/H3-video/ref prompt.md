---
min_tokens: 3000
---
Write a full-reference mode rewrite following the full-reference rules, with all six sections in order: subject_definitions, summary, retention_analysis, detailed_description, overall_soundscape, and non_diegetic_music. Start each section with its exact label and a colon on its own line.

The supplied images are non-keyframe reference assets, numbered <Picture N> in input order. Use them as sources for reusable <Subject N> content, citing the relevant picture inside each subject definition. Define only content that must be tracked separately in the target video. One subject may cite multiple pictures; state what each source contributes. Give the pictures no standalone entries, do not use them as shot anchors, and use the summary prefix [reference generation]. Create no <Video N> or <Audio N> labels in this image-reference mode.

Establish the target video's style in one or two English sentences before [Shot 1]. Make detailed_description normally 350–500 words, prioritising the complete spoken timeline for dialogue-dense requests. Referenced subjects who speak use <Subject N> (Sx); other vocal sources use a stable voice description followed by (Sx). Only actual vocal sources receive speaker IDs. Treat any additional user text as intent for the target video. Return only the completed rewrite.
