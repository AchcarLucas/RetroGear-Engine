import json
import re

from pathlib import Path

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.segment_racing import SegmentRacing
from src.retrogear.racing.segment_colors_racing import SegmentColorsRacing
from src.retrogear.racing.prop_racing import PropRacing
from src.retrogear.racing.pit_racing import PitAreaRacing
from src.retrogear.racing.settings_racing import SettingsRacing
from src.retrogear.utils.color_palette import ColorPalette
from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

# getting sound manager
sounds = locator.get_locator('sounds')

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
    # the cups (ChampionshipLibraryRacing)
    CHAMPIONSHIPS_FILE = "championships.json"

    # newest file format this loader reads
    FORMAT_VERSION = 1

    # song of a track without the key 'music'
    DEFAULT_MUSIC = "green_hills"

    # narrowest road a segment may have (width factor)
    MIN_WIDTH = 0.5

    # automatic chevron signs on sharp curves; keys missing from 'curve_signs' take these
    CURVE_SIGNS_DEFAULTS = {'sprite': 'sign', 'min_curve': 0.35, 'x': 1.5, 'before': 40, 'cover': 1.0, 'every': 5}

    # theme color key -> SegmentColorsRacing arguments for its two alternating bands
    COLOR_KEYS = {
        'grass': ('glass_color_a', 'glass_color_b'),
        'road': ('road_color_a', 'road_color_b'),
        'kerb': ('lane_border_color_a', 'lane_border_color_b'),
    }

    HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

    # known keys at each level of a file ('note' is free text anywhere); others are logged and ignored
    TRACK_KEYS = ('version', 'id', 'name', 'stage', 'laps', 'theme', 'start', 'curve_signs', 'segments', 'rows',
                  'fuel_use', 'pit', 'music', 'note')
    THEME_KEYS = ('backdrop', 'sky', 'night', 'grass', 'road', 'kerb', 'lane', 'ambience', 'note')
    COLORS_KEYS = ('grass', 'road', 'kerb', 'note')
    PIT_KEYS = ('at', 'length', 'side', 'note')
    PIT_SIDES = {'left': -1, 'right': 1}
    PIT_SIGN = 'sign_pit'
    PIT_BARREL = 'barrel_stack'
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
            if file.name not in (TrackLibraryRacing.CATALOG_FILE, TrackLibraryRacing.CHAMPIONSHIPS_FILE)
        )

    @staticmethod
    def track_info(track: str) -> dict:
        """
            What a menu shows about a track, without building it, or None for a file with problems.
        """
        path = TrackLibraryRacing.track_path(track)
        data = TrackLibraryRacing.read_json(path)
        if len(TrackLibraryRacing.validate(data, TrackLibraryRacing.load_catalog())) > 0:
            logging.info(f"track left out of the menu, it has problems: {path}")
            return None
        return {
            'track': track,
            'name': data.get('name', data.get('id', 'untitled')),
            'stage': data.get('stage', 0),
            'laps': data.get('laps', SettingsRacing.RACE_LAPS),
            'pit': 'pit' in data,
            'night': data.get('theme', {}).get('night', False),
            'length': sum(segment['length'] for segment in data['segments']),
            'curves': TrackLibraryRacing.count_curves(data['segments']),
        }

    @staticmethod
    def stage_of(track: str) -> int:
        """
            Stage of a track by its id (a song has the name of its track), 0 when there is none.
        """
        path = TrackLibraryRacing.TRACKS_DIR / f"{track}.json"
        return TrackLibraryRacing.read_json(path).get('stage', 0) if path.is_file() else 0

    @staticmethod
    def count_curves(segments: list) -> int:
        """
            Curves of a lap: segments that follow one another to the same side are one curve.
        """
        sides = [MathTools.sign(segment.get('curve', 0)) for segment in segments]
        return sum(1 for index, side in enumerate(sides) if side != 0 and side != sides[index - 1])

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
            track_racing.sky = TrackLibraryRacing.parse_sky(theme['sky'])
        track_racing.night = theme.get('night', False)
        track_racing.ambience = theme.get('ambience')
        track_racing.music = data.get('music', TrackLibraryRacing.DEFAULT_MUSIC)
        track_racing.music_stage = TrackLibraryRacing.stage_of(track_racing.music)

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

        track_racing.fuel_use = data.get('fuel_use', 1.0)
        if 'pit' in data:
            TrackLibraryRacing.add_pit(track_racing, data['pit'], catalog)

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
            Copy of 'base' with the colors found in 'source' (theme or segment 'colors').
        """
        values = {name: getattr(base, name) for pair in TrackLibraryRacing.COLOR_KEYS.values() for name in pair}
        for key, (name_a, name_b) in TrackLibraryRacing.COLOR_KEYS.items():
            if key in source:
                values[name_a] = TrackLibraryRacing.parse_color(source[key][0])
                values[name_b] = TrackLibraryRacing.parse_color(source[key][1])
        values['lane_color'] = TrackLibraryRacing.parse_color(source['lane']) if 'lane' in source else base.lane_color
        return SegmentColorsRacing(**values)

    @staticmethod
    def parse_color(text: str) -> tuple:
        return tuple(int(text[index:index + 2], 16) for index in (1, 3, 5))

    @staticmethod
    def parse_sky(sky) -> tuple:
        """
            One color, or a (top, horizon) pair of colors.
        """
        if isinstance(sky, list):
            return tuple(TrackLibraryRacing.parse_color(color) for color in sky)
        return TrackLibraryRacing.parse_color(sky)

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
    def add_pit(track_racing: TrackRacing, pit: dict, catalog: dict):
        """
            The pit, on the road: a line of barrel stacks along the lane line nearest its side, every
            PIT_BARREL_GAP slices over its whole length, and a row of signs on that side announcing
            it, every PIT_SIGN_EVERY slices from PIT_SIGN_BEFORE slices before it to its start. The
            barrels and the signs are placed when their prop types are in the catalog (logged
            otherwise, since the pit can't be seen without them).
        """
        for name in (TrackLibraryRacing.PIT_SIGN, TrackLibraryRacing.PIT_BARREL):
            if name not in catalog:
                logging.info(f"pit: prop type '{name}' is not in tracks/props.json, the pit has no '{name}'")

        side = TrackLibraryRacing.PIT_SIDES[pit.get('side', 'right')]
        width = track_racing.get_racing_sub_segment(pit['at']).racing_width_factor
        lanes = len(TrackRacing.lane_centers(width))
        area = PitAreaRacing(at=pit['at'], length=pit['length'], side=side, lanes=lanes)
        track_racing.pit = area

        if TrackLibraryRacing.PIT_SIGN in catalog:
            sign_x = side * SettingsRacing.PIT_SIGN_X
            for z in range(area.at - SettingsRacing.PIT_SIGN_BEFORE, area.at, SettingsRacing.PIT_SIGN_EVERY):
                track_racing.append_prop(TrackLibraryRacing.make_prop(TrackLibraryRacing.PIT_SIGN, z, sign_x, catalog))

        if TrackLibraryRacing.PIT_BARREL in catalog:
            for z in range(area.at, area.end + 1, SettingsRacing.PIT_BARREL_GAP):
                track_racing.append_prop(TrackLibraryRacing.make_prop(TrackLibraryRacing.PIT_BARREL, z, area.barrier_x, catalog))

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
            Chevron signs on the outside of sharp curves, pointing into the turn: a row from
            'before' slices ahead of the curve over a share of it ('cover', 1 for all of it).
            Sharp segments in a row to the same side are one curve, announced once.
        """
        starts = TrackLibraryRacing.segment_starts(track_racing)
        # side each segment bends to where it gets signs (0 where it does not)
        sides = []
        for (_, segment), source in zip(starts, segments):
            curve = segment.racing_curve_factor
            signed = abs(curve) >= signs['min_curve'] and source.get('curve_signs', True) is not False
            sides.append(MathTools.sign(curve) if signed else 0)

        for index, (start, segment) in enumerate(starts):
            side = sides[index]
            if side == 0:
                continue

            # the lap is a loop: the segment before the first one is the last one
            before = 0 if sides[index - 1] == side else signs['before']
            covered = int(TrackRacing.segment_slices(segment) * signs['cover'])
            # right curve: outside is the left side, chevrons point right (mirrored sprite)
            for z in range(start - before, start + covered, signs['every']):
                track_racing.append_prop(TrackLibraryRacing.make_prop(signs['sprite'], z, -side * signs['x'], catalog, flip=side > 0))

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

        if data.get('music') is not None and not TrackLibraryRacing.is_known(data['music'], sounds.has_music):
            problems.append(f"track: 'music' {json.dumps(data['music'])} is not a song in assets/music/")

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
        if 'fuel_use' in data:
            TrackLibraryRacing.check_number(problems, "track", data, 'fuel_use', minimum=0)
        if all(isinstance(segment, dict) and TrackLibraryRacing.is_whole(segment.get('length')) and segment['length'] >= 1
               for segment in segments):
            lap = sum(segment['length'] for segment in segments)
        if 'pit' in data:
            problems += TrackLibraryRacing.validate_pit(data['pit'], lap, segments)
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
        if 'sky' in theme and not TrackLibraryRacing.is_color(theme['sky']) and not TrackLibraryRacing.is_color_pair(theme['sky']):
            problems.append(f"theme: 'sky' must be a color like \"#87ceeb\", or two (top, horizon), got {json.dumps(theme['sky'])}")
        if 'lane' in theme and not TrackLibraryRacing.is_color(theme['lane']):
            problems.append(f"theme: 'lane' must be a color like \"#ffffff\", got {json.dumps(theme['lane'])}")
        TrackLibraryRacing.check_flag(problems, "theme", theme, 'night')
        if theme.get('ambience') is not None and not TrackLibraryRacing.is_known(theme['ambience'], sounds.has_effect):
            problems.append(f"theme: 'ambience' {json.dumps(theme['ambience'])} is not a sound in assets/sounds/")

        problems += TrackLibraryRacing.validate_colors(theme, "theme")
        return problems

    @staticmethod
    def validate_colors(source: dict, where: str) -> list:
        problems = []
        for key in TrackLibraryRacing.COLOR_KEYS:
            if key not in source:
                continue
            pair = source[key]
            if not TrackLibraryRacing.is_color_pair(pair):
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
    def validate_pit(pit, lap, segments: list) -> list:
        if not isinstance(pit, dict):
            return ["'pit' must be an object: { ... }"]

        problems = []
        TrackLibraryRacing.ignore_unknown(pit, TrackLibraryRacing.PIT_KEYS, "pit")
        TrackLibraryRacing.check_number(problems, "pit", pit, 'at', required=True, minimum=0, whole=True)
        TrackLibraryRacing.check_number(problems, "pit", pit, 'length', required=True,
                                        minimum=SettingsRacing.PIT_MIN_LENGTH, whole=True)
        if pit.get('side', 'right') not in TrackLibraryRacing.PIT_SIDES:
            problems.append(f"pit: 'side' must be \"left\" or \"right\", got {json.dumps(pit['side'])}")

        if len(problems) == 0 and lap is not None and pit['at'] + pit['length'] >= lap:
            problems.append(f"pit: it must end before the lap does ('at' + 'length' = {pit['at'] + pit['length']}, "
                            f"the lap is {lap} slices)")
        elif len(problems) == 0 and lap is not None:
            problems += TrackLibraryRacing.validate_pit_lanes(pit, lap, segments)
        return problems

    @staticmethod
    def validate_pit_lanes(pit, lap: int, segments: list) -> list:
        """
            From PIT_LEAD slices before the pit to its end, the road keeps one lane count of at least
            PIT_MIN_LANES (the pit lane, the lane beside the barrels and the racing lanes).
        """
        first = pit['at'] - SettingsRacing.PIT_LEAD
        last = pit['at'] + pit['length']
        windows = [(max(0, first), last)]
        if first < 0:
            windows.append((first + lap, lap))

        counts = {}
        start = 0
        for number, segment in enumerate(segments, start=1):
            end = start + segment['length']
            width = segment.get('width', 1.0)
            if TrackLibraryRacing.is_number(width) and any(start < high and low < end for low, high in windows):
                counts[number] = (len(TrackRacing.lane_centers(width)), width)
            start = end

        problems = []
        for number, (lanes, width) in counts.items():
            if lanes < SettingsRacing.PIT_MIN_LANES:
                problems.append(f"pit: the road needs at least {SettingsRacing.PIT_MIN_LANES} lanes "
                                f"('width' {(SettingsRacing.PIT_MIN_LANES - 1) // 2}.0 or more) "
                                f"from {SettingsRacing.PIT_LEAD} slices before 'at' to the end of the pit; "
                                f"segment {number} has {lanes} ('width' {width})")
                return problems
        if len(set(lanes for lanes, _ in counts.values())) > 1:
            problems.append(f"pit: the road must keep the same number of lanes from {SettingsRacing.PIT_LEAD} slices "
                            f"before 'at' to the end of the pit (segments {', '.join(str(number) for number in counts)})")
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
    def is_known(value, exists) -> bool:
        return isinstance(value, str) and exists(value)

    @staticmethod
    def is_number(value) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @staticmethod
    def is_whole(value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    @staticmethod
    def is_color(value) -> bool:
        return isinstance(value, str) and TrackLibraryRacing.HEX_COLOR.match(value) is not None

    @staticmethod
    def is_color_pair(value) -> bool:
        return isinstance(value, list) and len(value) == 2 and all(TrackLibraryRacing.is_color(color) for color in value)
