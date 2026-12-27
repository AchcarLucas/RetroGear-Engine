from src.retrogear.racing.settings_racing import SettingsRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class RaceRacing():
    """
        Race rules for a time trial: countdown, laps, lap and total time, finish, out of fuel.
    """
    STATE_COUNTDOWN = 0
    STATE_RACING = 1
    STATE_FINISHED = 2
    STATE_OUT_OF_FUEL = 3

    STATE_NAMES = ('countdown', 'racing', 'finished', 'out_of_fuel')

    def __init__(self, laps: int = SettingsRacing.RACE_LAPS):
        self.laps = laps
        self.reset()

    def reset(self):
        self.state: int = RaceRacing.STATE_COUNTDOWN
        self.countdown: float = SettingsRacing.COUNTDOWN_TIME
        self.go_timer: float = 0.0
        self.end_timer: float = 0.0

        self.lap: int = 1
        self.lap_time: float = 0.0
        self.total_time: float = 0.0
        self.lap_times: list = []
        self.best_lap = None

        # the car starts behind the line: its first crossing starts lap 1
        self.line_started: bool = False

    @property
    def state_name(self) -> str:
        return RaceRacing.STATE_NAMES[self.state]

    @property
    def racing(self) -> bool:
        return self.state == RaceRacing.STATE_RACING

    @property
    def ended(self) -> bool:
        return self.state in (RaceRacing.STATE_FINISHED, RaceRacing.STATE_OUT_OF_FUEL)

    @property
    def last_lap(self) -> bool:
        return self.lap >= self.laps

    def update(self, delta_time: float):
        if self.state == RaceRacing.STATE_COUNTDOWN:
            self.countdown -= delta_time
            if self.countdown <= 0.0:
                self.countdown = 0.0
                self.state = RaceRacing.STATE_RACING
                self.go_timer = SettingsRacing.GO_TIME
                logging.info("race started")
        elif self.state == RaceRacing.STATE_RACING:
            self.lap_time += delta_time
            self.total_time += delta_time
            self.go_timer = max(0.0, self.go_timer - delta_time)
        else:
            self.end_timer += delta_time

    def cross_line(self):
        """
            The car crossed the start/finish line.
        """
        if self.state != RaceRacing.STATE_RACING:
            return

        if not self.line_started:
            self.line_started = True
            return

        self.lap_times.append(self.lap_time)
        if self.best_lap is None or self.lap_time < self.best_lap:
            self.best_lap = self.lap_time
        logging.info(f"lap {self.lap} time {self.lap_time:.2f}s")

        # the timer keeps showing the last lap after the finish
        if self.lap >= self.laps:
            self.state = RaceRacing.STATE_FINISHED
            logging.info(f"race finished in {self.total_time:.2f}s")
        else:
            self.lap += 1
            self.lap_time = 0.0

    def finish_at(self, total_time: float):
        """
            End the race with this time (estimated), without driving the rest of it.
        """
        if self.state != RaceRacing.STATE_RACING:
            return
        self.total_time = total_time
        self.lap = self.laps
        self.line_started = True
        self.state = RaceRacing.STATE_FINISHED

    def run_out_of_fuel(self):
        if self.state != RaceRacing.STATE_RACING:
            return
        self.state = RaceRacing.STATE_OUT_OF_FUEL
        logging.info("out of fuel")
