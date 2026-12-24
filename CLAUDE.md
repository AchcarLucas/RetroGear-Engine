# RetroGear-Engine

A proof of concept (POC) of a **pseudo-3D scanline racing engine**, in the style of the classic Top Gear, written in Python with pygame. The road, grass, lanes and kerbs are drawn procedurally line by line. Pixel art props and landscapes exist in `assets/`, but **no code loads them yet**.

## Stack
- Python 3. No version is pinned.
- Pinned in `requirements.txt`: `pygame==2.6.1`, `loguru==0.7.3`, `python-dotenv==1.2.1`.
- There are **no tests, no linter or formatter config, no CI and no pyproject**. Do not invent them.
- Art is made in **Pixelorama v1.1.10**. The `.pxo` sources are in `assets/raw/` and the PNG exports in `assets/`.

## Commands (from README.md)
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 -m src.main        # needs a display; ESC or closing the window quits
```
- Always run as the module `src.main` from the repo root, never as a single file.
- There is no automated test command. Validate a change by running the app and checking the result visually.
- Assets can be checked with `.claude/skills/pixel-art/scripts/inspect_sprite.py`.

## Architecture
```
src/main.py                       entry: load_dotenv → managers → locator → engine.run()
src/manager/                      EnvManager (.env → UPPER_CASE attrs), LoggingManager (loguru), LocatorManager (service locator)
src/utils/singleton_meta.py       SingletonMeta metaclass
src/json/logging/                 loguru config (level/format; no file path → stdout only)
src/retrogear/engine/             RetroGearEngine: pygame init, test() hardcoded track, main loop event → update(dt) → render
src/retrogear/interface/          IEngine(ABC): event / update / render
src/retrogear/racing/             data model: SegmentRacing → SubSegmentRacing (×DISTANCE_PER_LENGTH), TrackRacing,
                                  RoadRacing (one projected scanline), SettingsRacing (tuning), Segment{Colors,Objects}Racing
src/retrogear/render/             RacingRender: project_road → lerp_road → draw sky/road/grass/lanes/kerbs (stribe_mod)
                                  hud_render.py / menu_render.py: broken copied stubs, not imported
src/retrogear/utils/              ColorPalette (RGB constants), MathTools (static math helpers)
assets/  assets/raw/  preview/    PNG exports, Pixelorama sources, README gif
```
- **Import order is critical.** `main.py` registers `'env'` and `'logging'` in the `LocatorManager` **before** it imports the engine, because the domain modules read the locator at import time. For example, `SettingsRacing.MAX_VISIBLE_SLICE_Z` uses `env.SCREEN_HEIGHT`. A new module must never be imported before that registration.
- Camera movement (`camera_offset = 300*sin(t)`, `SPEED_TEST`) is demo auto-drive. There is no player input yet.

## Code conventions (follow the predominant pattern)
- **Files and classes:**
  - Files are `snake_case` named `<concept>_<domain>.py`, and the class is `<Concept><Domain>`. Examples: `track_racing.py` → `TrackRacing`, `*_manager.py` → `*Manager`, `*_render.py` → `*Render`.
  - Interfaces take an `I` prefix.
  - Classes are declared as `class Name():` with empty parentheses.
- **Constants:** UPPER_CASE class attributes:
  - tuning in `SettingsRacing` (or a new `Settings<Domain>`)
  - colors in `ColorPalette`
  - environment config in `EnvManager` + `.env.example`
- **Math helpers:** go in `MathTools` as `@staticmethod`, not as ad-hoc inline helpers.
- **Module header** for domain modules in `src/retrogear` that need env or logging:
  ```python
  from src.manager.locator_manager import LocatorManager

  locator = LocatorManager()

  # getting configuration manager
  env = locator.get_locator('env')

  # getting logging manager
  logging = locator.get_locator('logging')
  ```
- **Imports:** absolute (`from src.retrogear...`).
- **Methods:** small and single-purpose. Split rendering into `render_<thing>` methods.
- **Arguments:** prefer keyword arguments in calls that have many parameters.
- **Renderers and systems** implement `IEngine` (`event`, `update(delta_time)`, `render(screen)`), and the engine delegates to them.
- **Data objects** use read-only `@property` (`RoadRacing`) or plain attributes. Use `@classmethod` constructors for derived instances (`from_parent`, `avarage`, `join`).
- **Type hints** are partial. Add them to new signatures without enforcing them elsewhere.
- **Docstrings and comments:**
  - Docstrings are short, in English, with an indented body (`'''` or `"""`).
  - Comments are short and in English. The history shows a deliberate move of comments from Portuguese to English.
- **Errors:** keep handling minimal and defensive, like the existing code:
  - defaults in `get_env`
  - guard clauses (`if x is None: return`)
  - divide-by-zero guards
  - no try/except in `src/retrogear`
- **Logging:** `logging.info(f"...")` through the locator logger. Never use `print`.
- **Commits** (only when asked): a single subject line ` - <short description>`, mostly Portuguese and lowercase, with no body. Keep commits small and focused.

## Implementation rules
- Extend the existing architecture. Do not introduce new frameworks, patterns or folders without a reason, and **add no dependencies without asking**.
- Do not refactor, rename or "fix" unrelated code. Known quirks are intentional or pending, so leave them unless asked:
  - **Misspelled names:**
    - `LOGGEING_CONFIG_JSON` is an `.env` key, so renaming it breaks configs.
    - `glass_color_*` (meaning grass), `stribe`, `avarage`, `factor_tupla` and `elevator_accumulator`.
  - **`MathTools.clamp` is defined twice.** The second definition breaks `smoothstep` and `smootherstep`, which are unused.
  - **`MathTools` methods without `@staticmethod`:** `ceil`, `discrete_lerp_float` and `factor_tupla`.
  - **Mutable default arguments** in `SegmentRacing` and `SegmentObjectsRacing`.
  - **Repeated work per frame:** the screen is flipped twice, filled three times, and the FPS text is drawn twice.
  - **Broken stubs:** `hud_render.py` and `menu_render.py`, both with an IndentationError and a class named `RacingRender`.
  - **Leftover config:** `uvicorn.access` in `LoggingManager`.
  - **Caption mismatch:** `.env.example` and the `EnvManager` default set CAPTION="RetroGame - Engine" (Game, not Gear), but the project name is RetroGear.
  - **Unused code:** `DEBUG_MODE`, `objects` parameters, `avarage`/`join` helpers.
- If you touch a quirk, mention it and ask first.
- Render with nearest-neighbor only. When sprites get loaded, use `pygame.transform.scale` and never `smoothscale`.
- Keep the scanline approach. New road features go through `SegmentRacing` factors, `SegmentColorsRacing` and `SettingsRacing`.

## Assets and visual identity
- **Before any art task, use the `pixel-art` skill** (`.claude/skills/pixel-art/`). It holds the measured style reference.
- Summary:
  - Small palettes: 3–8 colors per prop.
  - Binary alpha, no anti-aliasing against transparency.
  - Flat 2–3 tone shading.
  - Checker dithering for transitions, noise for organic texture.
  - Dark outline on hard props, none or selective on organic props.
  - Canvas by category: 32×32 (small ground props), 64×128 (tall props), or 1024×64 for landscapes (which are mirror-tiled). `sign.png` (36×42) is the only exception.
- **Naming:** snake_case. Some props use `<object>_model_<n>` (`tree_model_1`, `glass_model_1`), others a bare name (`sign`, `stone`, `cactu`), and landscapes use `landscape_<n>`. There is no fixed rule, so ask which form to use when it is unclear.
- Each `assets/<name>.png` has a matching `assets/raw/<name>.pxo`, except `glass_model_1.png`, whose source is `grass_model_1.pxo` (a known mismatch; do not rename it). List new assets in the README galleries.
- **Never modify or overwrite existing assets** unless explicitly asked.

## Restrictions
- Do not read or edit git-ignored files (`.env`, `.venv/`, `__pycache__/`).
- Do not delete files. Do not change `.gitignore`.
- Do not invent run or test commands. Only the commands listed above exist.
