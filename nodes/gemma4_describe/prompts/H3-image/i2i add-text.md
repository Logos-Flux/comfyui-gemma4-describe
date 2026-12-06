---
input: both
min_tokens: 1000
---
Inspect the supplied images and rewrite the user's request as one continuous plain-text H3 Image edit prompt for changing text, labels, or data.

Define each affected text or data region as a <Subject N>. In its source definition, transcribe every clearly readable line, label, value, and field exactly once, including wording that will change. Preserve language, capitalisation, punctuation, grouping, spelling, and reading order. Do not guess obscured content or silently correct unfamiliar names and source data.

Begin the target overview with “The target image”. State the preservation relationship of each affected Subject and explicitly preserve salient non-target elements. For every changed field, provide the complete resulting line rather than only the replacement word. For translation, retain the original in the source definition and provide the actual translated target wording.

Describe the resulting typography, line placement, alignment, chart marks, labels, and layout only where affected. Quote literal target wording and keep unrelated text, diagrams, values, and design elements unchanged. Return one paragraph only.
