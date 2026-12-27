from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class ChampionshipRacing():
    """
        One cup being played: its race, the points and the places of the 20 drivers. No drawing.
        A driver is an 'entry' number for the whole cup: the bots from 0, then the rival (or the
        second human), then the first human. Only the slot a bot starts from changes from race to
        race.
        - cup: the entry of ChampionshipLibraryRacing.load() (name, tracks)
        - number: place of the cup in the menu, from 0
        - results: one dict per race done, entry -> (place, points, finished)
    """
    # hash draws per purpose (second argument of hash01)
    DRAW_STRENGTH = 7000
    DRAW_FORM = 8000

    def __init__(self, cup: dict, number: int, players: int = 1):
        self.cup = cup
        self.number = number
        self.players = players

        self.results: list = []
        # body color of every entry, known once a race is scored
        self.colors: dict = {}

        self.bots: int = SettingsRacing.RACE_CARS - 2
        first = SettingsRacing.RACE_CARS - 1
        self.humans: list = [first - index for index in range(players)]

        logging.info(f"cup: {cup['name']}, {len(cup['tracks'])} races, {players} player(s)")

    @property
    def race(self) -> int:
        """
            The race to drive now, from 0 (the number of races once they are all done).
        """
        return len(self.results)

    @property
    def races(self) -> int:
        return len(self.cup['tracks'])

    @property
    def finished(self) -> bool:
        return self.race >= self.races

    @property
    def track(self) -> dict:
        """
            What the menu knows about the track of the race to drive now.
        """
        return self.cup['tracks'][min(self.race, self.races - 1)]

    def name_of(self, entry: int) -> str:
        if entry in self.humans:
            return "YOU" if self.players == 1 else f"PLAYER {self.humans.index(entry) + 1}"
        if entry >= self.bots:
            return "RIVAL"
        return SettingsRacing.DRIVER_NAMES[entry % len(SettingsRacing.DRIVER_NAMES)]

    # -------------------------
    # grid
    # -------------------------

    def grid_drivers(self, race: int = None) -> list:
        """
            The bot of every grid slot, from the pole. The slots keep their speeds, faster to the
            front; who gets them follows each driver's strength in this cup, give or take its form
            of the day (CUP_FORM places).
        """
        race = self.race if race is None else race
        drivers = list(range(self.bots))
        drivers.sort(key=lambda entry: (MathTools.hash01(self.number + 1, self.DRAW_STRENGTH + entry), entry))
        strength = {entry: place for place, entry in enumerate(drivers)}

        def level(entry: int) -> float:
            form = 2.0 * MathTools.hash01((self.number + 1) * 100 + race, self.DRAW_FORM + entry) - 1.0
            return strength[entry] + SettingsRacing.CUP_FORM * form

        return sorted(drivers, key=lambda entry: (level(entry), entry))

    # -------------------------
    # points
    # -------------------------

    @staticmethod
    def points_for(place: int, finished: bool) -> int:
        """
            Points of a place; a car that ran dry has none, whatever its place.
        """
        if not finished or place > len(SettingsRacing.POINTS):
            return 0
        return SettingsRacing.POINTS[place - 1]

    def score(self, field):
        """
            Take the points of a race where every car has ended (FieldRacing.all_ended).
        """
        if self.finished:
            return
        result = {}
        for place, racer in enumerate(field.standings, start=1):
            finished = racer.race.state == RaceRacing.STATE_FINISHED
            result[racer.entry] = (place, self.points_for(place, finished), finished)
            self.colors[racer.entry] = racer.color
        self.results.append(result)
        logging.info(f"{self.cup['name']} race {self.race}: " + ", ".join(
            f"{self.name_of(entry)} {self.total(entry)}" for entry in self.ranking()[:5]
        ))

    def result_of(self, entry: int, race: int) -> tuple:
        """
            (place, points, finished) of a driver in a race done, or None.
        """
        if not 0 <= race < len(self.results):
            return None
        return self.results[race].get(entry)

    def total(self, entry: int) -> int:
        return sum(result[entry][1] for result in self.results if entry in result)

    def ranking(self) -> list:
        """
            The entries by points. A tie goes to the driver with more wins, then more second places
            and so on, then to the better place in the last race.
        """
        entries = {entry for result in self.results for entry in result}

        def key(entry: int) -> tuple:
            done = [result[entry] for result in self.results if entry in result]
            places = [place for place, _, finished in done if finished]
            counts = tuple(-places.count(place) for place in range(1, SettingsRacing.RACE_CARS + 1))
            return (-self.total(entry), counts, done[-1][0], entry)

        return sorted(entries, key=key)

    def place_of(self, entry: int) -> int:
        """
            Place in the cup so far, or 0 before the first race.
        """
        ranking = self.ranking()
        return ranking.index(entry) + 1 if entry in ranking else 0

    # -------------------------
    # going on
    # -------------------------

    def race_passed(self) -> bool:
        """
            In the last race done, a human finished high enough to stay in the cup. Two players are
            a team: one of them is enough.
        """
        results = [self.result_of(entry, len(self.results) - 1) for entry in self.humans]
        return any(
            result is not None and result[2] and result[0] <= SettingsRacing.RACE_QUALIFY
            for result in results
        )

    def cup_passed(self) -> bool:
        """
            The cup is over and a human is on its podium.
        """
        return self.finished and any(
            0 < self.place_of(entry) <= SettingsRacing.CUP_QUALIFY for entry in self.humans
        )

    # -------------------------
    # debug tools
    # -------------------------

    def fill_results(self, races: int):
        """
            Debug: this many races already done, won by the humans, the bots behind in grid order.
        """
        self.results = []
        for race in range(max(0, min(races, self.races - 1))):
            order = self.humans + [entry for entry in range(self.bots, self.bots + 2) if entry not in self.humans]
            order += self.grid_drivers(race)
            self.results.append({
                entry: (place, self.points_for(place, True), True) for place, entry in enumerate(order, start=1)
            })

    def set_total(self, points: int):
        """
            Debug: the first human's points so far (put in the first race).
        """
        if len(self.results) == 0:
            return
        entry = self.humans[0]
        place, first, finished = self.results[0][entry]
        self.results[0][entry] = (place, first + points - self.total(entry), finished)
