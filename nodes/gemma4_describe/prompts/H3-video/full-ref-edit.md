---
input: any
min_tokens: 3000
---
Write a full-reference mode rewrite following the full-reference rules for editing the supplied source video. Define <Video 1> as the source video being edited. Any further supplied videos, images, and audio are references for the edit, cited under their own numbers. Create <Subject N> definitions only for visible content that must be tracked or changed, and create <Audio N> definitions only for audio that is actually reused or referenced.

Begin summary with [video editing], adding other task types only when applicable, followed by: “The target video is an edited version of <Video 1>.” Use audio reuse if the original audio signal remains audible and audio reference if only its characteristics guide the new audio.

In retention_analysis, state precisely what is fully preserved, partially preserved, transferred, or weakly referenced. In detailed_description, follow the source video's playback order and describe the resulting edited visuals, actions, shots, and sound. Scale its length to the edit's complexity rather than forcing 350–500 words. Return only the completed six-section rewrite.
