from src.retrogear.utils.math_tools import MathTools
from src.retrogear.utils.color_palette import ColorPalette

from typing import List

from src.retrogear.racing.segment_racing import SegmentRacing, SubSegmentRacing
from src.retrogear.racing.settings_racing import SettingsRacing
from src.retrogear.racing.prop_racing import PropRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class TrackRacing():
    def __init__(self):
        """
            - 'racing_segment' refers to the node segments of the track
            - 'racing_track' refers to the full segments of the track, including the sub-segments between the node segments
        """
        self.segments_racing = []
        self.subsegments_racing = []

        # roadside props by subsegment index (kept here, not in SegmentObjectsRacing)
        self.props_racing = {}

        # horizon backdrop asset name (None = sky only)
        self.backdrop = None

        # from the track file: display name, laps per race, sky (a color or a (top, horizon) pair)
        # and night (a pool of light under each car, in place of its shadow)
        self.name = 'untitled'
        self.laps = SettingsRacing.RACE_LAPS
        self.sky = ColorPalette.SKY
        self.night = False

        # song of the race and its stage (None = no music), and the background loop (None = none)
        self.music = None
        self.music_stage = 0
        self.ambience = None

        # fuel consumption multiplier, and the pit strip (PitAreaRacing, None = no pit)
        self.fuel_use = 1.0
        self.pit = None

        # road width the camera and the cars are drawn against, per slice (built on first use)
        self.view_widths = None

    @staticmethod
    def segment_slices(segment_racing: SegmentRacing) -> int:
        """
            Number of subsegments (slices) a node segment spans.
        """
        return round(segment_racing.racing_length * SettingsRacing.DISTANCE_PER_LENGTH)

    @staticmethod
    def lane_lines(width_factor: float) -> int:
        """
            Dashed lane lines of a road: two per whole unit of width, at least two.
        """
        return 2 * max(1, int(width_factor))

    @staticmethod
    def lane_centers(width_factor: float) -> List[float]:
        """
            Lane positions x (-1 left edge, +1 right edge) of the painted lanes, left to right.
        """
        count = TrackRacing.lane_lines(width_factor) + 1
        return [-1.0 + (2 * index + 1) / count for index in range(count)]

    def append(self, segment_racing: SegmentRacing):
        self.segments_racing.append(segment_racing)
        for _ in range(TrackRacing.segment_slices(segment_racing)):
            self.subsegments_racing.append(SubSegmentRacing.from_parent(segment_racing))
        self.view_widths = None

    def view_width_factor(self, distance) -> float:
        """
            Width factor the camera and the cars are drawn against at this distance: the road's
            own width, except within WIDTH_EASE slices of a step to another width, where it eases
            from one to the other on the wider side of the step. A car keeps its lane x (relative
            to the road edges), so without this it would jump sideways when the road steps.
        """
        if self.view_widths is None:
            self.view_widths = self.build_view_widths()
        return self.view_widths[MathTools.floor(distance) % len(self.view_widths)]

    def build_view_widths(self) -> List[float]:
        widths = [subsegment.racing_width_factor for subsegment in self.subsegments_racing]
        count = len(widths)
        span = SettingsRacing.WIDTH_EASE + 1

        views = []
        for index in range(count):
            behind = [widths[(index - step) % count] for step in range(span)]
            ahead = [widths[(index + step) % count] for step in range(span)]
            if min(behind) == max(behind) and min(ahead) == max(ahead):
                views.append(widths[index])
            else:
                # before a narrowing the mean ahead is the smaller, after a widening the mean behind
                views.append(min(sum(behind), sum(ahead)) / span)
        return views

    def append_prop(self, prop_racing: PropRacing):
        """
            Add a prop; its z wraps around the track length.
        """
        if len(self.subsegments_racing) == 0:
            return
        prop_racing.z = int(prop_racing.z) % len(self.subsegments_racing)
        self.props_racing.setdefault(prop_racing.z, []).append(prop_racing)

    def get_props_at(self, distance) -> List[PropRacing]:
        """
            Props on the subsegment at this distance (with lap wrap).
        """
        if len(self.subsegments_racing) == 0:
            return []
        return self.props_racing.get(MathTools.floor(distance) % len(self.subsegments_racing), [])

    def count_props(self) -> int:
        return sum(len(props) for props in self.props_racing.values())

    def get_list_racing_segments(self) -> List[SegmentRacing]:
        return self.segments_racing
    
    def get_list_racing_subsegments(self) -> List[SubSegmentRacing]:
        return self.subsegments_racing
    
    def get_racing_sub_segment(self, distance) -> SubSegmentRacing:
        return self.subsegments_racing[MathTools.floor(distance) % len(self.subsegments_racing)]
    
    def get_max_distance(self) -> int:
        return len(self.subsegments_racing)

    def __repr__(self):
        text = "Racing Segment:\n"
        for i, segment in enumerate(self.segments_racing):
            text += \
            f" - segment {i:06.0f}: \t \
            length={segment.racing_length:06.0f}, \t \
            width_factor={segment.racing_width_factor:05.3f}, \
            curve_factor={segment.racing_curve_factor:05.3f}, \
            elevation_factor={segment.racing_elevation_factor:05.3f}\n"

        distance = 0

        text += "Racing SubSegment:\n"
        for i, subsegment in enumerate(self.subsegments_racing):
            text += \
            f" - subsegment {i:06.0f}: \t \
            distance={distance:04.0f}, \t \
            length={subsegment.racing_length:04.0f}, \t \
            width_factor={subsegment.racing_width_factor:05.3f}, \
            curve_factor={subsegment.racing_curve_factor:05.3f}, \
            elevation_factor={subsegment.racing_elevation_factor:05.3f}\n"

            distance += 1

        return text