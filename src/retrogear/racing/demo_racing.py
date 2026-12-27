from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.track_library_racing import TrackLibraryRacing
from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.racer_racing import RacerRacing
from src.retrogear.racing.field_racing import FieldRacing
from src.retrogear.racing.driver_racing import DriverRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class DemoRacing():
    """
        The race shown behind the menus: one car to follow ('star') and a few others around it,
        all driven by the AI with the same cars, drivers and physics as a race.
        It goes on for as long as the menus are open: no laps to finish, no fuel used, no pit, and
        a car left behind is put back ahead of the star, out of sight.
    """
    # the demo's track; a game without it shows the track chosen in .env
    TRACK = 'red_dunes'
    # where the star starts: a few seconds before the sharp curve
    START_Z = 1660

    SPEED_CAP = 0.97
    BOTS = 8

    # slices between the cars at the start, how far behind a car is put back ahead,
    # and how far ahead (past the last visible slice)
    SPACING = 13
    BEHIND = 40
    AHEAD = SettingsRacing.MAX_VISIBLE_SLICE_Z + 8
    AHEAD_SPREAD = 40

    # seconds between two nitros of the star
    NITRO_TIME = 14.0

    def __init__(self, default_track: str):
        track = self.pick_track(default_track)
        logging.info(f"menu demo on {track}")

        # its own copy of the track, changed for the demo
        self.racing_track: TrackRacing = TrackLibraryRacing.load(track)
        self.racing_track.laps = 10 ** 6
        self.racing_track.fuel_use = 0.0
        self.racing_track.pit = None
        self.length: int = self.racing_track.get_max_distance()

        self.star = RacerRacing(car=PlayerRacing(self.racing_track), race=RaceRacing(laps=self.racing_track.laps))
        self.star_driver = DriverRacing(seed=0, speed_cap=self.SPEED_CAP, rival=True)
        self.nitro_timer: float = self.NITRO_TIME

        self.field_racing = FieldRacing(self.racing_track, [self.star])
        self.field_racing.keep_bots(self.BOTS)

        # hash draws made so far, for the lanes and places of the cars put back ahead
        self.draws: int = 0
        self.start()

    @classmethod
    def pick_track(cls, default_track: str) -> str:
        if cls.TRACK in TrackLibraryRacing.list_tracks() and TrackLibraryRacing.track_info(cls.TRACK) is not None:
            return cls.TRACK
        return default_track

    def draw(self, racer: RacerRacing) -> float:
        self.draws += 1
        return MathTools.hash01(racer.grid_index + 1, self.draws)

    def start(self):
        """
            Everybody already racing at full speed, the others spread ahead of the star.
        """
        for racer in self.field_racing.racers:
            racer.race.state = RaceRacing.STATE_RACING
            racer.race.line_started = True

        car = self.star.car
        car.z = float(self.START_Z % self.length)
        car.x = 0.0
        car.speed = self.SPEED_CAP * SettingsRacing.MAX_SPEED

        for index, racer in enumerate(self.field_racing.others(self.star), start=1):
            self.place(racer, gap=index * self.SPACING)

    def place(self, racer: RacerRacing, gap: float):
        """
            Put a car 'gap' slices ahead of the star, on any lane, at its cruise speed.
        """
        car = racer.car
        car.z = (self.star.car.z + gap) % self.length
        centers = TrackRacing.lane_centers(self.racing_track.get_racing_sub_segment(car.z).racing_width_factor)
        car.x = centers[int(self.draw(racer) * len(centers))]
        car.speed = racer.driver.speed_cap * SettingsRacing.MAX_SPEED
        racer.driver.target_x = None

    def update(self, delta_time: float):
        """
            One simulation step: the star, the others, then the cars left behind.
        """
        self.nitro_timer -= delta_time
        if self.nitro_timer <= 0.0:
            self.nitro_timer = self.NITRO_TIME
            self.star.car.nitro_left = SettingsRacing.NITRO_COUNT

        self.star.race.update(delta_time)
        inputs = self.star_driver.inputs(self.star, self.field_racing, delta_time)
        self.star.car.update(delta_time, active=True, **inputs)

        self.field_racing.update(delta_time)
        self.recycle()

    def recycle(self):
        for racer in self.field_racing.others(self.star):
            gap = MathTools.wrap_delta(self.star.car.z, racer.car.z, self.length)
            if gap < -self.BEHIND or gap > self.AHEAD + 2 * self.AHEAD_SPREAD:
                self.place(racer, gap=self.AHEAD + self.AHEAD_SPREAD * self.draw(racer))
