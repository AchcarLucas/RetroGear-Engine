from src.retrogear.racing.championship_library_racing import ChampionshipLibraryRacing
from src.retrogear.racing.championship_racing import ChampionshipRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class FlowRacing():
    """
        Which screen is on, and the choices made on the way to a race. No drawing (MenuRender)
        and no race logic: update() reads the menu keys and answers with a command for the engine.
        - direct: the game opened in the race (START_SCREEN=race), ENTER restarts it; the title
          ends this mode
        - players, cars, manuals: one entry per human (car = index in SettingsRacing.CARS)
        - championship: the cup being played, or None (START_SCREEN=race has none)
        - history: the cups finished since the title, as (name, best place of the humans)
    """
    SCREEN_TITLE = 0
    SCREEN_PLAYERS = 1
    SCREEN_CAR = 2
    SCREEN_CUP = 3
    SCREEN_RACE = 4
    SCREEN_RESULTS = 5
    # the race fades to black and the other cars finish it, on the way to the results
    SCREEN_ENDING = 6
    # the rest of a cup: its four tracks (before every race), the points, the winner, and the end
    # of the last cup
    SCREEN_CUP_TRACKS = 7
    SCREEN_STANDINGS = 8
    SCREEN_WINNER = 9
    SCREEN_ALL_CUPS = 10

    # screens that only make sense with a cup being played
    CUP_SCREENS = (SCREEN_CUP_TRACKS, SCREEN_STANDINGS, SCREEN_WINNER)

    # where ESC goes from the screens that have a way back
    BACK = {
        SCREEN_PLAYERS: SCREEN_TITLE,
        SCREEN_CAR: SCREEN_PLAYERS,
        SCREEN_CUP: SCREEN_CAR,
        SCREEN_CUP_TRACKS: SCREEN_CUP,
        SCREEN_ALL_CUPS: SCREEN_TITLE,
    }

    # commands for the engine
    START = 'start'
    RESTART = 'restart'
    QUIT = 'quit'

    TITLE_OPTIONS = ('START', 'QUIT')
    PLAYERS_OPTIONS = ('1 PLAYER', '2 PLAYERS')
    PAUSE_OPTIONS = ('RESUME', 'RESTART', 'TITLE')
    # in a cup a race cannot be driven again
    CUP_PAUSE_OPTIONS = ('RESUME', 'QUIT CUP')

    def __init__(self, track: str, direct: bool = False):
        self.direct = direct

        self.players: int = 1
        self.cars: list = [0, 1]
        self.manuals: list = [False, False]
        self.track: str = track

        # cups for the menu, read when they are first needed, and the one chosen
        self.cups: list = []
        self.cup: int = 0
        self.championship: ChampionshipRacing = None
        self.history: list = []

        self.paused: bool = False
        # seconds since the ending began (its fade)
        self.ending_time: float = 0.0
        # human choosing a car (0 = player 1)
        self.chooser: int = 0
        self.cursor: int = 0
        self.screen: int = FlowRacing.SCREEN_RACE if direct else FlowRacing.SCREEN_TITLE

    @property
    def in_race(self) -> bool:
        return self.screen == FlowRacing.SCREEN_RACE

    @property
    def running(self) -> bool:
        return self.in_race and not self.paused

    @property
    def ending(self) -> bool:
        return self.screen == FlowRacing.SCREEN_ENDING

    @property
    def fading(self) -> bool:
        """
            True while the race can still be seen through the fade.
        """
        return self.ending and self.ending_time < SettingsRacing.ENDING_FADE

    @property
    def options(self) -> tuple:
        """
            Options of a screen that is a plain list, or an empty tuple.
        """
        if self.paused:
            return FlowRacing.PAUSE_OPTIONS if self.championship is None else FlowRacing.CUP_PAUSE_OPTIONS
        return {
            FlowRacing.SCREEN_TITLE: FlowRacing.TITLE_OPTIONS,
            FlowRacing.SCREEN_PLAYERS: FlowRacing.PLAYERS_OPTIONS,
        }.get(self.screen, ())

    # -------------------------
    # moving between screens
    # -------------------------

    def go(self, screen: int):
        self.screen = screen
        self.paused = False
        self.cursor = 0
        self.ending_time = 0.0

        if screen in FlowRacing.CUP_SCREENS and self.championship is None:
            self.start_cup()

        if screen == FlowRacing.SCREEN_TITLE:
            # from here on the menus lead the game, also when it opened straight in a race
            self.direct = False
            self.championship = None
            self.history = []
        elif screen == FlowRacing.SCREEN_PLAYERS:
            self.cursor = self.players - 1
        elif screen == FlowRacing.SCREEN_CAR:
            self.chooser = 0
            self.cursor = self.cars[0]
        elif screen == FlowRacing.SCREEN_CUP:
            self.load_cups()
            self.championship = None
            self.cursor = self.cup

    def pause(self):
        self.paused = True
        self.cursor = 0

    def load_cups(self):
        if len(self.cups) == 0:
            self.cups = ChampionshipLibraryRacing.load()

    # -------------------------
    # cups
    # -------------------------

    @property
    def last_cup(self) -> bool:
        return self.cup >= len(self.cups) - 1

    def start_cup(self):
        """
            A new championship with the chosen cup: nobody has points yet.
        """
        self.load_cups()
        self.championship = ChampionshipRacing(self.cups[self.cup], number=self.cup, players=self.players)

    def end_cup(self):
        """
            The points are final: note the best human place for the last screen.
        """
        places = [self.championship.place_of(entry) for entry in self.championship.humans]
        self.history.append((self.championship.cup['name'], min(places)))
        self.go(FlowRacing.SCREEN_WINNER)

    def next_cup(self):
        """
            On from the winner screen: the title, the next cup, or the end of them all.
        """
        if not self.championship.cup_passed():
            self.go(FlowRacing.SCREEN_TITLE)
        elif self.last_cup:
            self.go(FlowRacing.SCREEN_ALL_CUPS)
        else:
            self.cup += 1
            self.start_cup()
            self.go(FlowRacing.SCREEN_CUP_TRACKS)

    # -------------------------
    # keys
    # -------------------------

    def update(self, menu_input):
        """
            Apply the menu keys pressed since the last step. Returns START, RESTART, QUIT or None.
        """
        vertical = int(menu_input.consume('menu_down')) - int(menu_input.consume('menu_up'))
        horizontal = int(menu_input.consume('menu_right')) - int(menu_input.consume('menu_left'))
        confirm = menu_input.consume('menu_confirm')
        back = menu_input.consume('menu_back')

        # nothing skips the ending: every car needs its place and its time
        if self.ending:
            return None

        if back:
            return self.go_back()

        if len(self.options) > 0:
            # a vertical list: the steering keys do nothing
            self.cursor = (self.cursor + vertical) % len(self.options)
        elif self.screen == FlowRacing.SCREEN_CAR:
            self.move_car(horizontal)
            if vertical != 0:
                self.manuals[self.chooser] = not self.manuals[self.chooser]
        elif self.screen == FlowRacing.SCREEN_CUP:
            self.cursor = (self.cursor + vertical + horizontal) % len(self.cups)

        return self.confirm() if confirm else None

    def car_taken(self, car: int) -> bool:
        """
            Player 2 cannot take player 1's car.
        """
        return self.chooser == 1 and car == self.cars[0]

    def move_car(self, step: int):
        if step == 0:
            return
        count = len(SettingsRacing.CARS)
        self.cursor = (self.cursor + step) % count
        if self.car_taken(self.cursor):
            self.cursor = (self.cursor + step) % count

    def confirm(self):
        if self.paused:
            return self.confirm_pause()

        if self.screen == FlowRacing.SCREEN_TITLE:
            if self.cursor == 1:
                return FlowRacing.QUIT
            self.go(FlowRacing.SCREEN_PLAYERS)

        elif self.screen == FlowRacing.SCREEN_PLAYERS:
            self.players = self.cursor + 1
            self.go(FlowRacing.SCREEN_CAR)

        elif self.screen == FlowRacing.SCREEN_CAR:
            self.cars[self.chooser] = self.cursor
            if self.chooser == 0 and self.players > 1:
                self.chooser = 1
                self.cursor = self.cars[1]
                if self.car_taken(self.cursor):
                    self.cursor = (self.cursor + 1) % len(SettingsRacing.CARS)
            else:
                self.go(FlowRacing.SCREEN_CUP)

        elif self.screen == FlowRacing.SCREEN_CUP:
            self.cup = self.cursor
            self.start_cup()
            self.go(FlowRacing.SCREEN_CUP_TRACKS)

        elif self.screen == FlowRacing.SCREEN_CUP_TRACKS:
            self.track = self.championship.track['track']
            self.go(FlowRacing.SCREEN_RACE)
            return FlowRacing.START

        elif self.screen == FlowRacing.SCREEN_RESULTS:
            stays = self.championship is not None and self.championship.race_passed()
            self.go(FlowRacing.SCREEN_STANDINGS if stays else FlowRacing.SCREEN_TITLE)

        elif self.screen == FlowRacing.SCREEN_STANDINGS:
            if self.championship.finished:
                self.end_cup()
            else:
                self.go(FlowRacing.SCREEN_CUP_TRACKS)

        elif self.screen == FlowRacing.SCREEN_WINNER:
            self.next_cup()

        elif self.screen == FlowRacing.SCREEN_ALL_CUPS:
            self.go(FlowRacing.SCREEN_TITLE)

        return None

    def confirm_pause(self):
        """
            Resume first, leave last; RESTART only outside a cup.
        """
        option = self.options[self.cursor]
        self.paused = False
        if option == self.PAUSE_OPTIONS[1]:
            return FlowRacing.RESTART
        if option != self.PAUSE_OPTIONS[0]:
            self.go(FlowRacing.SCREEN_TITLE)
        return None

    def go_back(self):
        """
            ESC: one screen back in the menus. Once a cup has begun it asks before leaving it, and
            the screens after a race only go forward.
        """
        if self.paused:
            self.paused = False
        elif self.screen == FlowRacing.SCREEN_TITLE:
            return FlowRacing.QUIT
        elif self.screen == FlowRacing.SCREEN_CAR and self.chooser == 1:
            self.chooser = 0
            self.cursor = self.cars[0]
        elif self.screen == FlowRacing.SCREEN_CUP_TRACKS and self.championship.race > 0:
            self.pause()
        elif self.screen in FlowRacing.BACK:
            self.go(FlowRacing.BACK[self.screen])
        return None
