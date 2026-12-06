# General Text (text to text)

Rewrite a prompt you typed into a better prompt. No image is needed, and a
connected image is ignored. Put your prompt in the `text` box. These are not
tied to one model; for a model-specific rewrite use the Krea-2, H3 or LTX groups.

The presets differ mainly in how far they move from what you wrote:

| Preset | Changes your idea? | Use it when | Example |
|---|---|---|---|
| refine (text) | No, tightens it | Your prompt is long or rambling and you want it clear and concise (120 to 200 words) without changing the idea. | Cleaning up a prompt before sending it on. |
| enhance (text) | No, adds detail | Your prompt is short and you want a full cinematic photography prompt (150 to 300 words). | "a fisherman at dawn" becomes a complete scene with light, lens and composition. |
| detailed visual (text) | No, adds detail | You want concrete visual specifics: materials, textures, foreground and background, colour. Less camera talk than `enhance`. | A product or environment prompt where surfaces matter more than lens choice. |
| technical specs (text) | No, adds camera data | You want photographic parameters spelled out: focal length, aperture, angle, light direction, colour temperature. | Matching a look across a series of shots. |
| artistic style (text) | No, adds style | You want explicit style references and mood woven in (cinematic, fashion, fine art). | Giving a plain subject a deliberate art direction. |
| creative rewrite (text) | A little | You want the same scenario with one or two inventive touches. | "a cat on a windowsill" stays a cat on a windowsill, in a more interesting version. |
| highly creative rewrite (text) | A lot | You want a new concept that only keeps the core of the seed. Output is short (40 to 90 words). | Generating varied ideas from one caption, with a different seed each run. |

Raise `temperature` (around 0.7 to 1.0) and change `seed` when you want
different results from the two creative presets; keep it low for the others.
