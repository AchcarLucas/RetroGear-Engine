# Pixel Art Animation Guide

> **Project status:** RetroGear-Engine has **no animated assets yet**. Every `.pxo` file has 1 frame, 1 layer, no tags and the default fps of 6. Everything below is general craft guidance. Before you make the first animation, ask the user for the target frame rate, the sprite-sheet layout and how the engine will play it. The engine has no sprite or animation loader today.

## Sprite sheets

- **One fixed cell size per animation set.** Every frame uses the same canvas, so the pivot (the anchor point, usually the feet or base center) stays at the same pixel.
- **Layout:** one row per animation, one column per frame, read left to right. Keep empty cells transparent.
- **No padding inside cells unless needed.** If padding is used, it must be uniform.
- Keep the animation in the source file (`.pxo` in Pixelorama, `.pvx` in Pivxel) as frames plus **tags**, one tag per animation (`idle`, `walk`, ...). Export the sheet with consistent rows and columns, or as one strip per tag.
- In Pivxel, the steps are:
  - `add_frame` or `duplicate_frame`, then `set_tag` and `set_frame_duration`;
  - `preview` with `onion` to compare neighboring frames;
  - `export_sprite_sheet` (with `json=true` for frame rectangles) and `export_gif` for review.
- Naming should follow the project's snake_case pattern, for example `<object>_<animation>.png`. Confirm the scheme with the user, because no animation naming exists yet.

## Frame-by-frame principles

- **Key poses first** (extremes and contact poses), **then breakdowns**, then in-betweens only where they are needed.
- Fewer, well-chosen frames beat many weak ones. Pixel animation relies on **holds** and on **timing**.
- **Volume consistency:** the sprite must not grow or shrink between frames unless squash and stretch is intended.
- **Palette consistency:** use the same colors on every frame and never introduce a new color mid-animation.
- **Onion skinning** (Pixelorama shows the previous and next frames) helps check the arcs and the spacing.
- Avoid "boiling": pixels that flicker between frames because the detail was redrawn slightly differently.

## Timing and spacing

- **Timing** is how long each frame is held. **Spacing** is how far things move between frames.
- Close spacing means slow movement (ease in and out). Wide spacing means fast movement.
- Vary the hold per frame. Pixelorama supports per-frame duration, and fps alone is a blunt tool.
- Typical playback: 8–12 fps for characters and 12–24 fps for effects. Match the game loop (60 FPS in this engine by default) by holding frames for N ticks.

## Common animations (typical frame counts)

| Animation | Frames | Notes |
|---|---|---|
| **Idle** | 2–6 | Subtle breathing or bobbing, 1px movements. Loop seamlessly. Hold the key pose longer |
| **Walk** | 4–8 | Contact, down, passing and up poses for each leg. The body bobs 1px. Arms swing opposite to the legs |
| **Run** | 4–8 | A forward lean, longer strides, a frame where both feet are off the ground, a stronger bob |
| **Attack** | 3–6 | Anticipation (wind-up, held) → a fast strike (1–2 frames, smear or effect allowed) → recovery. Make the impact frame read clearly |
| **Jump** | 3–5 | Crouch (anticipation) → takeoff → rise → apex (hold) → fall → land (squash). Often split into separate rise, fall and land animations |
| **Death** | 4–8 | Hit reaction → collapse → final pose (hold). Optionally a fade made with dither frames, not with alpha |
| **Hit / hurt** | 1–3 | A flash frame (white or palette swap) plus a knockback pose |
| **Effects (VFX)** | 3–8 | Birth → peak (biggest, brightest) → dissipation (breaks into smaller clusters). Fast timing |

## Animated effects

- Explosions, dust, sparks and smoke: bright core colors, then darker and cooler colors as they fade.
- Dissolve by **breaking shapes into smaller clusters** or by dithering them out. Do not use semi-transparency, because the project uses binary alpha.
- In a racer, likely effects are tire dust, sparks, exhaust and speed lines. Keep them in the same palette family as the scenery.

## Consistency checklist across frames

- [ ] The pivot or base pixel is identical on every frame.
- [ ] The silhouette volume is stable, with no unintentional size drift.
- [ ] The same palette is used on every frame, with binary alpha.
- [ ] The loop is seamless where one is required (last frame → first frame).
- [ ] No boiling detail between frames.
- [ ] Previewed at the real game scale and speed, not only zoomed in.
