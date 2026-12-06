# General Image (image to text)

Describe an image in plain text. These presets are not tied to any one image or
video model: use them for captions, tags, or a description you will paste into
another prompt. Connect an image; the `text` box is optional and, when filled,
is passed along as what you want the result to focus on.

| Preset | Needs | Use it when | Example |
|---|---|---|---|
| short caption | image | You want one sentence, 20 words at most. | Alt text, a file-naming caption, a quick label for a contact sheet. |
| tags | image | The downstream model or tool wants comma-separated tags, not prose. | Tagging a dataset for a tag-trained model, or filling a search index. |
| detailed description | image | You want one solid paragraph (5 to 8 sentences) covering subject, setting, light and framing. | A general-purpose prompt to recreate a reference photo in another model. |
| ultra detailed description | image | The paragraph above is not enough and you need materials, textures and lighting broken down (180 to 320 words). | Feeding a model that rewards long prompts, or documenting a product shot. |
| cinematic description | image | You want the image read as a film still: shot type, lens feel, lighting design, mood. | Turning a still into the opening description for a video prompt. |
| detailed analysis | image | You want labelled sections (Subject, People, Environment, Lighting, Camera/Composition, Color/Texture) instead of a paragraph. | Reviewing a batch of images, or picking one aspect to reuse elsewhere. |
| subject only | image | You need the main subject described and the background ignored. | Moving a character into a new scene: describe the person here, write the new setting yourself. |
| background only | image | You need the setting described and the subject ignored. | Reusing a location with a different subject. |
| interior background (exhaustive) | image | You need a room documented category by category: walls, windows, doors, flooring, furniture, fixtures, light. | Keeping a room consistent across many generations of the same set. |
| style and medium | image | You only want the look: medium, rendering character, colour grade, era. | Borrowing the style of one image for a prompt about something else. |
| refine (text) | text | You have a prompt, not an image, and want it tightened to 120 to 200 words without changing the idea. It sits in this group but ignores a connected image. | Cleaning up a rambling prompt before sending it on. |

All of these describe only what is visible and avoid guessing. If you want the
model to invent or embellish, use the General Text presets on the result.
