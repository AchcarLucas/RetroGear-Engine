from src.retrogear.racing.track_library_racing import TrackLibraryRacing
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
        - direct: the game opened in the race (START_SCREEN=race), ENTER restarts it
        - players, cars, manuals: one entry per human (car = index in SettingsRacing.CARS)
    """
    SCREEN_TITLE = 0
    SCREEN_PLAYERS = 1
    SCREEN_CAR = 2
    SCREEN_TRACK = 3
    SCREEN_RACE = 4
    SCREEN_RESULTS = 5

    # commands for the engine
    START = 'start'
    RESTART = 'restart'
    QUIT = 'quit'

    TITLE_OPTIONS = ('START', 'QUIT')
    PLAYERS_OPTIONS = ('1 PLAYER', '2 PLAYERS')
    PAUSE_OPTIONS = ('RESUME', 'RESTART', 'TITLE')
    RESULTS_OPTIONS = ('AGAIN', 'CARS', 'TITLE')

    def __init__(self, track: str, direct: bool = False):
        self.direct = direct

        self.players: int = 1
        self.cars: list = [0, 1]
        self.manuals: list = [False, False]
        self.track: str = track

        # tracks for the menu, read when it is first needed
        self.tracks: list = []

        self.paused: bool = False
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
    def options(self) -> tuple:
        """
            Options of a screen that is a plain list, or an empty tuple.
        """
        if self.paused:
            return FlowRacing.PAUSE_OPTIONS
        return {
            FlowRacing.SCREEN_TITLE: FlowRacing.TITLE_OPTIONS,
            FlowRacing.SCREEN_PLAYERS: FlowRacing.PLAYERS_OPTIONS,
            FlowRacing.SCREEN_RESULTS: FlowRacing.RESULTS_OPTIONS,
        }.get(self.screen, ())

    # -------------------------
    # moving between screens
    # -------------------------

    def go(self, screen: int):
        self.screen = screen
        self.paused = False
        self.cursor = 0

        if screen == FlowRacing.SCREEN_PLAYERS:
            self.cursor = self.players - 1
        elif screen == FlowRacing.SCREEN_CAR:
            self.chooser = 0
            self.cursor = self.cars[0]
        elif screen == FlowRacing.SCREEN_TRACK:
            self.load_tracks()
            names = [info['track'] for info in self.tracks]
            self.cursor = names.index(self.track) if self.track in names else 0

    def pause(self):
        self.paused = True
        self.cursor = 0

    def load_tracks(self):
        """
            Tracks by stage; the one from .env TRACK is listed even when it lives outside tracks/.
        """
        if len(self.tracks) > 0:
            return
        names = TrackLibraryRacing.list_tracks()
        if self.track not in names:
            names.append(self.track)
        infos = [TrackLibraryRacing.track_info(name) for name in names]
        self.tracks = sorted((info for info in infos if info is not None), key=lambda info: (info['stage'], info['name']))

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

        if back:
            return self.go_back()

        if len(self.options) > 0:
            # the results options sit side by side; in a vertical list the steering keys do nothing
            step = horizontal if self.screen == FlowRacing.SCREEN_RESULTS else vertical
            self.cursor = (self.cursor + step) % len(self.options)
        elif self.screen == FlowRacing.SCREEN_CAR:
            self.move_car(horizontal)
            if vertical != 0:
                self.manuals[self.chooser] = not self.manuals[self.chooser]
        elif self.screen == FlowRacing.SCREEN_TRACK:
            self.cursor = (self.cursor + vertical + horizontal) % len(self.tracks)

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
                self.go(FlowRacing.SCREEN_TRACK)

        elif self.screen == FlowRacing.SCREEN_TRACK:
            self.track = self.tracks[self.cursor]['track']
            self.go(FlowRacing.SCREEN_RACE)
            return FlowRacing.START

        elif self.screen == FlowRacing.SCREEN_RESULTS:
            if self.cursor == 0:
                self.go(FlowRacing.SCREEN_RACE)
                return FlowRacing.START
            self.go(FlowRacing.SCREEN_CAR if self.cursor == 1 else FlowRacing.SCREEN_TITLE)

        return None

    def confirm_pause(self):
        if self.cursor == 2:
            self.go(FlowRacing.SCREEN_TITLE)
            return None
        restart = self.cursor == 1
        self.paused = False
        return FlowRacing.RESTART if restart else None

    def go_back(self):
        if self.paused:
            self.paused = False
        elif self.screen == FlowRacing.SCREEN_TITLE:
            return FlowRacing.QUIT
        elif self.screen == FlowRacing.SCREEN_CAR and self.chooser == 1:
            self.chooser = 0
            self.cursor = self.cars[0]
        elif self.screen == FlowRacing.SCREEN_RESULTS:
            self.go(FlowRacing.SCREEN_TITLE)
        else:
            self.go(self.screen - 1)
        return None
