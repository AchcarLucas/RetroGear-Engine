from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.segment_racing import SegmentRacing
from src.retrogear.racing.prop_racing import PropRacing
from src.retrogear.racing.settings_racing import SettingsRacing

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
        Hand-made tracks: segments, props and backdrop.
    """

    # stage 1 (green hills): (length, width factor, curve factor, elevation factor)
    GREEN_HILLS_SEGMENTS = (
        (30, 1.35, 0.0, 0.0),
        (20, 1.35, 0.25, 0.0),
        (15, 1.35, 0.0, 0.5),
        (15, 1.35, 0.0, -0.5),
        (25, 1.35, -0.45, 0.0),
        (20, 1.35, 0.0, 0.0),
        (20, 1.35, 0.7, 0.0),
        (10, 1.35, 0.0, 0.0),
        (15, 1.35, -0.35, 0.3),
        (15, 1.35, 0.35, -0.3),
        (12, 1.35, 0.0, 0.4),
        (13, 1.35, 0.0, -0.4),
        (30, 1.35, 0.5, 0.0),
        (20, 1.35, 0.0, 0.0),
        (15, 1.35, -0.3, 0.0),
        (25, 1.35, 0.55, 0.0),
        (25, 1.35, 0.0, 0.0),
    )

    # curves at least this sharp get chevron signs on the outside
    CHEVRON_MIN_CURVE = 0.35

    @staticmethod
    def make_prop(sprite: str, z: int, x: float, flip: bool = False) -> PropRacing:
        """
            Prop of a type listed in SettingsRacing.PROP_TYPES, with its hit width from the sprite bounds.
        """
        scale, solid = SettingsRacing.PROP_TYPES[sprite]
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
    def make_gantry(z: int) -> PropRacing:
        return PropRacing(
            sprite='gantry_start',
            z=z,
            x=0.0,
            kind=PropRacing.KIND_GANTRY
        )

    @staticmethod
    def segment_starts(track: TrackRacing) -> list:
        """
            (start z, segment) for every node segment.
        """
        starts = []
        z = 0
        for segment in track.get_list_racing_segments():
            starts.append((z, segment))
            z += segment.racing_length * SettingsRacing.DISTANCE_PER_LENGTH
        return starts

    @staticmethod
    def add_chevrons(track: TrackRacing):
        """
            Chevron signs on the outside of sharp curves, pointing into the turn.
        """
        for start, segment in TrackLibraryRacing.segment_starts(track):
            curve = segment.racing_curve_factor
            if abs(curve) < TrackLibraryRacing.CHEVRON_MIN_CURVE:
                continue

            length = segment.racing_length * SettingsRacing.DISTANCE_PER_LENGTH
            # right curve: outside is the left side, chevrons point right (mirrored sprite)
            x = -1.4 if curve > 0 else 1.4
            for z in range(start - 40, start + int(length * 0.6), 25):
                track.append_prop(TrackLibraryRacing.make_prop('sign', z, x, flip=curve > 0))

    @staticmethod
    def add_trees(track: TrackRacing):
        length = track.get_max_distance()
        distances = (1.7, 2.1, 2.5)

        for index, z in enumerate(range(40, length - 20, 30)):
            side = 1 if index % 2 == 0 else -1
            x = side * distances[index % 3]
            track.append_prop(TrackLibraryRacing.make_prop('tree_model_1', z, x))

        # denser wood on the second hill
        for z in range(1860, 2100, 20):
            track.append_prop(TrackLibraryRacing.make_prop('tree_model_1', z, -2.2))
            track.append_prop(TrackLibraryRacing.make_prop('tree_model_1', z + 10, 2.2))

    @staticmethod
    def add_grass(track: TrackRacing):
        length = track.get_max_distance()
        for index, z in enumerate(range(20, length - 10, 35)):
            side = -1 if index % 2 == 0 else 1
            track.append_prop(TrackLibraryRacing.make_prop('grass_model_1', z, side * 1.3))

    @staticmethod
    def add_obstacles(track: TrackRacing):
        # warning signs before each group of obstacles
        track.append_prop(TrackLibraryRacing.make_prop('sign_warning', 1080, 1.45))
        track.append_prop(TrackLibraryRacing.make_prop('sign_warning', 2420, 1.45))

        # cones on the straight before the sharp right curve
        for z in (1150, 1160, 1170):
            track.append_prop(TrackLibraryRacing.make_prop('cone', z, -0.45))
        for z in (1200, 1210):
            track.append_prop(TrackLibraryRacing.make_prop('cone', z, 0.45))

        # stones on the straight after the long right curve
        track.append_prop(TrackLibraryRacing.make_prop('stone', 2480, 0.3))
        track.append_prop(TrackLibraryRacing.make_prop('stone', 2540, -0.5))
        track.append_prop(TrackLibraryRacing.make_prop('stone', 2560, 0.55))

    @staticmethod
    def make_green_hills() -> TrackRacing:
        """
            Stage 1: green hills, about one minute per lap.
        """
        track = TrackRacing()

        for length, width_factor, curve_factor, elevation_factor in TrackLibraryRacing.GREEN_HILLS_SEGMENTS:
            track.append(SegmentRacing(
                racing_length=length,
                racing_width_factor=width_factor,
                racing_curve_factor=curve_factor,
                racing_elevation_factor=elevation_factor
            ))

        track.backdrop = 'landscape_1'

        track.append_prop(TrackLibraryRacing.make_gantry(0))
        TrackLibraryRacing.add_chevrons(track)
        TrackLibraryRacing.add_trees(track)
        TrackLibraryRacing.add_grass(track)
        TrackLibraryRacing.add_obstacles(track)

        logging.info(
            f"track green hills: {len(track.get_list_racing_segments())} segments, "
            f"{track.get_max_distance()} subsegments, {track.count_props()} props"
        )

        return track
