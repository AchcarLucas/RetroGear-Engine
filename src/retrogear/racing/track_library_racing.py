import json
import re

from pathlib import Path

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.segment_racing import SegmentRacing
from src.retrogear.racing.segment_colors_racing import SegmentColorsRacing
from src.retrogear.racing.prop_racing import PropRacing
from src.retrogear.racing.settings_racing import SettingsRacing
from src.retrogear.utils.color_palette import ColorPalette

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class TrackLibraryRacing():
    """
        Loads tracks from JSON files in 'tracks/' (format and tutorial in tracks/README.md):
        segments, props placed in each segment, rows of scenery, curve signs and theme.
        - every distance is in slices (one road row, one subsegment)
        - format version 1 is the only one so far; a format change that breaks old files
          adds a migrate step from the older version here, so old tracks keep loading
    """

    TRACKS_DIR = Path(__file__).resolve().parents[3] / "tracks"
    CATALOG_FILE = "props.json"

    # newest file format this loader reads
    FORMAT_VERSION = 1

    # narrowest road a segment may have (width factor)
    MIN_WIDTH = 0.5

    # automatic chevron signs on sharp curves; keys missing from 'curve_signs' take these
    CURVE_SIGNS_DEFAULTS = {'sprite': 'sign', 'min_curve': 0.35, 'x': 1.4, 'before': 40, 'cover': 0.6, 'every': 25}

    # theme color key -> SegmentColorsRacing arguments for its two alternating bands
    COLOR_KEYS = {
        'grass': ('glass_color_a', 'glass_color_b'),
        'road': ('road_color_a', 'road_color_b'),
        'kerb': ('lane_border_color_a', 'lane_border_color_b'),
    }

    HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

    # known keys at each level of a file ('note' is free text anywhere); others are logged and ignored
    TRACK_KEYS = ('version', 'id', 'name', 'stage', 'laps', 'theme', 'start', 'curve_signs', 'segments', 'rows', 'note')
    THEME_KEYS = ('backdrop', 'sky', 'grass', 'road', 'kerb', 'note')
    COLORS_KEYS = ('grass', 'road', 'kerb', 'note')
    START_KEYS = ('gantry', 'note')
    CURVE_SIGNS_KEYS = ('sprite', 'min_curve', 'x', 'before', 'cover', 'every', 'note')
    SEGMENT_KEYS = ('length', 'width', 'curve', 'hill', 'props', 'colors', 'curve_signs', 'note')
    PROP_KEYS = ('sprite', 'at', 'x', 'flip', 'note')
    ROW_KEYS = ('sprite', 'from', 'to', 'every', 'x', 'flip', 'note')
    CATALOG_KEYS = ('version', 'props', 'note')
    CATALOG_PROP_KEYS = ('scale', 'solid', 'note')

    # -------------------------
    # loading
    # -------------------------

    @staticmethod
    def load(track: str) -> TrackRacing:
        """
            Track from an id in 'tracks/' ('green_hills') or a path to a .json file.
            A track with problems never starts: each one is logged, then a ValueError lists them.
        """
        path = TrackLibraryRacing.track_path(track)
        if not path.is_file():
            raise ValueError(f"track not found: {path} (tracks in {TrackLibraryRacing.TRACKS_DIR}: "
                             f"{', '.join(TrackLibraryRacing.list_tracks())})")

        catalog = TrackLibraryRacing.load_catalog()

        data = TrackLibraryRacing.read_json(path)
        TrackLibraryRacing.reject(path, TrackLibraryRacing.validate(data, catalog))

        track_racing = TrackLibraryRacing.build(data, catalog)

        logging.info(
            f"track {track_racing.name} ({path.name}): {len(track_racing.get_list_racing_segments())} segments, "
            f"{track_racing.get_max_distance()} slices, {track_racing.count_props()} props, {track_racing.laps} laps"
        )

        return track_racing

    @staticmethod
    def track_path(track: str) -> Path:
        if track.endswith('.json') or '/' in track or '\\' in track:
            return Path(track)
        return TrackLibraryRacing.TRACKS_DIR / f"{track}.json"

    @staticmethod
    def list_tracks() -> list:
        return sorted(
            file.stem for file in TrackLibraryRacing.TRACKS_DIR.glob("*.json")
            if file.name != TrackLibraryRacing.CATALOG_FILE
        )

    @staticmethod
    def read_json(path: Path):
        # a broken file raises json's own error, with its line and column
        logging.info(f"reading {path}")
        with open(path, encoding='utf-8') as file:
            return json.load(file)

    @staticmethod
    def reject(path: Path, problems: list):
        if len(problems) == 0:
            return
        for problem in problems:
            logging.info(f"{path.name}: {problem}")
        lines = "\n".join(f"  - {problem}" for problem in problems)
        raise ValueError(f"{path}: {len(problems)} problem(s), nothing was loaded:\n{lines}")

    @staticmethod
    def load_catalog() -> dict:
        """
            Prop types from tracks/props.json: sprite -> {'scale', 'solid'}.
        """
        path = TrackLibraryRacing.TRACKS_DIR / TrackLibraryRacing.CATALOG_FILE
        data = TrackLibraryRacing.read_json(path)
        TrackLibraryRacing.reject(path, TrackLibraryRacing.validate_catalog(data))
        return data['props']

    # -------------------------
    # building
    # -------------------------

    @staticmethod
    def build(data: dict, catalog: dict) -> TrackRacing:
        """
            Track from validated data. Props go in this order: gantry, curve signs, rows, segment props,
            so props sharing a slice keep the same drawing order.
        """
        theme = data.get('theme', {})

        track_racing = TrackRacing()
        track_racing.name = data.get('name', data.get('id', 'untitled'))
        track_racing.laps = data.get('laps', SettingsRacing.RACE_LAPS)
        track_racing.backdrop = theme.get('backdrop')
        if 'sky' in theme:
            track_racing.sky = TrackLibraryRacing.parse_color(theme['sky'])

        theme_colors = TrackLibraryRacing.make_colors(theme, SegmentColorsRacing())

        for segment in data['segments']:
            colors = theme_colors
            if 'colors' in segment:
                colors = TrackLibraryRacing.make_colors(segment['colors'], theme_colors)

            track_racing.append(SegmentRacing(
                racing_length=segment['length'] / SettingsRacing.DISTANCE_PER_LENGTH,
                racing_width_factor=segment.get('width', 1.0),
                racing_curve_factor=segment.get('curve', 0.0),
                racing_elevation_factor=segment.get('hill', 0.0),
                racing_colors=colors
            ))

        start = data.get('start', {})
        if 'gantry' in start:
            track_racing.append_prop(TrackLibraryRacing.make_gantry(0, start['gantry']))

        curve_signs = TrackLibraryRacing.curve_signs_of(data)
        if curve_signs is not None:
            TrackLibraryRacing.add_curve_signs(track_racing, data['segments'], curve_signs, catalog)

        for row in data.get('rows', []):
            TrackLibraryRacing.add_row(track_racing, row, catalog)

        TrackLibraryRacing.add_segment_props(track_racing, data['segments'], catalog)

        return track_racing

    @staticmethod
    def make_colors(source: dict, base: SegmentColorsRacing) -> SegmentColorsRacing:
        """
            Copy of 'base' with the color pairs found in 'source' (theme or segment 'colors').
        """
        values = {name: getattr(base, name) for pair in TrackLibraryRacing.COLOR_KEYS.values() for name in pair}
        for key, (name_a, name_b) in TrackLibraryRacing.COLOR_KEYS.items():
            if key in source:
                values[name_a] = TrackLibraryRacing.parse_color(source[key][0])
                values[name_b] = TrackLibraryRacing.parse_color(source[key][1])
        return SegmentColorsRacing(**values)

    @staticmethod
    def parse_color(text: str) -> tuple:
        return tuple(int(text[index:index + 2], 16) for index in (1, 3, 5))

    @staticmethod
    def make_prop(sprite: str, z: int, x: float, catalog: dict, flip: bool = False) -> PropRacing:
        """
            Prop of a type listed in the catalog, with its hit width from the sprite bounds.
        """
        scale = catalog[sprite]['scale']
        solid = catalog[sprite]['solid']
        bounds = assets.get_bounds(sprite)
        half_width_world = (bounds.width / 2) * scale * SettingsRacing.PROP_WORLD_SCALE * SettingsRacing.HIT_WIDTH_FACTOR

        return PropRacing(
            sprite=sprite,
            z=z,
            x=x,
            scale=scale,
            solid=solid,
            half_width_world=half_width_world,
            flip=flip
        )

    @staticmethod
    def make_gantry(z: int, sprite: str = 'gantry_start') -> PropRacing:
        return PropRacing(
            sprite=sprite,
            z=z,
            x=0.0,
            kind=PropRacing.KIND_GANTRY
        )

    @staticmethod
    def segment_starts(track_racing: TrackRacing) -> list:
        """
            (start z, segment) for every node segment.
        """
        starts = []
        z = 0
        for segment in track_racing.get_list_racing_segments():
            starts.append((z, segment))
            z += TrackRacing.segment_slices(segment)
        return starts

    @staticmethod
    def curve_signs_of(data: dict):
        """
            Curve sign settings with defaults filled in, or None when the track has none.
        """
        value = data.get('curve_signs', False)
        if value is False:
            return None
        if value is True:
            value = {}
        return dict(TrackLibraryRacing.CURVE_SIGNS_DEFAULTS, **value)

    @staticmethod
    def add_curve_signs(track_racing: TrackRacing, segments: list, signs: dict, catalog: dict):
        """
            Chevron signs on the outside of sharp curves, pointing into the turn.
        """
        for (start, segment), source in zip(TrackLibraryRacing.segment_starts(track_racing), segments):
            curve = segment.racing_curve_factor
            if abs(curve) < signs['min_curve'] or source.get('curve_signs', True) is False:
                continue

            length = TrackRacing.segment_slices(segment)
            # right curve: outside is the left side, chevrons point right (mirrored sprite)
            x = -signs['x'] if curve > 0 else signs['x']
            for z in range(start - signs['before'], start + int(length * signs['cover']), signs['every']):
                track_racing.append_prop(TrackLibraryRacing.make_prop(signs['sprite'], z, x, catalog, flip=curve > 0))

    @staticmethod
    def add_row(track_racing: TrackRacing, row: dict, catalog: dict):
        """
            One prop every 'every' slices from 'from' to 'to', taking the 'x' list in turn.
        """
        positions = row['x'] if isinstance(row['x'], list) else [row['x']]
        start = row.get('from', 0)
        end = row.get('to', track_racing.get_max_distance())

        for index, z in enumerate(range(start, end, row['every'])):
            x = positions[index % len(positions)]
            track_racing.append_prop(TrackLibraryRacing.make_prop(row['sprite'], z, x, catalog, flip=row.get('flip', False)))

    @staticmethod
    def add_segment_props(track_racing: TrackRacing, segments: list, catalog: dict):
        for (start, _), source in zip(TrackLibraryRacing.segment_starts(track_racing), segments):
            for prop in source.get('props', []):
                track_racing.append_prop(TrackLibraryRacing.make_prop(
                    prop['sprite'], start + prop['at'], prop['x'], catalog, flip=prop.get('flip', False)
                ))

    # -------------------------
    # validation (every problem, with where it is)
    # -------------------------

    @staticmethod
    def validate(data, catalog: dict) -> list:
        """
            Problems found in a track file, one text each ('segment 6, prop 2: unknown sprite ...').
            Segments, props and rows are counted from 1.
        """
        if not isinstance(data, dict):
            return ["the file must hold one JSON object: { ... }"]

        problems = TrackLibraryRacing.check_version(data, "track")
        if len(problems) > 0:
            return problems

        TrackLibraryRacing.ignore_unknown(data, TrackLibraryRacing.TRACK_KEYS, "track")

        for key in ('id', 'name'):
            if key in data and not isinstance(data[key], str):
                problems.append(f"'{key}' must be text in quotes")
        TrackLibraryRacing.check_number(problems, "track", data, 'stage', minimum=1, whole=True)
        TrackLibraryRacing.check_number(problems, "track", data, 'laps', minimum=1, whole=True)

        problems += TrackLibraryRacing.validate_theme(data.get('theme', {}))
        problems += TrackLibraryRacing.validate_start(data.get('start', {}))
        problems += TrackLibraryRacing.validate_curve_signs(data.get('curve_signs', False), catalog)

        segments = data.get('segments')
        if not isinstance(segments, list) or len(segments) == 0:
            problems.append("'segments' is missing or empty: a track needs at least one segment")
            return problems

        for number, segment in enumerate(segments, start=1):
            problems += TrackLibraryRacing.validate_segment(segment, number, catalog)

        rows = data.get('rows', [])
        if not isinstance(rows, list):
            problems.append("'rows' must be a list: [ ... ]")
            return problems

        # rows are checked against the lap length only when every segment length is valid
        lap = None
        if all(isinstance(segment, dict) and TrackLibraryRacing.is_whole(segment.get('length')) and segment['length'] >= 1
               for segment in segments):
            lap = sum(segment['length'] for segment in segments)
        for number, row in enumerate(rows, start=1):
            problems += TrackLibraryRacing.validate_row(row, number, lap, catalog)

        return problems

    @staticmethod
    def validate_theme(theme) -> list:
        if not isinstance(theme, dict):
            return ["'theme' must be an object: { ... }"]

        problems = []
        TrackLibraryRacing.ignore_unknown(theme, TrackLibraryRacing.THEME_KEYS, "theme")

        if 'backdrop' in theme and theme['backdrop'] is not None:
            TrackLibraryRacing.check_asset(problems, "theme", theme, 'backdrop')
        if 'sky' in theme and not TrackLibraryRacing.is_color(theme['sky']):
            problems.append(f"theme: 'sky' must be a color like \"#87ceeb\", got {json.dumps(theme['sky'])}")

        problems += TrackLibraryRacing.validate_colors(theme, "theme")
        return problems

    @staticmethod
    def validate_colors(source: dict, where: str) -> list:
        problems = []
        for key in TrackLibraryRacing.COLOR_KEYS:
            if key not in source:
                continue
            pair = source[key]
            if not isinstance(pair, list) or len(pair) != 2 or not all(TrackLibraryRacing.is_color(color) for color in pair):
                problems.append(f"{where}: '{key}' must be two colors like [\"#007d00\", \"#006400\"], got {json.dumps(pair)}")
        return problems

    @staticmethod
    def validate_start(start) -> list:
        if not isinstance(start, dict):
            return ["'start' must be an object: { ... }"]

        problems = []
        TrackLibraryRacing.ignore_unknown(start, TrackLibraryRacing.START_KEYS, "start")
        if 'gantry' in start:
            TrackLibraryRacing.check_asset(problems, "start", start, 'gantry')
        return problems

    @staticmethod
    def validate_curve_signs(signs, catalog: dict) -> list:
        if signs is False:
            return []
        if signs is True:
            signs = {}
        if not isinstance(signs, dict):
            return ["'curve_signs' must be an object { ... }, true or false"]

        problems = []
        TrackLibraryRacing.ignore_unknown(signs, TrackLibraryRacing.CURVE_SIGNS_KEYS, "curve_signs")

        # the default sprite must be in the catalog too
        sprite = {'sprite': signs.get('sprite', TrackLibraryRacing.CURVE_SIGNS_DEFAULTS['sprite'])}
        TrackLibraryRacing.check_sprite(problems, "curve_signs", sprite, catalog)
        TrackLibraryRacing.check_number(problems, "curve_signs", signs, 'min_curve', minimum=0)
        TrackLibraryRacing.check_number(problems, "curve_signs", signs, 'x')
        TrackLibraryRacing.check_number(problems, "curve_signs", signs, 'before', minimum=0, whole=True)
        TrackLibraryRacing.check_number(problems, "curve_signs", signs, 'cover', minimum=0)
        TrackLibraryRacing.check_number(problems, "curve_signs", signs, 'every', minimum=1, whole=True)
        return problems

    @staticmethod
    def validate_segment(segment, number: int, catalog: dict) -> list:
        where = f"segment {number}"
        if not isinstance(segment, dict):
            return [f"{where}: must be an object {{ ... }}"]
        if isinstance(segment.get('note'), str):
            where = f"{where} ({segment['note']})"

        problems = []
        TrackLibraryRacing.ignore_unknown(segment, TrackLibraryRacing.SEGMENT_KEYS, where)

        TrackLibraryRacing.check_number(problems, where, segment, 'length', required=True, minimum=1, whole=True)
        TrackLibraryRacing.check_number(problems, where, segment, 'width', minimum=TrackLibraryRacing.MIN_WIDTH)
        TrackLibraryRacing.check_number(problems, where, segment, 'curve')
        TrackLibraryRacing.check_number(problems, where, segment, 'hill')

        if 'colors' in segment:
            if isinstance(segment['colors'], dict):
                TrackLibraryRacing.ignore_unknown(segment['colors'], TrackLibraryRacing.COLORS_KEYS, f"{where}, colors")
                problems += TrackLibraryRacing.validate_colors(segment['colors'], f"{where}, colors")
            else:
                problems.append(f"{where}: 'colors' must be an object {{ ... }}")

        if 'curve_signs' in segment and not isinstance(segment['curve_signs'], bool):
            problems.append(f"{where}: 'curve_signs' must be true or false")

        props = segment.get('props', [])
        if not isinstance(props, list):
            problems.append(f"{where}: 'props' must be a list [ ... ]")
            return problems

        length = segment.get('length')
        if not TrackLibraryRacing.is_whole(length):
            length = None
        for prop_number, prop in enumerate(props, start=1):
            problems += TrackLibraryRacing.validate_prop(prop, f"{where}, prop {prop_number}", length, catalog)

        return problems

    @staticmethod
    def validate_prop(prop, where: str, length, catalog: dict) -> list:
        if not isinstance(prop, dict):
            return [f"{where}: must be an object {{ ... }}"]

        problems = []
        TrackLibraryRacing.ignore_unknown(prop, TrackLibraryRacing.PROP_KEYS, where)

        TrackLibraryRacing.check_sprite(problems, where, prop, catalog)
        TrackLibraryRacing.check_number(problems, where, prop, 'at', required=True, minimum=0, whole=True)
        TrackLibraryRacing.check_number(problems, where, prop, 'x', required=True)
        TrackLibraryRacing.check_flag(problems, where, prop, 'flip')

        at = prop.get('at')
        if length is not None and TrackLibraryRacing.is_whole(at) and at >= length:
            problems.append(f"{where}: 'at' is {at}, past the end of its segment (length {length}, so 'at' goes from 0 to {length - 1})")

        return problems

    @staticmethod
    def validate_row(row, number: int, lap, catalog: dict) -> list:
        where = f"row {number}"
        if not isinstance(row, dict):
            return [f"{where}: must be an object {{ ... }}"]
        if isinstance(row.get('note'), str):
            where = f"{where} ({row['note']})"

        problems = []
        TrackLibraryRacing.ignore_unknown(row, TrackLibraryRacing.ROW_KEYS, where)

        TrackLibraryRacing.check_sprite(problems, where, row, catalog)
        TrackLibraryRacing.check_number(problems, where, row, 'every', required=True, minimum=1, whole=True)
        TrackLibraryRacing.check_number(problems, where, row, 'from', minimum=0, whole=True)
        TrackLibraryRacing.check_number(problems, where, row, 'to', minimum=1, whole=True)
        TrackLibraryRacing.check_flag(problems, where, row, 'flip')

        positions = row.get('x')
        if not isinstance(positions, list):
            positions = [positions]
        if 'x' not in row:
            problems.append(f"{where}: 'x' is missing")
        elif len(positions) == 0 or not all(TrackLibraryRacing.is_number(x) for x in positions):
            problems.append(f"{where}: 'x' must be a number or a list of numbers, got {json.dumps(row['x'])}")

        start = row.get('from', 0)
        end = row.get('to', lap)
        if TrackLibraryRacing.is_whole(start) and TrackLibraryRacing.is_whole(end):
            if start >= end:
                problems.append(f"{where}: 'from' ({start}) must be smaller than 'to' ({end})")
            if lap is not None and end > lap:
                problems.append(f"{where}: 'to' is {end}, past the end of the lap ({lap} slices)")

        return problems

    @staticmethod
    def validate_catalog(data) -> list:
        if not isinstance(data, dict):
            return ["the file must hold one JSON object: { ... }"]

        problems = TrackLibraryRacing.check_version(data, "catalog")
        if len(problems) > 0:
            return problems

        TrackLibraryRacing.ignore_unknown(data, TrackLibraryRacing.CATALOG_KEYS, "catalog")

        props = data.get('props')
        if not isinstance(props, dict) or len(props) == 0:
            return ["'props' is missing or empty: it lists the prop types, \"name\": { \"scale\": ..., \"solid\": ... }"]

        for sprite, entry in props.items():
            where = f"prop type '{sprite}'"
            if not isinstance(entry, dict):
                problems.append(f"{where}: must be an object {{ \"scale\": ..., \"solid\": ... }}")
                continue
            TrackLibraryRacing.ignore_unknown(entry, TrackLibraryRacing.CATALOG_PROP_KEYS, where)
            if not assets.exists(sprite):
                problems.append(f"{where}: no image named '{sprite}.png' in assets/")
            TrackLibraryRacing.check_number(problems, where, entry, 'scale', required=True, minimum=0.1)
            if not isinstance(entry.get('solid'), bool):
                problems.append(f"{where}: 'solid' must be true or false")

        return problems

    # -------------------------
    # small checks
    # -------------------------

    @staticmethod
    def check_version(data: dict, where: str) -> list:
        version = data.get('version')
        supported = TrackLibraryRacing.FORMAT_VERSION
        if not TrackLibraryRacing.is_whole(version):
            return [f"{where}: 'version' is missing or not a whole number (this engine reads version {supported})"]
        if version > supported:
            return [f"{where}: 'version' {version} is newer than this engine reads ({supported}); update the engine"]
        if version < 1:
            return [f"{where}: 'version' must be at least 1"]
        return []

    @staticmethod
    def ignore_unknown(data: dict, known: tuple, where: str):
        for key in data:
            if key not in known:
                logging.info(f"{where}: unknown key '{key}' ignored")

    @staticmethod
    def check_number(problems: list, where: str, data: dict, key: str,
                     required: bool = False, minimum: float = None, whole: bool = False):
        if key not in data:
            if required:
                problems.append(f"{where}: '{key}' is missing")
            return

        value = data[key]
        if whole and not TrackLibraryRacing.is_whole(value):
            problems.append(f"{where}: '{key}' must be a whole number, got {json.dumps(value)}")
        elif not TrackLibraryRacing.is_number(value):
            problems.append(f"{where}: '{key}' must be a number, got {json.dumps(value)}")
        elif minimum is not None and value < minimum:
            problems.append(f"{where}: '{key}' must be at least {minimum}, got {value}")

    @staticmethod
    def check_flag(problems: list, where: str, data: dict, key: str):
        if key in data and not isinstance(data[key], bool):
            problems.append(f"{where}: '{key}' must be true or false, got {json.dumps(data[key])}")

    @staticmethod
    def check_sprite(problems: list, where: str, data: dict, catalog: dict):
        sprite = data.get('sprite')
        if sprite is None:
            problems.append(f"{where}: 'sprite' is missing")
        elif not isinstance(sprite, str) or sprite not in catalog:
            known = ', '.join(sorted(catalog))
            problems.append(f"{where}: unknown sprite {json.dumps(sprite)} (tracks/props.json has: {known})")

    @staticmethod
    def check_asset(problems: list, where: str, data: dict, key: str):
        name = data[key]
        if not isinstance(name, str) or not assets.exists(name):
            problems.append(f"{where}: '{key}' {json.dumps(name)} is not an image in assets/")

    @staticmethod
    def is_number(value) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @staticmethod
    def is_whole(value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    @staticmethod
    def is_color(value) -> bool:
        return isinstance(value, str) and TrackLibraryRacing.HEX_COLOR.match(value) is not None
