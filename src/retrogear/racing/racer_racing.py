from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class RacerRacing():
    """
        One entrant of a race: its car, its own race (laps, times, finish) and who drives it.
        - driver: a DriverRacing (AI), or None for the human player
        - color: body color suffix of the car sprites (None = the red car)
        - rival: the AI car followed by the bottom half of the split screen
        - grid_index: place on the starting grid (0 = pole); breaks ties in the standings
        - entry: who it is in a championship, the same in every race (the grid place outside one)
        - name: name of a championship bot, or None
    """
    def __init__(self,
                 car: PlayerRacing,
                 race: RaceRacing,
                 driver=None,
                 color: str = None,
                 rival: bool = False,
                 grid_index: int = 0,
                 entry: int = None,
                 name: str = None
        ):
        self.car = car
        self.race = race
        self.driver = driver
        self.color = color
        self.rival = rival
        self.grid_index = grid_index
        self.entry = grid_index if entry is None else entry
        self.name = name

    @property
    def human(self) -> bool:
        return self.driver is None

    def progress(self, length: int) -> float:
        """
            Race distance in slices: negative on the grid (behind the line), then laps done * length + z
            (after the finish the lap count stays at the last lap, but all laps are done).
        """
        if not self.race.line_started:
            return self.car.z - length

        laps_done = self.race.lap if self.race.state == RaceRacing.STATE_FINISHED else self.race.lap - 1
        return laps_done * length + self.car.z

    def __repr__(self):
        who = "human" if self.human else ("rival" if self.rival else "bot")
        return f"RacerRacing({who}, grid={self.grid_index}, color={self.color}, z={self.car.z:.1f}, x={self.car.x:.2f})"
