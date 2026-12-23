---
input: any
min_tokens: 3000
---
Write a full-reference mode rewrite following the full-reference rules using the supplied audio according to the user's intent. Define each supplied audio asset as <Audio N>, with the number given in the task message, and state whether its signal is copied or only its timbre, rhythm, music style, dialogue content, sound texture, beat, or continuity is referenced.

Use audio reuse for copied audio and audio reference for newly generated audio guided by the source. When a voice reference maps to a target speaker, reuse that speaker's global (Sx) ID in the audio definition. Do not carry over source dialogue when only voice timbre or delivery is referenced. Describe copied or referenced ambience and effects in overall_soundscape, and audience-only music in non_diegetic_music. Supplied images and videos keep their <Picture N> and <Video N> numbers and are cited as sources of <Subject N> content. Return only the completed rewrite.
