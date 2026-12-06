# Krea-2

Prompts and edit instructions written the way the Krea 2 models expect:
flowing natural-language sentences, no tags, no quality keywords.

## Writing prompts for generation

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| t2i prompt | text | You have an idea in words and want a Krea 2 text-to-image prompt. | "a lighthouse in a storm, oil painting" becomes a full 60 to 150 word prompt. |
| t2i layout | text | The image is a design with text in it, and wording and placement must be exact. | A poster with a headline, a date line and a logo position. |
| polish | text | Your Krea 2 prompt is already what you want and only needs tidying. Nothing is added or removed. | Fixing flow and consistency before a final render. |
| i2i detail prompt | image | You have an image and need a prompt that describes it, for image-to-image or detail enhancement. | The prompt for a Krea 2 img2img upscale or detail pass on that same image. |

## Writing edit instructions

These need the image and, in `text`, what you want changed.

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| general edit | image + text | You want to add, remove, replace or change something specific. | "remove the car on the left", grounded in what the image actually shows. |
| identity edit | image, text optional | You want the same person restaged: new outfit, setting, framing or light. | "put her in a rain-soaked street at night, waist up". With no text, the model picks a simple setting. |
| background replacement | image + text | The subject stays exactly as is and only the setting changes. | "move him to a beach at sunset", with the subject's light matched to the new place. |
| relighting | image + text | Only the lighting changes; subject, framing and composition stay. | "light it from a window on the right, late afternoon". |
| restyle | image + text | Only the medium or style changes; content and composition stay. | "make it a gouache illustration". |

## Captioning LoRA training data

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| subject lora caption | image | You are training a LoRA of a person, character or object. Captions mention what is notable and skip the obvious. | Captioning 30 photos of one character. |
| style lora caption | image | You are training a LoRA of a look. Captions name the content briefly and describe the style. | Captioning a set of illustrations by one artist's hand. |

For trigger words, put the token in the node's `prefix` box so it is added
verbatim to every caption. The presets never invent one.
