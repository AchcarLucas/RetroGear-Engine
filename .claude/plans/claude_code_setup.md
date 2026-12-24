# Plan: Claude Code configuration for RetroGear-Engine

## Context
`.claude/plan.md` asks for these steps:
1. Analyze the project while respecting `.gitignore`.
2. Learn the author's coding style and the pixel-art visual identity.
3. Create `CLAUDE.md` and a `pixel-art` Skill with reference files, without changing existing code or assets.

The analysis is done. It was checked by 3 adversarial verifiers, and their corrections are included below. This plan is waiting for approval.

**User decisions:**
- `CLAUDE.md` goes at the **repo root**.
- Docs are written in **English**.
- The Skill is **MCP-agnostic**.
- The Skill includes a read-only **`inspect_sprite.py`** script.

**Scope:**
- **Analyzed:** 40 tracked files on branch `develop/claude`, including `.claude/plan.md`, which was committed in `aff8c0c`.
- **Ignored and not read:** `.env`, `.venv/`, `__pycache__/`. `.git/info/exclude` has only comments, and there is no global `core.excludesFile`.
- **Symlink:** the "Lucas Game Development (LGD)/…/RetroGear-Engine" directory is a symlink to this repo.
- **Existing Claude config:** there was none before this work.

## 1. Architecture (verified)
**Stack and tooling**
- Python 3. The system has 3.12.3, but the repo does not pin a Python version.
- Pinned packages: `pygame==2.6.1`, `loguru==0.7.3`, `python-dotenv==1.2.1`.
- There are no tests, no linter, no CI and no pyproject.

**What it is:** a proof of concept (POC) of a pseudo-3D racing engine that renders by scanline, in the style of Top Gear (per commit `d3f80c2`). It was ported from an earlier POC.

**Startup flow:**
1. `main.py` calls `load_dotenv()`.
2. It creates `EnvManager` (singleton).
3. It creates `LoggingManager().make_logger(json)`, which returns a loguru logger.
4. It creates `LocatorManager` (a singleton service locator).
5. It registers `'env'` and `'logging'`.
6. Only then does it import `RetroGearEngine`, which then runs.

**Import order is critical.** Modules read the locator at import time. For example, `settings_racing.py:20` evaluates `env.SCREEN_HEIGHT // 2` when the class is defined. The app can only run with `python3 -m src.main`.

**Modules:**
- **Engine** (`retrogear_engine.py`): initializes pygame. `test()` builds a hardcoded track. The main loop runs `event → update(dt) → render`. Each frame flips the display twice, fills the screen three times and draws the FPS text twice.
- **`IEngine(ABC)`**: defines `event`, `update` and `render`.
- **Racing data model:**
  - `SegmentRacing` is a node with length, width, curve and elevation factors, colors and objects.
  - `TrackRacing.append` expands each segment into `SubSegmentRacing` objects, `DISTANCE_PER_LENGTH` per unit of length.
  - `RoadRacing` is one projected scanline with read-only properties.
  - `SettingsRacing` holds tuning constants.
  - `SegmentColorsRacing` and `SegmentObjectsRacing` hold the colors and objects. `ColorsRacing` and `ObjectsRacing` are subclasses used only as type hints.
- **`RacingRender`:**
  - `project_road`: steps through each `slice_z` in turn, accumulating heading, curve and elevation.
  - `lerp_road`: fills the scanlines between slices and clips hills when `dy<=0`.
  - Draw order: sky, then road and grass, then center lanes and kerbs via `stribe_mod`.
  - `camera_offset = 300*sin(t)` and `SPEED_TEST` are auto-drive demo code. There is no player input yet.
- **HUD and menu stubs:** `hud_render.py` and `menu_render.py` are copied stubs. Both classes are named `RacingRender`, both raise IndentationError, and nothing imports them.
- **Utilities:** `ColorPalette` (RGB tuples, including the in-game road/grass/kerb/sky colors) and `MathTools` (custom static math helpers).

**Assets** are not loaded by any code yet. Sprite objects are never rendered.

**Configuration:**
- `.env` keys: CAPTION, DEBUG_MODE (unused), LOGGEING_CONFIG_JSON, SCREEN_WIDTH, SCREEN_HEIGHT, FPS.
- The logging config JSON has no file path, so logs go to stdout only.

## 2. Development style (predominant patterns, exceptions noted)
**Naming**
- File `snake_case` `<concept>_<domain>.py` maps to class `<Concept><Domain>` in racing, render and manager code. Utilities and the interface are plain names, for example `IEngine`.
- Classes are written `class Name():` with empty parentheses.
- Constants are UPPER_CASE class attributes: `SettingsRacing`, `ColorPalette`, `EnvManager`.

**Module header**
- Domain modules in `src/retrogear` that need env or logging start with:
  - `locator = LocatorManager()`
  - `# getting configuration manager`
  - `# getting logging manager`
- This header is not used in utils, managers or the interface.

**Code layout**
- Imports are absolute (`from src....`). Grouping by layer is loose.
- Methods are short and do one thing (`render_road`, `render_stribe_*`).
- Math goes in `MathTools`, colors in `ColorPalette`, tuning in `Settings*`.
- Most calls use keyword args. Track construction uses positional args.
- Multiline signatures do not use one consistent formatting style.

**Comments and docstrings**
- Docstrings are short, in English, with an indented body.
- New comments are written in English. There are 3 commits titled "comentário português para inglês", and the remaining Portuguese comments are concentrated in `retrogear_engine.py`.

**Errors and logging**
- Error handling is minimal and ad hoc: defaults in `get_env`, a few guard clauses, and a few divide-by-zero guards.
- `src/retrogear` has no try/except.
- Logging is `logging.info(f"...")`.

**Commits**
- Format: `" - <short subject>"`, mostly in Portuguese and lowercase, with no body.
- Commits are small (about 2.4 files each), with English terms mixed in freely.

**Existing quirks (document them; do not "fix" them unless asked)**
- **Misspelled names:** `LOGGEING_CONFIG_JSON` (it is an `.env` key, so renaming it breaks configs), `glass_color_*` (means grass), `stribe`, `avarage`, `factor_tupla`, `elevator_accumulator`.
- **Duplicate `MathTools.clamp`:** the second definition breaks `smoothstep` and `smootherstep`, which are unused today.
- **`MathTools` methods without `@staticmethod`:** `ceil`, `discrete_lerp_float`, `factor_tupla`.
- **Mutable/shared default arguments** in `SegmentRacing` and `SegmentObjectsRacing`.
- **Broken stubs:** `hud_render.py` and `menu_render.py`.
- **Leftover config:** `uvicorn.access` is configured in `LoggingManager`.
- **Caption mismatch:** `.env.example` sets the caption to "RetroGame - Engine", but the project is named "RetroGear".

## 3. Visual identity (measured and verified)
**Tool and files**
- Pixelorama `v1.1.10-stable` (from the `pixelorama_version` field in the .pxo files), pxo v6, RGBA.
- Each project has 1 frame and 1 layer ("Camada 1"). FPS is the default 6. There are no tags or tilesets. **No animations exist.**
- The exported PNGs are pixel-identical to the `.pxo` layers.
- **Format:** RGBA PNG with **binary alpha** (only 0 or 255), no anti-aliasing against transparency.

**Canvas sizes and baseline**

| Canvas | Assets |
|---|---|
| 32×32 | stone, grass |
| 64×128 | tree, cactu |
| 36×42 | sign (the only odd size) |
| 1024×64 | landscapes |

The bottom padding below each sprite is not consistent, so there is no shared baseline:

| Sprite | Bottom of bbox (y) | Empty rows below |
|---|---|---|
| tree | 125 | 2 |
| cactu | 115 | 12 |
| sign | 39 | 2 |
| stone | 24 | 7 |
| grass | 31 | 0 |

**Colors**
- Few colors per sprite: stone 3, tree 4, cactu 5, grass 6, sign 8, landscape_2 10, landscape_1 21.
- Colors are mostly picked freely. Some come from existing palettes:
  - Pixelorama default (Erevoid): `#16a662`, `#5ae645`, `#997063`.
  - DawnBringer 32: sign red `#ac3131`, black and white.
- Some colors are shared between sprites: `#0b6239` (grass and cactu), `#444444` (sign and cactu).
- The neutral darks are near-duplicates: `#343434`, `#3c3c3c`, `#444444`, `#454545`.

**Per-asset palettes**

| Asset | Colors |
|---|---|
| tree | `#0d6b2c` `#138d3b` / trunk `#8d675b` `#997063` |
| grass | `#0b6239` `#0f7444` `#16a662` `#41b130` `#5ae645` + `#343434` |
| cactu | `#073921` `#0a5c35` `#0b6239` + `#3c3c3c` `#444444` |
| stone | `#000000` `#626262` `#9e9e9e` |
| sign | `#ac3131` `#ffffff` `#dedede` `#afaeae` `#787878` `#454545` `#444444` `#000000` |
| landscape_1 | greens `#07431b`…`#4e9967` |
| landscape_2 | desert `#915d40`…`#e4a581` |

**Technique**
- Flat shading in 2–3 tones.
- **Ordered checker dithering** marks material transitions: canopy to trunk, the gravel at the cactus base, the sheen on the sign.
- **Random noise** is used for organic texture in grass and the landscapes.
- Highlights appear as blotches, for example on the tree canopy.
- **There is no consistent light direction.** Do not invent one.

**Edges and outlines**
- **Stone:** full 1px black outline.
- **Sign:** mixed outline (black, plus `#454545` and checker).
- **Cactus:** gray shadow and edge.
- **Grass:** dark `#343434` edge.
- **Tree and landscapes:** no outline.
- Pattern: hard or man-made objects get darker outlines, organic ones do not.

**Landscapes**
- Hill silhouettes in overlapping layers of tone. The top rows are empty to leave room for sky.
- They are **exact horizontal mirrors** (pixel x equals pixel 1023−x). They tile because every seam is a mirror point.

**In-game colors (`ColorPalette` and `preview.gif`)**
- Road: `(40,70,70)` / `(67,87,83)`.
- Grass: `(0,125,0)` / `(0,100,0)`. The test segments darken it by ×0.7.
- Kerbs: `(210,210,210)` / `(210,0,0)`.
- Sky: `(135,206,235)` in code. The older `preview.gif` shows mint.

**File naming**
- `snake_case` names, `<obj>_model_<n>` for variants, `landscape_<n>`.
- The `.pxo` source goes in `assets/raw/` and is exported as a PNG to `assets/`.
- Inconsistencies: `grass_model_1.pxo` exports as `glass_model_1.png`, and `cactu`. The export paths stored inside the .pxo files are also inconsistent.

**Runtime use:** sprites will be scaled by perspective, so scaling must always be nearest-neighbor (`pygame.transform.scale`, never `smoothscale`).

## 4. Files to create (nothing existing is modified)
```
CLAUDE.md                                  project instructions (concise, English)
.claude/
├── plan.md                                existing, untouched
└── skills/pixel-art/
    ├── SKILL.md                           frontmatter (name/description triggers), the 10 fundamental rules,
    │                                      workflow: study existing assets → plan (size/palette/outline per category)
    │                                      → draw in Pixelorama OR generate via any image MCP (prompt template)
    │                                      → mandatory post-process (nearest downscale, quantize to project palette,
    │                                      binary alpha, remove AA/blur) → validate with script + visual check → export
    │                                      (.pxo in assets/raw, .png in assets, matching names)
    ├── references/
    │   ├── pixel-art-fundamentals.md      resolution/scale, silhouette, palettes & color theory (hue shift), contrast,
    │   │                                  light/shadow, dithering (ordered vs noise), manual AA, clusters, outlines,
    │   │                                  perspective/proportions; per-asset guidance (characters, enemies, items,
    │   │                                  scenery, tilesets, backgrounds, UI/icons, VFX)
    │   ├── animation-guide.md             sprite sheets, frame-by-frame, idle/walk/run/attack/jump/death/FX,
    │   │                                  timing/spacing/consistency, Pixelorama tags/fps. Marked generic (no
    │   │                                  animations exist in the project yet)
    │   └── project-art-style.md           section 3 above, in full: measured hex palettes per asset, sizes, bboxes,
    │                                      edge treatment, dithering use, mirrored landscapes, ColorPalette colors,
    │                                      naming and known inconsistencies, open questions
    └── scripts/
        └── inspect_sprite.py              read-only; system pygame (no install). Reports size, bbox, bottom padding,
                                           color count and hex list, alpha values (flags non-binary), colors outside
                                           a reference palette (--palette from other PNGs), mirror/seam check for
                                           backgrounds only, checker-dither count. Optional --preview <dir> writes
                                           nearest upscale on a checkerboard; refuses to write inside assets/
```

**What `CLAUDE.md` covers (kept short; detailed art material goes in the skill):**
- Purpose of the project.
- Architecture and the startup flow, with the import-order rule.
- Directory map and stack.
- Code conventions (section 2), including which of them are predominant rather than universal.
- Implementation rules:
  - Follow the existing patterns.
  - Add tuning values to `Settings*`, colors to `ColorPalette` and math to `MathTools`.
  - New renderers implement `IEngine`.
  - No unrequested refactors, renames or fixes of quirks.
  - Do not add dependencies without asking.
- Commit style.
- Asset rules (.pxo and png, naming, nearest scaling), with a pointer to the skill.
- Commands, only those in the README: setup with venv, `pip install -r requirements.txt`, `cp .env.example .env`, and run with `python3 -m src.main` (needs a display).
- A statement that there is no test or lint suite.
- Known quirks and broken stubs.

## 5. Points that could not be verified
- The intended animation style, frame counts and character proportions, because no animated or character assets exist.
- The runtime sprite scale and anchoring, because the code does not load assets yet.
- Which image-generation MCP will be used, because none is configured. The Skill is written to work with any of them.
- Whether the lack of a single palette and the varied outlines are intentional.
- The final sky color (the code says `SKY`, the older preview shows mint).

## 6. Recommendations (go in the final report only; none are applied)
- Add a project palette file, for example `.gpl` or a PNG swatch.
- Settle on a baseline and pivot convention for sprites.
- Decide the outline rule.
- Fix the `glass`/`cactu` names.
- Add a minimal test or smoke command.
- Document the target sprite scale once loading exists.

## Verification
- `git status --short` shows only the 6 new files. No tracked file changes.
- `python3 .claude/skills/pixel-art/scripts/inspect_sprite.py assets/*.png` reproduces the numbers in section 3 (colors, bboxes, binary alpha, mirror for landscapes).
- `--preview /tmp/...` writes upscaled images that I view with Read. Writing into `assets/` is refused.
- Re-read `CLAUDE.md` and every skill file against the code and the measurements above. No unverified claims, and no commands beyond the README ones and the new script.
- Present the final report (plan.md section 8).
