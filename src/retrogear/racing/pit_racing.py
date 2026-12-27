from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class PitAreaRacing():
    """
        The pit of a track, on the road itself: from 'at' for 'length' slices, a line of barrel
        stacks runs along a lane line near the 'side' edge (TrackLibraryRacing places them), and
        the PIT_LANES outer lanes behind it are the pit: cars stop in the outer one and drive
        in and out on the inner one.
        - side: -1 left / +1 right
        - lanes: lane count of the road along the pit (at least PIT_MIN_LANES)
    """
    def __init__(self, at: int, length: int, side: int = 1, lanes: int = SettingsRacing.PIT_MIN_LANES):
        self.at = at
        self.length = length
        self.side = side
        self.lanes = lanes

    @property
    def end(self) -> int:
        return self.at + self.length

    @property
    def lane_width(self) -> float:
        return 2.0 / self.lanes

    @property
    def barrier_x(self) -> float:
        """
            Lane line under the barrels (lane units).
        """
        return self.side * (1.0 - SettingsRacing.PIT_LANES * self.lane_width)

    @property
    def stop_x(self) -> float:
        """
            Center of the outer pit lane, where cars stop.
        """
        return self.side * (1.0 - 0.5 * self.lane_width)

    @property
    def travel_x(self) -> float:
        """
            Center of the inner pit lane, beside the barrels, where cars drive in and out.
        """
        return self.side * (1.0 - (SettingsRacing.PIT_LANES - 0.5) * self.lane_width)

    @property
    def keep_off_x(self) -> float:
        """
            Cars not going in keep their center below this (times 'side'): the pit lanes and the
            lane beside the barrels are left free.
        """
        return 1.0 - (SettingsRacing.PIT_LANES + 0.75) * self.lane_width

    def contains(self, z: float) -> bool:
        return self.at <= z < self.end

    def in_lane(self, z: float, x: float) -> bool:
        """
            True for a car whose center is behind the barrels, along the pit.
        """
        return self.contains(z) and x * self.side > abs(self.barrier_x)

class PitRacing():
    """
        Pit stop of one car, once per visit (the car has to leave the pit before the next one).
        - enter: a human's car ('guided') is taken in as soon as it is behind the barrels, at any
          speed: the pit brakes it and moves it over to the stop lane. The AI brakes and moves over
          on its own, so its cars go straight to the next step.
        - roll in: from here on the stop is seen from above (PitRender). The car rolls slowly into
          its box.
        - service: the car stays put while the tank fills, until the driver accelerates: a new
          press, or the key still held from the way in once the tank is full.
        - roll out: the car pulls away slowly, then the driver has it back, on the road.
    """
    STATE_NONE = 0
    STATE_SERVICE = 1
    STATE_ENTER = 2
    STATE_ROLL_IN = 3
    STATE_ROLL_OUT = 4

    # the slow speeds of the roll in and of the roll out (subsegments per second): over
    # PIT_ROLL_SLICES in their time, with the braking and the pull away beside the box
    ROLL_FACTOR = 1.0 / (1.0 - SettingsRacing.PIT_ROLL_EASE / 2)
    ROLL_IN_SPEED = ROLL_FACTOR * SettingsRacing.PIT_ROLL_SLICES / SettingsRacing.PIT_ROLL_IN_TIME
    ROLL_OUT_SPEED = ROLL_FACTOR * SettingsRacing.PIT_ROLL_SLICES / SettingsRacing.PIT_ROLL_OUT_TIME

    def __init__(self, area: PitAreaRacing = None, guided: bool = False):
        self.area = area
        self.guided = guided
        self.reset()

    def reset(self):
        self.state: int = PitRacing.STATE_NONE
        self.stops: int = 0
        self.service_time: float = 0.0
        # seconds since the car started to roll into the box, or out of it
        self.roll_time: float = 0.0
        # accelerate must be let go during the service before a press counts
        self.released: bool = False
        # served during this visit to the pit
        self.served: bool = False

    @property
    def active(self) -> bool:
        """
            True while the pit has the car.
        """
        return self.state != PitRacing.STATE_NONE

    @property
    def serving(self) -> bool:
        return self.state == PitRacing.STATE_SERVICE

    @property
    def leaving(self) -> bool:
        return self.state == PitRacing.STATE_ROLL_OUT

    @property
    def in_scene(self) -> bool:
        """
            True while the stop is seen from above, from the roll in to the roll out.
        """
        return self.state in (PitRacing.STATE_ROLL_IN, PitRacing.STATE_SERVICE, PitRacing.STATE_ROLL_OUT)

    @property
    def travel(self) -> float:
        """
            Where the car is in the scene: -1 where it comes in, 0 in the box, +1 where it leaves.
        """
        if self.state == PitRacing.STATE_ROLL_IN:
            return -PitRacing.rolled(1.0 - self.roll_time / SettingsRacing.PIT_ROLL_IN_TIME)
        if self.state == PitRacing.STATE_ROLL_OUT:
            return PitRacing.rolled(self.roll_time / SettingsRacing.PIT_ROLL_OUT_TIME)
        return 0.0

    @staticmethod
    def rolled(share: float) -> float:
        """
            Share of the way from the box covered after this share of the time (the roll in is
            the same way backwards).
        """
        ease = SettingsRacing.PIT_ROLL_EASE
        if share < ease:
            return PitRacing.ROLL_FACTOR * share * share / (2 * ease)
        return PitRacing.ROLL_FACTOR * (share - ease / 2)

    @staticmethod
    def roll_speed(share: float) -> float:
        """
            Share of the slow speed the car has at that moment.
        """
        return MathTools.clamp_range(share / SettingsRacing.PIT_ROLL_EASE, 0.0, 1.0)

    def try_enter(self, car):
        """
            Take in a car that is behind the barrels with room in its tank: a guided one at once,
            another one when it is slow enough to roll into its box.
        """
        if self.area is None or self.active:
            return

        if not self.area.in_lane(car.z, car.x):
            self.served = False
            return
        if self.served or car.fuel >= 1.0:
            return

        if self.guided:
            self.state = PitRacing.STATE_ENTER
            logging.info(f"into the pit at z={car.z:.1f}, {car.speed_kmh} km/h")
        elif car.speed <= PitRacing.ROLL_IN_SPEED:
            self.start_roll_in()

    def start_roll_in(self):
        self.state = PitRacing.STATE_ROLL_IN
        self.roll_time = 0.0

    def start_service(self, car):
        self.state = PitRacing.STATE_SERVICE
        self.served = True
        self.stops += 1
        self.service_time = 0.0
        self.released = False
        car.speed = 0.0
        car.manual_gear = 1
        logging.info(f"pit stop {self.stops} at z={car.z:.1f}: fuel {car.fuel:.2f}")

    def release(self):
        self.state = PitRacing.STATE_NONE

    def update(self, car, delta_time: float, accelerate: bool):
        """
            One step of a car the pit has taken in: its driver only decides when to leave.
        """
        car.steer = 0
        car.nitro_timer = 0.0
        car.accelerating = False
        car.braking = False

        if self.state == PitRacing.STATE_ENTER:
            self.drive_in(car, delta_time)
        elif self.state == PitRacing.STATE_ROLL_IN:
            self.roll_in(car, delta_time)
        elif self.state == PitRacing.STATE_SERVICE:
            self.serve(car, delta_time, accelerate)
        else:
            self.roll_out(car, delta_time)

    def to_stop_lane(self, car, delta_time: float) -> bool:
        """
            Steer to the stop lane. Returns True once the car is on it.
        """
        offset = self.area.stop_x - car.x
        shift = SettingsRacing.STEER_RATE * delta_time
        arrived = abs(offset) <= shift
        if arrived:
            car.x = self.area.stop_x
        else:
            car.steer = MathTools.sign(offset)
            car.x += car.steer * shift
        car.offroad = abs(car.x) > SettingsRacing.OFFROAD_LIMIT
        return arrived

    def drive_in(self, car, delta_time: float):
        """
            Brake as hard as a driver would, down to the speed of the roll in, on the way to the
            stop lane.
        """
        in_stop_lane = self.to_stop_lane(car, delta_time)

        if car.speed > PitRacing.ROLL_IN_SPEED:
            car.braking = True
            car.speed = max(PitRacing.ROLL_IN_SPEED, car.speed - SettingsRacing.BRAKE_DECELERATION * delta_time)
        elif in_stop_lane:
            self.start_roll_in()

    def roll_in(self, car, delta_time: float):
        self.to_stop_lane(car, delta_time)
        self.roll_time += delta_time
        car.braking = True
        car.speed = PitRacing.ROLL_IN_SPEED * self.roll_speed(1.0 - self.roll_time / SettingsRacing.PIT_ROLL_IN_TIME)

        if self.roll_time >= SettingsRacing.PIT_ROLL_IN_TIME:
            self.start_service(car)

    def serve(self, car, delta_time: float, accelerate: bool):
        if not accelerate:
            self.released = True

        self.service_time += delta_time
        car.speed = 0.0
        car.fuel = min(1.0, car.fuel + SettingsRacing.PIT_FUEL_RATE * delta_time)

        go = accelerate and (self.released or car.fuel >= 1.0)
        if go and self.service_time >= SettingsRacing.PIT_MIN_TIME:
            self.state = PitRacing.STATE_ROLL_OUT
            self.roll_time = 0.0
            logging.info(f"pit left after {self.service_time:.1f}s with fuel {car.fuel:.2f}")

    def roll_out(self, car, delta_time: float):
        self.roll_time += delta_time
        car.accelerating = True
        car.speed = PitRacing.ROLL_OUT_SPEED * self.roll_speed(self.roll_time / SettingsRacing.PIT_ROLL_OUT_TIME)

        if self.roll_time >= SettingsRacing.PIT_ROLL_OUT_TIME:
            self.release()
