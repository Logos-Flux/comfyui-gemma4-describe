# H3-image

Prompts for MiniMax H3 Image. Every preset returns one plain-text paragraph in
the structure that model expects, including `<Picture N>` and `<Subject N>`
labels when reference images are involved.

## Text to image

Put your request in `text`. No image is needed.

| Preset | Use it when | Example |
|---|---|---|
| t2i-h3-general | Any ordinary image request. Start here. | "a ceramic teapot shaped like an owl on a wooden shelf". |
| t2i cinematic-photography | You want a photograph or film still with camera position, focus and light worked out. | "a detective under a streetlight in the rain". |
| t2i video-keyframe | The image will be the first frame of an H3 video. The prompt describes only the opening state and leaves room for the motion to come. | The start frame for "a cyclist rides off down the road". |
| t2i design-layout | The result is a designed artifact where layout and exact wording matter: poster, interface, infographic, dashboard, diagram, card. | "a pricing page with three tiers", with every label and number written out. |

## Editing with reference images

Connect the image or images and put the change you want in `text`. For more
than one image, connect them to `image`, `image_2`, ... `image_9` (or send a
batch to `image` and raise `max_images`); they become `<Picture 1>`,
`<Picture 2>`, and so on, in that order.

| Preset | Use it when | Example |
|---|---|---|
| i2i single-image-edit | One image, one edit of any kind. Start here for edits. | "remove the lamp and make the wall green". |
| i2i id-preserve | The person must stay recognisable while pose, outfit or setting changes. | "same woman, now sitting in a cafe wearing a red coat". |
| i2i add-text | The edit is about text, labels or data: adding, changing or translating. | "change the sign to read OPEN LATE" or "translate the menu into French". |
| ref2va-style multi-image-ref | Several reference images each contribute something different. | Person from picture 1, jacket from picture 2, location from picture 3. |
