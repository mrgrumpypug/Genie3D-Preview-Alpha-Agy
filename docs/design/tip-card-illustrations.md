# Settings tip illustrations

## Direction

Use the user's October 29 references: quiet rounded cards, a single understandable image, a short human heading and restrained gray supporting text. The shared component now has one card per setting. Until approved artwork exists, the image area is omitted; no replacement schematic or fake preview is shown.

Five images are needed. Generate them as one coherent family: contemporary soft 3D, tactile matte surfaces, rounded familiar objects, soft studio lighting from upper left, gentle contact shadows, warm off-white background (#e9e7e3), restrained sage/lilac accents. Comfortable negative space; subjects readable at about 296 × 197 CSS pixels. Images illustrate a concept, not a promised generated result.

Avoid text, labels, arrows, UI, borders, neon, wireframes, technical diagrams, excessive floating particles and ornamental detail. Put all explanatory words in the app, not inside the image. Prefer the same simple rounded toy bird across the geometry images so only the explained property changes.

## Asset briefs

| Key / proposed filename | Heading | Scene |
| --- | --- | --- |
| octree.webp | Make room for finer details | Two versions of the same sage toy bird, side by side at the same scale and camera angle: coarse facets on the left, finer rounded beak and wing contours on the right. Same silhouette, no added parts. |
| steps.webp | Give your model a little more time | Three stages of the same lilac clay bird, from rough to gently refined. Keep the final two subtly different, communicating diminishing returns rather than a dramatic guaranteed transformation. |
| guidance.webp | Stay closer to your reference | A small upright photo card showing a sage bird beside a soft 3D bird with the same pose and silhouette. One clear reference-to-object relationship; no slider or arrows. |
| advanced-pbr.webp | Bring surfaces to life | One simple rounded lamp with a matte ceramic base and softly reflective metal shade. Gentle light makes the material contrast clear. No complex textures or glass effects that suggest guaranteed transparency reconstruction. |
| semantic-materials.webp | Edit materials separately | One rounded armchair with a lilac upholstered cushion and warm wood frame, with cushion lifted just slightly from the frame. Clearly distinct material regions; the separation is a conceptual illustration, not a promise of automatic geometry separation. |

## Export and integration

- Generate landscape 3:2 masters, ideally 1536 × 1024. Keep important objects inside the central 80%; no text. Review all five together at actual card size.
- Export optimized 900 × 600 WebP images into `genie3d-app/public/images/tips/`. Target under 150 KB each where quality permits; retain masters separately outside the runtime bundle.
- Add `mediaType: 'image'`, `mediaUrl: '/images/tips/<filename>'` and concise `mediaAlt` to each corresponding entry in `SETTINGS_TIPS` in `SettingsTipPopup.tsx`.
- The component already provides a rounded 3:2 media slot above the heading, measured popup positioning and constrained scrolling on small windows. It has no autoplay and respects reduced motion.
- Final checks: each picture communicates its setting without its heading, crop fits at 296 × 197, text remains readable, no clipped popup at window corners, no missing asset requests.

## Status

Brief ready. Images have not been generated or integrated. User asked to be notified when the simplified cards are ready for that next step.
