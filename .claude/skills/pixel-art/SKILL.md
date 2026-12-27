---
name: pixel-art
description: Create, edit, review or animate pixel art assets for RetroGear-Engine in the project's existing visual identity, drawing directly with the Pivxel MCP editor (or guiding Pixelorama, or post-processing output from any image-generation MCP). Use for sprites, props, roadside objects, landscapes and backgrounds, tilesets, UI and icons, visual effects and sprite-sheet animations, and for checking that a PNG matches the project style (palette, size, binary alpha, crisp pixels).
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
5. **Do not use inconsistent scales.** Keep the pixel density of the siblings.
   - The canvas does not have to use the fixed category sizes (32×32, 64×128, 1024×64). Fit it to the content.
   - **Width and height must both be even numbers** (multiples of 2). This is a user rule.
6. **Keep pixels crisp.** Each art pixel is one hard-edged square. Alpha is **binary (0 or 255)**.
7. **Never blur or smooth.** No bilinear or bicubic resizing, no `smoothscale`, no soft brushes, no semi-transparent AA against transparency, no JPEG.
8. **Consider the final in-game use.** Props are scaled down by perspective against the procedural sky, grass and road (`ColorPalette`). Landscapes tile horizontally.
9. **Organize files like the project.**
   - Assets are grouped by category: `assets/car/`, `assets/effects/`, `assets/hud/`, `assets/props/` and `assets/landscapes/`. Put a new asset in the category that fits it. When nothing fits, create a new category folder with its own `raw/`.
   - The editable source goes in `assets/<category>/raw/<name>.<ext>`: `.pxo` from Pixelorama or `.pvx` from Pivxel. Both formats coexist.
   - The PNG export goes in `assets/<category>/<name>.png` (the parent of `raw/`), with the same snake_case name as the source.
   - **Names must be unique across categories.** The code loads a PNG by its bare file name, wherever it sits under `assets/`.
   - Props are named `<object>_model_<n>` or with a bare name. There is no fixed rule, so ask. Backgrounds are `landscape_<n>`.
   - An asset with several states of one object is **one sprite sheet** named `<name>_sprite.png`. See "Sprite sheets for multi-state assets" below.
   - Add the asset to its gallery in `docs/assets.md`.
10. **Validate visually and objectively.** Run `inspect_sprite.py` for the metrics, and view an upscaled preview before you call the asset done. In Pivxel, use `lint` and `preview` too.

Never overwrite or modify an existing asset (`assets/<category>/*.png`, `assets/<category>/raw/*.pxo`, `assets/<category>/raw/*.pvx`) unless the user explicitly asks. Write drafts to the session scratchpad, and only write to `assets/` after the user approves.

## Workflow

### 1. Study
- Read `references/project-art-style.md`.
- Pick the 1–3 existing assets that are closest to the request (same category or material). Inspect them and preview them:
  ```
  python3 .claude/skills/pixel-art/scripts/inspect_sprite.py assets/props/tree_model_1.png assets/props/cactus.png --preview <scratchpad>/ref
  ```
  Then view the preview PNGs with the Read tool.

### 2. Plan (state the plan to the user for anything non-trivial)
- **Category (and its `assets/<category>/` folder), canvas size and baseline.** Ask about the baseline if it is unclear, because there is no shared convention.
- **Palette:** list the hex colors, reused colors first, and justify every new color.
- **Edge treatment by category:** hard or man-made props get a dark outline, as on stone and sign. Organic props get selective or no outline, as on tree, cactus and grass.
- **Texture:** checker dithering for material transitions and ground, noise for foliage and sand.
- **Light:** the existing art has **no fixed light direction**. Choose one per asset (or per set) and keep it consistent within that set.

### 3. Produce: pick one path

**A. Draw with the Pivxel MCP (preferred when its tools are available).** Pivxel is a pixel editor that runs locally. It is configured in `.mcp.json` at `http://127.0.0.1:3847/mcp`. If its tools are missing, ask the user to open the Pivxel app and enable the `pivxel` server in `/mcp`. Do not fall back silently.

1. **Set up the canvas and palette**
   - `create_canvas` at the category size.
   - `set_palette` with the planned hex list.
   - Use `load_reference` with a sibling PNG to compare scale and colors. It is never exported.
2. **Start from an existing asset (for a variant)**
   - Pivxel **cannot open `.pxo`**.
   - Use `import_image` on the exported `assets/<category>/<name>.png`, which is pixel-identical to its `.pxo` layer.
3. **Draw**
   - **Shapes:** `draw_map` for exact pixel shapes (one character per pixel, with a legend of the plan's colors), plus `draw_line`, `draw_rect`, `draw_ellipse`, `fill_rect` and `flood_fill`.
   - **Texture:**
     - noise with `spray` (pass a `seed` so the result is reproducible);
     - checker transitions with `draw_map`, or with `gradient_fill` in its default `dither` mode only.
   - **Edges:** `outline` (only on the categories that use one) and `mirror` for symmetric shapes. Landscapes in this project are exact horizontal mirrors.
4. **Look at it often**
   - Call `preview` (grid plus rulers) after each major step.
   - `preview` with `background` set to an in-game color (sky, grass) shows contrast.
   - `preview` with `tiled` checks a landscape for a visible seam.
5. **Use with care**
   - `shade` and `color_ramp` invent new colors and impose a light direction. Only use them if the plan calls for it, then `remap_palette` back to the planned palette (no dither unless intended).
   - Layer opacity below 1 and the `multiply`, `screen` and `overlay` blend modes produce semi-transparent or new colors. Keep layers at opacity 1, in `normal` mode.
   - `transform` scale and rotate can create mixed-size pixels. Prefer redrawing, or use integer factors only.
   - `adjust_color` changes every color at once. Check the palette afterward.
6. **Check:** `lint` with `check_palette`. Fix stray pixels, specks, double corners, semi-transparency and near-duplicate colors.
7. **Draft output**, to the scratchpad only:
   - `export_png` with `scale` 1 (native size);
   - `save_project` to a `.pvx` file;
   - for animations, `set_tag`, `set_fps`, `set_frame_duration` and `export_sprite_sheet`.

**B. Hand-made in Pixelorama by the user.** The user works in Pixelorama v1.1.10. Describe the exact canvas, palette (hex), layers and steps, or give a pixel map. Check the export name and folder in the `.pxo`, because existing files have wrong stored export settings.

**C. Image-generation MCP (any provider).** Image models do not output true pixel art. Always treat their output as a **draft that must be post-processed** (step 4), or load it into Pivxel with `load_reference` and redraw it (path A).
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

### 4. Post-process (path C only)
With Pivxel available: `import_image`, scale down by an integer factor or redraw it, `remap_palette`, then `lint`.

Without Pivxel: write a throwaway script in the **scratchpad**, never in `src/`. Use pygame, which is already installed, and install nothing.
1. **Crop** to the subject.
2. **Downscale with nearest-neighbor** (`pygame.transform.scale`) to the target size. If the generator produced a fake pixel grid, sample at its cell size instead.
3. **Quantize:** map every pixel to the nearest color of the planned palette (Euclidean RGB distance is enough).
4. **Binarize alpha:** alpha below a threshold (for example 128) becomes 0, otherwise 255. Remove any background color.
5. Place the result on the category canvas with the planned padding and baseline.
6. Clean up by hand: orphan pixels, jaggies, broken outline, unwanted noise.

### 5. Validate (every path)
```
python3 .claude/skills/pixel-art/scripts/inspect_sprite.py <draft.png> --palette <sibling pngs> --preview <scratchpad>/check
python3 .claude/skills/pixel-art/scripts/inspect_sprite.py <landscape.png> --background
```
- The exit code must be 0: binary alpha, no colors outside the palette (unless a new color was justified), and backgrounds mirrored or seam-matched.
- Compare the canvas, bbox, bottom padding and color count with the siblings.
- **View the preview** next to a sibling preview. Check silhouette, value contrast in grayscale, readability at about 25% size, and contrast against the sky, grass and road colors in `ColorPalette`.

### 6. Deliver
- Only after the user approves, write:
  - the source to `assets/<category>/raw/<name>.pvx` (Pivxel `save_project`) or `assets/<category>/raw/<name>.pxo` (Pixelorama);
  - the export to `assets/<category>/<name>.png` (Pivxel `export_png` with `scale` 1);
  - check first that no PNG under `assets/` already uses that name, in any category;
  - the asset to its gallery in `docs/assets.md`.
- Commit only if asked. Commit messages use the project style: ` - <short Portuguese subject>`, for example ` - criado pixel art da ponte`.

## Sprite sheets for multi-state assets
When one object has several states that the code picks by index, deliver **one PNG containing all of them** (a sprite sheet). The code splits it into frames. This is a user rule. Typical cases:
- gauges and meters with fill levels (`tacho_sprite`: 0–12 segments lit; `fuel_gauge_sprite`: 0–10);
- any state that cannot be made by clipping an "off" and an "on" image with a rectangle, such as segments on an arc;
- animation frames of one object.

Make every intermediate state when a single "on/off" pair is not enough. Do not leave the in-between states to code.

Layout and naming:
- Name it `<name>_sprite.png`, with the source `assets/<category>/raw/<name>_sprite.pvx`.
- Use **one horizontal row**. Every frame has the same size, and that size is even.
- Frame `k` is state `k`, ordered from empty or zero to full or max: frame 0 is "all off", and the last frame is "all on".
- When telling the user about the sheet, state the frame size, the frame count and what frame `k` means. The code needs them.

Producing it:
- Build intermediate frames from the approved end states, for example the `_off` and `_on` images, so every frame shares the same pixels. A throwaway pygame script in the scratchpad can compose them by segment index.
- Verify that frame 0 equals the off state and that the last frame equals the on state, then run `inspect_sprite.py`.
- **Pivxel limit:** a Pivxel sprite can be at most 512×512, so a wider sheet cannot be opened with `load_project`. Store the `.pvx` as animation frames instead:
  1. `import_sprite_sheet` with `frame_width` and `frame_height`, `json: "none"` and `skip_empty: false`;
  2. `save_project` to `assets/<category>/raw/<name>_sprite.pvx`;
  3. `export_sprite_sheet` to the scratchpad with `columns` equal to the frame count, and check that it is pixel-identical to the PNG.
- Never call `save_project` after a failed `load_project` or import. It saves whatever document was open before.

## Animations
Animated objects use the sprite-sheet layout above. Read `references/animation-guide.md`, and **confirm the fps with the user** before you make the first animated asset. Pivxel supports frames, tags, per-frame durations, onion-skin `preview`, `export_sprite_sheet` (with optional JSON) and `export_gif`.
