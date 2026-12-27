from collections import deque

from src.retrogear.racing.flow_racing import FlowRacing
from src.retrogear.racing.pit_racing import PitRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting sound manager
sounds = locator.get_locator('sounds')

class EngineSoundRacing():
    """
        The engine of one car at this moment: color, rpm step, volume (0 to 1) and pan.
    """
    def __init__(self, color: str, step: int, volume: float, pan: float):
        self.color = color
        self.step = step
        self.volume = volume
        self.pan = pan

class CarEarsRacing():
    """
        What was already heard of one human's car: the counters of the last step.
    """
    def __init__(self, racer, position: int):
        self.racer = racer
        self.gear: int = racer.car.gear
        self.nitro_left: int = racer.car.nitro_left
        self.hits: int = racer.car.hits
        self.bumps: int = racer.car.bumps
        self.braking: bool = False
        self.dry: bool = False
        self.low_fuel: bool = False
        self.pit_called: bool = False
        self.full: bool = False
        self.lap: int = racer.race.lap
        self.position: int = position
        # slices to every other car, by racer
        self.gaps: dict = {}
        # seconds until the same sound may play again, by name
        self.waits: dict = {}

class SoundRacing():
    """
        Decides what should sound; SoundRender plays it. It only reads the race and the screens and
        never writes to them, so a race is the same with and without sound.
        - events: (name, pan) of the short sounds not played yet
        - engines, loops: the long sounds of this moment ({key: (name, volume, pan)})
        - music: the song wanted now, or None; held: it waits where it is (pause)
        - jingle: a short tune to play once
    """
    # old events are dropped when nothing plays them (captures)
    MAX_EVENTS = 24

    MUSIC_TITLE = 'title'
    MUSIC_CUP = 'cup'
    MUSIC_WINNER = 'winner'

    JINGLE_FINISH = 'jingle_finish'
    JINGLE_QUALIFIED = 'jingle_qualified'
    JINGLE_OUT = 'jingle_out'

    CUP_MUSIC_SCREENS = (FlowRacing.SCREEN_CUP_TRACKS, FlowRacing.SCREEN_RESULTS, FlowRacing.SCREEN_STANDINGS)
    WINNER_MUSIC_SCREENS = (FlowRacing.SCREEN_WINNER, FlowRacing.SCREEN_ALL_CUPS)

    def __init__(self, flow: FlowRacing):
        self.flow = flow
        self.events = deque(maxlen=self.MAX_EVENTS)
        self.event_count: int = 0
        self.jingle: str = None
        self.engines: list = []
        self.loops: dict = {}
        self.screen: int = flow.screen
        self.start(None, None)

    def start(self, racing_track, field_racing):
        """
            Listen to a new race.
        """
        self.racing_track = racing_track
        self.field_racing = field_racing
        self.time: float = 0.0
        self.event_count = 0
        self.events.clear()
        self.jingle = None
        self.count: int = 0
        self.started: bool = False
        self.over: bool = False
        self.humans = field_racing.humans if field_racing is not None else []
        self.ears = [CarEarsRacing(racer, field_racing.position_of(racer)) for racer in self.humans]

    def add(self, name: str, pan: float = 0.0):
        self.events.append((name, pan))
        self.event_count += 1
        logging.info(f"sound: {name}")

    def pan_of(self, index: int) -> float:
        """
            Alone the player is in the middle; with two, one on each side.
        """
        if len(self.humans) < 2:
            return 0.0
        return SettingsRacing.SOUND_PLAYER_PAN * (1 if index == 1 else -1)

    def add_once(self, ears: CarEarsRacing, name: str, pan: float):
        """
            A sound that one car cannot repeat right away.
        """
        if ears.waits.get(name, 0.0) > 0.0:
            return
        ears.waits[name] = SettingsRacing.SOUND_REPEAT
        self.add(name, pan)

    # -------------------------
    # music
    # -------------------------

    @property
    def music(self):
        """
            The song wanted now. In a race it starts at GO and ends with the last human.
        """
        flow = self.flow
        if flow.ending:
            return None
        if flow.in_race:
            return self.racing_track.music if self.started and not self.over else None
        if flow.base_screen in self.CUP_MUSIC_SCREENS:
            return self.MUSIC_CUP
        if flow.base_screen in self.WINNER_MUSIC_SCREENS:
            return self.MUSIC_WINNER
        return self.MUSIC_TITLE

    @property
    def held(self) -> bool:
        return self.flow.in_race and self.flow.paused

    @property
    def music_number(self) -> int:
        """
            For the capture scripts: stage of the song, 0 for the music of the menus, -1 for none.
        """
        music = self.music
        if music is None or not sounds.has_music(music):
            return -1
        return self.racing_track.music_stage if self.flow.in_race else 0

    # -------------------------
    # menus
    # -------------------------

    def update_menu(self):
        """
            After a step of the menus: the sound of the key pressed, and of a screen that opened.
        """
        if self.flow.cue is not None:
            self.add(self.flow.cue)

        opened = self.flow.screen != self.screen
        self.screen = self.flow.screen
        if opened and self.screen == FlowRacing.SCREEN_RESULTS and self.flow.championship is not None:
            self.jingle = self.JINGLE_QUALIFIED if self.flow.championship.race_passed() else self.JINGLE_OUT
            self.add('points')

        if not self.flow.running:
            self.engines = []
            self.loops = {}

    # -------------------------
    # race
    # -------------------------

    def update(self, delta_time: float):
        """
            After a step of the race.
        """
        self.time += delta_time
        self.screen = self.flow.screen
        self.update_start()

        for index, ears in enumerate(self.ears):
            pan = self.pan_of(index)
            for name in ears.waits:
                ears.waits[name] = max(0.0, ears.waits[name] - delta_time)
            self.update_car(ears, pan)
            self.update_race(ears, pan)
            self.update_pit(ears, pan)
            self.update_passing(ears, pan)

        self.update_end()
        self.engines = self.engines_now()
        self.loops = self.loops_now()

    def update_start(self):
        """
            One beep for each number of the countdown, then GO.
        """
        race = self.humans[0].race
        if race.state == RaceRacing.STATE_COUNTDOWN:
            count = MathTools.ceil(race.countdown)
            if count != self.count:
                self.add('countdown')
            self.count = count
        elif not self.started:
            self.started = True
            self.add('go')

    def update_end(self):
        """
            The tune of the end, once the last human has finished or run dry.
        """
        if self.over or not all(racer.race.ended for racer in self.humans):
            return
        self.over = True
        finished = any(racer.race.state == RaceRacing.STATE_FINISHED for racer in self.humans)
        self.jingle = self.JINGLE_FINISH if finished else self.JINGLE_OUT

    def update_car(self, ears: CarEarsRacing, pan: float):
        car = ears.racer.car
        racing = ears.racer.race.racing

        if car.gear != ears.gear and racing and not car.pit.active:
            self.add_once(ears, 'gear', pan)
        ears.gear = car.gear

        if car.nitro_left < ears.nitro_left:
            self.add('nitro', pan)
        ears.nitro_left = car.nitro_left

        if car.hits > ears.hits:
            self.add_once(ears, 'hit', pan)
        ears.hits = car.hits

        if car.bumps > ears.bumps:
            self.add_once(ears, 'bump', pan)
        ears.bumps = car.bumps

        fast = car.speed_ratio > SettingsRacing.SOUND_BRAKE_SPEED
        if car.braking and not ears.braking and fast and racing:
            self.add_once(ears, 'brake', pan)
        ears.braking = car.braking

        dry = car.fuel <= 0.0
        if dry and not ears.dry and racing:
            self.add('engine_dying', pan)
        ears.dry = dry

    def update_race(self, ears: CarEarsRacing, pan: float):
        """
            Laps, places and fuel, at the moments the HUD shows them.
        """
        car = ears.racer.car
        race = ears.racer.race

        if race.lap > ears.lap and race.racing and race.last_lap:
            self.add('final_lap', pan)
        ears.lap = race.lap

        position = self.field_racing.position_of(ears.racer)
        if position != ears.position and race.racing and race.go_timer <= 0.0 and not car.pit.active:
            self.add_once(ears, 'place_won' if position < ears.position else 'place_lost', pan)
        ears.position = position

        low = car.fuel < SettingsRacing.FUEL_WARNING
        if low and not ears.low_fuel and race.racing:
            self.add('low_fuel', pan)
        ears.low_fuel = low

    def update_pit(self, ears: CarEarsRacing, pan: float):
        car = ears.racer.car
        area = self.racing_track.pit
        if area is None:
            return

        near = 0.0 < area.at - car.z < SettingsRacing.PIT_CALL_DISTANCE
        if near and not ears.pit_called and ears.racer.race.racing and car.needs_pit(ears.racer.race):
            self.add('pit_call', pan)
            ears.pit_called = True
        elif not near:
            ears.pit_called = False

        full = car.pit.state == PitRacing.STATE_SERVICE and car.fuel >= 1.0
        if full and not ears.full:
            self.add('tank_full', pan)
        ears.full = full

    def gap_to(self, racer, other) -> float:
        """
            Slices from one car to another along the track, the short way around the lap.
        """
        length = self.racing_track.get_max_distance()
        return (other.car.z - racer.car.z + length / 2) % length - length / 2

    def update_passing(self, ears: CarEarsRacing, pan: float):
        """
            A rush of air when a car goes by, on the side it is on.
        """
        racer = ears.racer
        for other in self.field_racing.racers:
            if other is racer:
                continue
            gap = self.gap_to(racer, other)
            before = ears.gaps.get(other, gap)
            ears.gaps[other] = gap
            passed = before * gap < 0.0 and abs(gap - before) < SettingsRacing.CAR_LENGTH
            quick = abs(other.car.speed - racer.car.speed) >= SettingsRacing.SOUND_PASS_SPEED
            if passed and quick and racer.race.racing:
                side = MathTools.clamp_range(other.car.x - racer.car.x, -1.0, 1.0) * SettingsRacing.SOUND_PASS_PAN
                self.add_once(ears, 'whoosh', MathTools.clamp_range(pan + side, -1.0, 1.0))

    # -------------------------
    # long sounds
    # -------------------------

    def engines_now(self) -> list:
        """
            The humans' engines; alone, the rival's too when it is near.
        """
        engines = [self.engine_of(racer, 1.0, self.pan_of(index)) for index, racer in enumerate(self.humans)]
        if len(self.humans) == 1:
            rival = self.field_racing.rival
            distance = abs(self.gap_to(self.humans[0], rival))
            near = 1.0 - distance / SettingsRacing.SOUND_RIVAL_DISTANCE
            engines.append(self.engine_of(rival, max(0.0, near) * SettingsRacing.SOUND_RIVAL_VOLUME, 0.0))
        return engines

    def engine_of(self, racer, volume: float, pan: float) -> EngineSoundRacing:
        car = racer.car
        race = racer.race

        if car.fuel <= 0.0:
            volume = 0.0
        elif race.state == RaceRacing.STATE_FINISHED:
            # the car drives away from the camera, which stays at the line
            volume *= max(0.0, 1.0 - race.end_timer / SettingsRacing.SOUND_LEAVE_TIME)
        if not car.accelerating:
            volume *= SettingsRacing.SOUND_COAST_VOLUME

        last = SettingsRacing.ENGINE_STEPS - 1
        top = last - SettingsRacing.ENGINE_NITRO_STEPS
        low = SettingsRacing.ENGINE_RPM_LOW
        step = MathTools.clamp_range((car.rpm_ratio - low) / (1.0 - low), 0.0, 1.0) * top
        # over the top speed (a nitro) it goes on up; at a steady speed it never holds one single tone
        over = car.speed_ratio / car.spec.top_speed - 1.0
        step += MathTools.clamp_range(over / (SettingsRacing.NITRO_SPEED_FACTOR - 1.0), 0.0, 1.0) * SettingsRacing.ENGINE_NITRO_STEPS
        if MathTools.hash01(racer.grid_index, int(self.time / SettingsRacing.ENGINE_WANDER_TIME)) < SettingsRacing.ENGINE_WANDER:
            step -= 1

        return EngineSoundRacing(racer.color or 'red', MathTools.clamp_range(int(round(step)), 0, last), volume, pan)

    def loops_now(self) -> dict:
        loops = {'ambience': (self.racing_track.ambience, 1.0, 0.0)}
        for index, racer in enumerate(self.humans):
            car = racer.car
            pan = self.pan_of(index)
            if car.skidding:
                share = min(1.0, car.skid_time / SettingsRacing.SOUND_SQUEAL_TIME)
                loops[f'squeal_{index}'] = ('squeal', 1.0 - share * (1.0 - SettingsRacing.SOUND_SQUEAL_VOLUME), pan)
            if car.offroad and car.speed > 0.0:
                loops[f'grass_{index}'] = ('grass', min(1.0, 0.3 + car.speed_ratio), pan)
            if car.nitro_active:
                loops[f'nitro_{index}'] = ('nitro_burn', 1.0, pan)
            if car.pit.serving and car.fuel < 1.0:
                loops[f'pit_{index}'] = ('refuel', 1.0, pan)
        return loops
