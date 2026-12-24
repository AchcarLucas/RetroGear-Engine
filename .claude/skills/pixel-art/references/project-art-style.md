# RetroGear-Engine: Observed Art Style

Everything here was **measured** from the tracked files in `assets/` (PNG exports in `assets/<category>/` and `.pxo` sources in `assets/<category>/raw/`) and from `src/retrogear/utils/color_palette.py`. Nothing here is an invented house style. If an asset is added or changed, re-measure it with `scripts/inspect_sprite.py` and update this file.

## Context of use

- The game is a **pseudo-3D scanline racing engine** in the style of Top Gear. Roadside objects (tree, cactus, sign, stone, grass) will be **scaled by perspective** at runtime, and the landscapes are horizon backdrops.
- Assets are **not loaded by the code yet**. The runtime scale, anchor point and parallax speed are therefore **not defined**. Do not assume them, ask instead.
- Runtime scaling must stay nearest-neighbor: `pygame.transform.scale`, never `smoothscale`.

## Tooling and files

| Fact | Value |
|---|---|
| Editor | Pixelorama `v1.1.10-stable` (from `pixelorama_version` in every `.pxo`; README recommends it too) |
| Folders | One folder per category: `assets/car/`, `assets/effects/`, `assets/hud/`, `assets/props/`, `assets/landscapes/`, each with its own `raw/` |
| Source format | `.pxo` (pxo_version 6, color_mode RGBA8) in `assets/<category>/raw/`. From now on, `.pvx` sources from Pivxel are also accepted in `assets/<category>/raw/`, with the same naming. None exist yet |
| Export | `.png` in `assets/<category>/` (the parent of `raw/`), pixel-identical to the `.pxo` layer |
| Structure | 1 frame, 1 layer named "Camada 1", fps 6, no tags, no tilesets |
| Animations | **None exist** |
| Alpha | **Binary only**: every pixel is alpha 0 or 255 |
| Anti-aliasing against transparency | None |

## Assets

| Asset (PNG) | Source (.pxo) | Canvas | Bounding box (x0,y0)-(x1,y1) | Bottom padding | Colors |
|---|---|---|---|---|---|
| `stone.png` | `stone.pxo` | 32×32 | (1,6)-(30,24) | 7 | 3 |
| `grass_model_1.png` | `grass_model_1.pxo` | 32×32 | (1,5)-(30,31) | 0 | 6 |
| `sign.png` | `sign.pxo` | 36×42 | (1,1)-(34,39) | 2 | 8 |
| `tree_model_1.png` | `tree_model_1.pxo` | 64×128 | (5,4)-(58,125) | 2 | 4 |
| `cactus.png` | `cactus.pxo` | 64×128 | (1,19)-(54,115) | 12 | 5 |
| `landscape_1.png` | `landscape_1.pxo` | 1024×64 | (0,9)-(1023,63) | 0 | 21 |
| `landscape_2.png` | `landscape_2.pxo` | 1024×64 | (0,6)-(1023,63) | 0 | 10 |

Observations:
- Canvas sizes follow categories: **32×32** for small ground props, **64×128** for tall props, **1024×64** for landscapes. `sign` (36×42) is the only canvas that is not a power of two. All existing canvases have even dimensions.
- **Rule for new assets (user decision):** the canvas size is free and should fit the content, but width and height must be **even** (multiples of 2).
- There is **no shared baseline**. Bottom padding ranges from 0 to 12 rows. When a new prop is made, ask whether it should sit on the canvas bottom, or match the nearest existing sibling.
- Content usually keeps a 1px margin from the canvas sides.

## Palettes (hex, ordered by pixel count)

| Asset | Colors |
|---|---|
| tree | canopy `#0d6b2c` (base) `#138d3b` (highlight) · trunk `#8d675b` `#997063` |
| grass | `#0b6239` `#343434` `#41b130` `#0f7444` `#16a662` `#5ae645` |
| cactus | `#0a5c35` `#073921` `#3c3c3c` `#0b6239` `#444444` |
| stone | `#9e9e9e` `#626262` `#000000` |
| sign | `#ac3131` `#000000` `#ffffff` `#dedede` `#afaeae` `#454545` `#444444` `#787878` |
| landscape_1 (green hills) | 21 greens from `#07431b` to `#4e9967`; most used `#0e7531` `#0c692c` `#0a5e27` `#1e6937` `#22753e` `#268245` |
| landscape_2 (desert) | `#c8815a` `#b47451` `#e29b74` `#df9065` `#cb8b68` `#a26848` `#cd9474` `#b67d5d` `#915d40` `#e4a581` |

Where the colors come from:
- **Mostly picked freely.** There is no single project palette.
- Some colors come from Pixelorama's default palette (by Erevoid): `#16a662`, `#5ae645` (grass) and `#997063` (trunk). `#3c3c3c` was added as a custom swatch to that palette in `cactus.pxo`.
- `sign.pxo` uses the DawnBringer 32 palette: the red `#ac3131`, plus black and white.
- `landscape_2.pxo` has no palette, and neither landscape uses any palette color.
- Colors shared between assets: `#0b6239` (grass and cactus), `#444444` (sign and cactus) and `#000000` (sign and stone).
- The neutral darks are near-duplicates: `#343434`, `#3c3c3c`, `#444444`, `#454545`. When a new asset needs a dark neutral, **reuse one of these** rather than adding another.

Color character:
- Greens are deep and slightly blue-leaning (`#0b6239`, `#0d6b2c`). The bright greens (`#41b130`, `#5ae645`) appear only as grass accents.
- Wood is a muted, desaturated pinkish brown (`#8d675b`, `#997063`).
- The desert is warm orange sand with a narrow value range (`#915d40` to `#e4a581`).
- Gray props use 2 grays plus black.

## Shading and texture

- **Flat shading with 2–3 tones per material.** There are no smooth gradients.
- **Highlights appear as blotches or clusters**, not as a rim light. The tree canopy is `#0d6b2c` with scattered `#138d3b` blotches.
- **There is no consistent light direction.** The highlight centroids sit near each sprite's center. Do not impose top-left lighting as a "project rule".
- **Ordered checker dithering (2×2 a/b–b/a)** is used deliberately for:
  - Material transitions: canopy into trunk, mostly highlight green `#138d3b` with the light trunk tone `#997063` (11 of the 13 blocks in the tree).
  - Ground and gravel: the cactus base, `#444444` checkered with transparency (18 blocks).
  - Body texture: the cactus greens `#073921`/`#0a5c35`/`#0b6239` (35 blocks).
  - Sheen on the painted sign: `#ffffff`/`#dedede` along the white bands (56 blocks), plus `#444444`/`#787878` on the post (3 blocks).
  - `inspect_sprite.py` counts only opaque/opaque checker blocks, so dithering against transparency (the cactus gravel) is not in its number.
- **Random noise** (scattered single pixels of neighboring tones) gives organic texture to the grass tuft and to both landscapes.

## Edges and outlines

Edge pixels are opaque pixels that touch transparency or the canvas border, as counted by `inspect_sprite.py`.

| Asset | Edge treatment (most common edge colors) |
|---|---|
| stone | **Full 1px black outline**: `#000000` on 74/74 edge pixels |
| sign | Mixed: `#000000` 55, `#454545` 55, `#444444` 4 of 114. The top edge is dark gray `#454545`, the diagonal sides alternate black and `#454545`, and the bottom edge and the post outline are mostly black |
| cactus | Gray shadow edge: `#3c3c3c` 132 + `#444444` 119 of 389, plus the darkest green `#073921` 94 |
| grass | Dark base fringe `#343434` 75 of 122 |
| tree | **No outline**: the edges use the material colors (`#8d675b` 184, `#0d6b2c` 109) |
| landscapes | **No outline**: the silhouette is defined by the fill tones |

Rule of thumb: **hard or man-made props get a dark outline, organic shapes get selective or no outline.** Match the closest existing asset category.

## Landscapes (backgrounds)

- Size 1024×64. The top 6–9 rows are transparent so the sky color shows through.
- Built from overlapping hill silhouettes in several tone bands, with noise texture inside each band. The two landscapes do not share a vertical value ordering. Average luminance by 8-row band goes from 68 at the top to 82 at the bottom in `landscape_1` (it brightens downward), and from 168 at the middle to 140 at the bottom in `landscape_2` (it darkens downward). Do not treat either ordering as a project rule.
- Each landscape is an **exact horizontal mirror**: pixel `x` equals pixel `1023-x` (65536/65536 pixels). They tile seamlessly because every tile edge is a mirror point. New landscapes should keep this, or at least keep `col0 == col1023`. Check with `inspect_sprite.py --background`.
- Themes so far: green hills (`landscape_1`) and desert (`landscape_2`).

## In-game colors drawn by code

The road is rendered procedurally, not from sprites. Sprites must read well against these colors (`ColorPalette`):

| Element | RGB |
|---|---|
| Sky | `SKY` (135, 206, 235). The older `preview/preview.gif` shows a mint sky |
| Grass stripes | `GRASS_A` (0, 125, 0) / `GRASS_B` (0, 100, 0). The test segments darken them ×0.7 |
| Road stripes | `ROAD_BRIGHT` (40, 70, 70) / `ROAD_DARK` (67, 87, 83) |
| Kerbs | `LANE_BORDER_A` (210, 210, 210) / `LANE_BORDER_B` (210, 0, 0) |
| Lane marks | `WHITE` |
| Background clear | `BG_COLOR` (30, 30, 30) |

## Naming and organization

- `snake_case`, English nouns: `stone`, `sign`, `tree_model_1`, `landscape_2`.
- Backgrounds use `landscape_<n>`.
- Multi-state assets are one sprite sheet named `<name>_sprite` (`tacho_sprite`, `fuel_gauge_sprite`). See "Sprite sheets for multi-state assets" in `SKILL.md`.
- Every PNG in `assets/<category>/` has a source with the same name in `assets/<category>/raw/`: a `.pxo` for assets made in Pixelorama, and a `.pvx` for assets made in Pivxel.
- Names are unique across categories, because the code loads a PNG by its bare file name.
- Some props use `<object>_model_<n>` (`tree_model_1`, `grass_model_1`), others a bare name (`sign`, `stone`, `cactus`). The two forms were used interchangeably (`cactus` came after `tree_model_1`), so there is no fixed rule.
- New assets must also be added to the README galleries. The README lists every asset in "Objects Pixel Art Gallery" or "Landscape Pixel Art Gallery".

Known inconsistencies (leave them alone unless the user asks):
- The export settings stored in some `.pxo` files are wrong: `stone.pxo` and `landscape_2.pxo` say `untitled` to the old flat `assets/raw` folder, which no longer exists, and `sign.pxo` says `board` to the Desktop. Always check the export name and folder (`assets/<category>/`) before exporting.

## Open questions (not determinable from the files)

- Target on-screen scale and anchor or pivot of props.
- Whether the lack of one palette and the varied outlines are intentional.
- Character, vehicle and animation style: no such assets exist yet.
- Final sky color.
