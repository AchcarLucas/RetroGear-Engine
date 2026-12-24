# Pixel Art Fundamentals

This is general craft knowledge. For decisions that are specific to this project, `project-art-style.md` always wins.

## Resolution and scale

- Choose the canvas from the **in-game use**, not from how detailed you want the asset to look. A prop that is 40px tall on screen cannot carry the detail of a 400px illustration.
- Keep a **consistent pixel density** across assets that appear together. One art pixel should map to the same number of screen pixels. Never mix a 2× upscaled sprite with native-resolution sprites.
- Scale only by **integer factors with nearest-neighbor**. Non-integer or filtered scaling creates mixed-size pixels and blur.
- In a pseudo-3D racer, props are drawn once at their **largest (nearest) size**, and the engine shrinks them. Design the silhouette so it still reads at about 25% size.

## Silhouette

- A good sprite can be recognized as a **solid black shape**. Check the silhouette before adding detail.
- Exaggerate the features that identify the object, such as the arms on a cactus or the chevrons on a sign.
- Avoid 1px protrusions and noise on the contour unless they are intentional, for example grass blades.

## Palettes

- Use **few colors**: about 3–8 per object, and more only for large backgrounds.
- Build **ramps**: an ordered set of 3–5 tones per material, from shadow to highlight.
- **Hue shifting**: moving along a ramp toward the light, shift the hue slightly toward warm (yellow) and raise the saturation in the midtones. Moving toward the shadow, shift toward cool (blue or purple). A ramp that only changes brightness looks dull.
- **Reuse colors** across assets (shared darks, shared greens). This is what makes separate sprites look like one game.
- Keep near-duplicate colors to a minimum. Two colors that cannot be told apart waste palette slots.

## Color theory and contrast

- **Value (lightness) contrast matters more than hue contrast** for readability. Check the sprite in grayscale.
- Make the most important area of the sprite the place with the highest value contrast.
- The sprite must stand apart from the background it will be drawn on (sky, grass, road). Test it on those colors.
- Saturated colors attract attention. Use them for accents, not for large areas.

## Light and shadow

- Pick a light model for each asset, and keep it the same within a set of related assets.
- Basic shading: base, shadow and highlight. Add a darker core shadow or a reflected light only if the size allows.
- Avoid **pillow shading**, which darkens every edge equally regardless of where the light comes from.
- A small dark contact or ground shadow anchors props to the ground.

## Dithering

- **Ordered (checker) dithering** mixes two colors in a regular pattern. Use it for transitions between materials or tones, for textured surfaces and for retro gradients. It reads as a third tone at a distance.
- **Noise or stochastic dithering** scatters pixels of neighboring tones. Use it for organic textures such as grass, sand and foliage.
- Do not dither everywhere: large dithered areas become noisy when the sprite is scaled down. Keep dithering where it means something.

## Manual anti-aliasing (AA)

- On **interior** curves and diagonals, place intermediate tones at the steps of a jagged line to smooth it out.
- Do **not** anti-alias against transparency. Semi-transparent or blended edge pixels form a halo when the sprite is drawn over different backgrounds. Keep alpha binary.
- Less is more. Too much AA makes the sprite look blurry.

## Pixel clusters

- Work in **clusters** (groups of same-color pixels), not in isolated pixels. Isolated single pixels ("orphans") read as noise unless they are intentional texture.
- Keep line segments in clean, consistent ratios (1:1, 2:1, 3:1) for smooth curves and diagonals. Irregular steps produce "jaggies".
- Avoid **banding**, where parallel tone bands follow the contour exactly at the same step.

## Outlines

- Options:
  - A full dark outline: high readability, a cartoon look.
  - A selective or "sel-out" outline: outline colored by the adjacent material, lighter on the lit side.
  - No outline: a painterly, organic look.
- The outline color is usually the darkest tone of the material's ramp, or a shared neutral dark, rather than pure black.
- Be consistent within a category of assets.

## Perspective and proportions

- Match the camera of the game. Roadside props in a behind-the-car racer are seen **from the front, at slight eye level**: the front face is visible and the top is barely visible.
- Keep relative proportions believable across assets (a sign versus a tree versus a stone) at the size they will be shown on screen.
- Backgrounds and horizon strips are seen flat, from the front.

## Creating each type of asset

| Type | Guidance |
|---|---|
| **Characters** | Silhouette first, then a 3–4 tone ramp per material. Readable head and hands. Proportions fixed by the game's scale. Plan the animation before finalizing details |
| **Enemies** | Same density and palette family as the player. Contrasting accent color and a silhouette distinct from allies |
| **Objects / items** | Iconic shape, 1–2 materials, a strong value contrast. Pickups often get a highlight or sparkle |
| **Scenery props** | Anchor to the ground: flat base, ground contact pixels. Category-consistent outline treatment |
| **Tilesets** | Fixed grid size. Seamless edges. A base tile plus variations, then transition and corner tiles. Avoid obvious repeating features |
| **Backgrounds** | Fewer details and less contrast than the foreground, so they recede. Plan for tiling or wrap. Leave space for the sky |
| **UI / icons** | Pixel-perfect at 1× display, with high contrast. Same outline and palette conventions as the game. Text needs a pixel font, never a vector font scaled with a filter |
| **Visual effects** | A few high-contrast colors with bright cores. Shapes are often drawn without an outline. Effects read through motion more than through detail |

## Final readability checklist

- [ ] Silhouette reads at the smallest in-game size.
- [ ] Grayscale check: values are separated.
- [ ] No orphan pixels, banding or unwanted jaggies.
- [ ] Alpha is binary (no semi-transparent edges).
- [ ] The palette is small and reuses existing colors.
- [ ] Tested on the real background colors.
