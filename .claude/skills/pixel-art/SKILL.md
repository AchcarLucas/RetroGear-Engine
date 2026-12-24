---
name: pixel-art
description: Create, edit, generate (with any image-generation MCP), review or animate pixel art assets for RetroGear-Engine, in the project's existing visual identity. Use for sprites, props, roadside objects, landscapes and backgrounds, tilesets, UI and icons, visual effects and sprite-sheet animations, for writing prompts for image-generation tools, and for checking that a PNG matches the project style (palette, size, binary alpha, crisp pixels).
---

# Pixel Art for RetroGear-Engine

Use this skill to produce pixel art that looks like it **belongs to this game**. It does not cover generic pixel art.

Reference files (read them when the task needs them):
- `references/project-art-style.md`: the **measured** identity of the existing assets: palettes, sizes, outlines, dithering, landscapes, naming. **Read it before every asset task.**
- `references/pixel-art-fundamentals.md`: craft knowledge (scale, silhouette, color, light, dithering, AA, clusters, outlines, perspective) and guidance for each asset type.
- `references/animation-guide.md`: sprite sheets, frame-by-frame animation, idle, walk, run, attack, jump, death and effects, timing and spacing.
- `scripts/inspect_sprite.py`: a read-only validator and previewer (it uses pygame, which the project already requires).

## Fundamental rules (always)

1. **Respect the project identity.** `project-art-style.md` overrides generic taste.
2. **Analyze existing assets before creating new ones.** Run `inspect_sprite.py` on the closest existing siblings and look at their upscaled previews.
3. **Reuse palettes and proportions** when appropriate. Pick colors from the existing assets first, especially the shared darks and greens. Add a new color only for a new material.
4. **Do not mix art styles.** Keep flat 2–3 tone shading, clustered highlights, checker dithering for transitions and noise for organic texture. No painterly gradients and no vector look.
5. **Do not use inconsistent scales.** Use the category canvas (32×32 small prop, 64×128 tall prop, 1024×64 landscape) and the pixel density of the siblings.
6. **Keep pixels crisp.** Each art pixel is one hard-edged square. Alpha is **binary (0 or 255)**.
7. **Never blur or smooth.** No bilinear or bicubic resizing, no `smoothscale`, no soft brushes, no semi-transparent AA against transparency, no JPEG.
8. **Consider the final in-game use.** Props are scaled down by perspective against the procedural sky, grass and road (`ColorPalette`). Landscapes tile horizontally.
9. **Organize files like the project.** The `.pxo` source goes in `assets/raw/<name>.pxo` and the PNG export in `assets/<name>.png`, with matching snake_case names (props as `<object>_model_<n>` or a bare name, with no fixed rule, so ask; backgrounds as `landscape_<n>`). Add the asset to the README gallery.
10. **Validate visually and objectively.** Run `inspect_sprite.py` (metrics plus an upscaled preview), then view the preview image before you call the asset done.

Never overwrite or modify an existing asset (`assets/*.png` or `assets/raw/*.pxo`) unless the user explicitly asks. Write drafts to the session scratchpad, and only write to `assets/` after the user approves.

## Workflow

### 1. Study
- Read `references/project-art-style.md`.
- Pick the 1–3 existing assets that are closest to the request (same category or material). Inspect them and preview them:
  ```
  python3 .claude/skills/pixel-art/scripts/inspect_sprite.py assets/tree_model_1.png assets/cactu.png --preview <scratchpad>/ref
  ```
  Then view the preview PNGs with the Read tool.

### 2. Plan (state the plan to the user for anything non-trivial)
- **Category, canvas size and baseline.** Ask about the baseline if it is unclear, because there is no shared convention.
- **Palette:** list the hex colors, reused colors first, and justify every new color.
- **Edge treatment by category:** hard or man-made props get a dark outline, as on stone and sign. Organic props get selective or no outline, as on tree, cactus and grass.
- **Texture:** checker dithering for material transitions and ground, noise for foliage and sand.
- **Light:** the existing art has **no fixed light direction**. Choose one per asset (or per set) and keep it consistent within that set.

### 3. Produce: either path

**A. Hand-made in Pixelorama (preferred for final art):** the user works in Pixelorama v1.1.10. Describe the exact canvas, palette (hex), layers and steps, or give a pixel map. Check the export name and folder in the `.pxo`, because existing files have wrong stored export settings.

**B. Image-generation MCP (any provider):** image models do not output true pixel art. Always treat their output as a **draft that must be post-processed**.
- Prompt template (adapt it, and keep it in English):
  ```
  pixel art sprite of <subject>, <front view at eye level | flat side view for backgrounds>,
  retro 16-bit racing game roadside prop, limited palette of <N> colors: <hex list>,
  flat shading with 2-3 tones per material, <dark 1px outline | no outline>,
  <checker dithering on transitions | noisy organic texture>, hard pixel edges,
  no anti-aliasing, no gradients, no blur, transparent background, centered, single object
  ```
  If the tool accepts them, add negative terms: `blurry, smooth shading, gradient, photorealistic, 3d render, soft edges, anti-aliased, text, watermark, shadow on background`.
- Ask for a square, high-resolution output on a flat background. For landscapes, request a wide horizon strip.

### 4. Post-process (required for path B, and useful to check path A)
Write a throwaway script in the **scratchpad**, never in `src/`. Use pygame, which is already installed, and install nothing.
1. **Crop** to the subject.
2. **Downscale with nearest-neighbor** (`pygame.transform.scale`) to the target size, for example the content area of a 64×128 canvas. If the generator produced a fake pixel grid, sample at its cell size instead.
3. **Quantize:** map every pixel to the nearest color of the planned palette (Euclidean RGB distance is enough).
4. **Binarize alpha:** alpha below a threshold (for example 128) becomes 0, otherwise 255. Remove any background color.
5. Place the result on the category canvas with the planned padding and baseline.
6. Clean up by hand: orphan pixels, jaggies, broken outline, unwanted noise. Describe the remaining fixes to the user, or apply them pixel by pixel.

### 5. Validate
```
python3 .claude/skills/pixel-art/scripts/inspect_sprite.py <draft.png> --palette <sibling pngs> --preview <scratchpad>/check
python3 .claude/skills/pixel-art/scripts/inspect_sprite.py <landscape.png> --background
```
- The exit code must be 0: binary alpha, no colors outside the palette (unless a new color was justified), and backgrounds mirrored or seam-matched.
- Compare the canvas, bbox, bottom padding and color count with the siblings.
- **View the preview** next to a sibling preview. Check silhouette, value contrast in grayscale, readability at about 25% size, and contrast against the sky, grass and road colors in `ColorPalette`.

### 6. Deliver
- Only after the user approves: write `assets/raw/<name>.pxo` (when it was made in Pixelorama) and `assets/<name>.png`, and add the asset to the README gallery section.
- Commit only if asked. Commit messages use the project style: ` - <short Portuguese subject>`, for example ` - criado pixel art da ponte`.

## Animations
There are no animations in the project yet. Read `references/animation-guide.md`, and **confirm the fps, sheet layout and naming with the user** before you make the first animated asset.
