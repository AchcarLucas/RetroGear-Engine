import math

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.segment_racing import SubSegmentRacing
from src.retrogear.racing.car_spec_racing import CarSpecRacing
from src.retrogear.racing.pit_racing import PitRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class PlayerRacing():
    """
        The car model: speed, lane position, fuel, nitro and collisions.
        The player drives one with the keys; the AI drivers (DriverRacing) drive the others
        with the same inputs, so every car follows the same physics.
        - z: car position on the track (subsegments, wraps every lap)
        - x: lane position (-1 left road edge, +1 right road edge)
        - speed: subsegments per second
        - spec: the chosen car (the balanced one by default)
        - manual: True with the manual gearbox
        - guided: the pit drives the car in by itself (the humans' cars; the AI stops on its own)
    """
    def __init__(self,
                 racing_track: TrackRacing,
                 spec: CarSpecRacing = None,
                 manual: bool = False,
                 guided: bool = False
        ):
        self.racing_track = racing_track
        self.spec = spec if spec is not None else SettingsRacing.CARS[0]
        self.manual = manual
        self.pit = PitRacing(racing_track.pit, guided=guided)
        self.reset()

    def reset(self):
        self.z: float = float(self.racing_track.get_max_distance() - SettingsRacing.START_BEHIND_LINE)
        self.x: float = 0.0
        self.speed: float = 0.0
        self.fuel: float = 1.0

        self.nitro_left: int = SettingsRacing.NITRO_COUNT
        self.nitro_timer: float = 0.0

        self.hits: int = 0
        self.invulnerable_timer: float = 0.0

        # car-vs-car contacts (apart from prop hits)
        self.bumps: int = 0
        self.bump_timer: float = 0.0
        self.spark_timer: float = 0.0
        # side of the car that hit something (-1 left, +1 right)
        self.last_hit_side: int = 0

        self.offroad: bool = False
        self.steer: int = 0
        # side the car is drawn turning to (-1 left, 0 straight, +1 right)
        self.turn: int = 0
        # tire smoke of a strong curve: seconds since it began and seconds left of it
        self.skid_time: float = 0.0
        self.skid_timer: float = 0.0
        self.accelerating: bool = False
        self.braking: bool = False

        # gear chosen by the driver (manual gearbox only)
        self.manual_gear: int = 1

        self.pit.reset()

    @property
    def segment(self) -> SubSegmentRacing:
        return self.racing_track.get_racing_sub_segment(distance=self.z)

    @property
    def nitro_active(self) -> bool:
        return self.nitro_timer > 0.0

    @property
    def skidding(self) -> bool:
        # only a car drawn turning smokes
        return self.skid_timer > 0.0 and self.turn != 0

    @property
    def speed_ratio(self) -> float:
        return self.speed / SettingsRacing.MAX_SPEED

    @property
    def speed_kmh(self) -> int:
        return int(round(self.speed_ratio * SettingsRacing.TOP_SPEED_KMH))

    @property
    def gear(self) -> int:
        return self.gear_and_rpm()[0]

    @property
    def rpm_ratio(self) -> float:
        return self.gear_and_rpm()[1]

    def gear_and_rpm(self) -> tuple:
        """
            Automatic gearbox: gear from speed bands, rpm inside the band.
            Manual gearbox: the chosen gear, rpm from its own band (low when the gear is too high).
        """
        ratios = SettingsRacing.GEAR_SPEED_RATIOS
        ratio = MathTools.clamp_range(self.speed_ratio / self.spec.top_speed, 0.0, 1.0)

        if self.manual:
            gear = self.manual_gear
            if ratio >= ratios[gear - 1]:
                band = MathTools.clamp_range(MathTools.normalize(ratio, ratios[gear - 1], ratios[gear]), 0.0, 1.0)
                return gear, SettingsRacing.RPM_MIN + (1.0 - SettingsRacing.RPM_MIN) * band
            return gear, SettingsRacing.RPM_MIN * ratio / ratios[gear - 1]

        for gear in range(1, len(ratios)):
            if ratio <= ratios[gear]:
                band = MathTools.normalize(ratio, ratios[gear - 1], ratios[gear])
                return gear, SettingsRacing.RPM_MIN + (1.0 - SettingsRacing.RPM_MIN) * band

        return len(ratios) - 1, 1.0

    def road_half_width_world(self, distance: float) -> float:
        segment = self.racing_track.get_racing_sub_segment(distance=distance)
        return SettingsRacing.ROAD_HALF_WIDTH_WORLD * segment.racing_width_factor

    def update(self,
               delta_time: float,
               steer: int,
               accelerate: bool,
               brake: bool,
               nitro: bool,
               active: bool,
               gear_up: bool = False,
               gear_down: bool = False
        ) -> int:
        """
            Advance one simulation step. Returns how many times the car crossed the line (z = 0).
            'active' is False before the start and after the end (no fuel use, no hits).
        """
        if not active:
            # no pit stops out of the race (it may end on the way in, on a pit close to the line)
            self.pit.release()
        elif self.pit.active:
            self.update_timers(delta_time)
            self.pit.update(self, delta_time, accelerate)
            self.update_turn()
            return self.advance(delta_time, active=False)

        if self.fuel <= 0.0:
            accelerate = False
            nitro = False

        if self.manual:
            self.shift(int(gear_up) - int(gear_down))

        self.steer = steer
        self.accelerating = accelerate
        self.braking = brake

        self.update_timers(delta_time)

        if nitro and self.nitro_left > 0 and not self.nitro_active:
            self.nitro_left -= 1
            self.nitro_timer = SettingsRacing.NITRO_DURATION
            logging.info(f"nitro fired, {self.nitro_left} left")

        self.update_speed(delta_time)
        self.update_lateral(delta_time)
        self.update_turn()
        self.update_skid(delta_time)

        if active:
            self.update_fuel(delta_time)

        crossings = self.advance(delta_time, active)

        if active and crossings == 0:
            self.pit.try_enter(self)
        return crossings

    def shift(self, step: int):
        self.manual_gear = MathTools.clamp_range(self.manual_gear + step, 1, len(SettingsRacing.GEAR_SPEED_RATIOS) - 1)

    def update_timers(self, delta_time: float):
        self.nitro_timer = max(0.0, self.nitro_timer - delta_time)
        self.invulnerable_timer = max(0.0, self.invulnerable_timer - delta_time)
        self.spark_timer = max(0.0, self.spark_timer - delta_time)
        self.bump_timer = max(0.0, self.bump_timer - delta_time)
        self.skid_timer = max(0.0, self.skid_timer - delta_time)

    def top_speed(self) -> float:
        top = SettingsRacing.MAX_SPEED * self.spec.top_speed
        if self.nitro_active:
            top *= SettingsRacing.NITRO_SPEED_FACTOR
        if self.offroad:
            top = min(top, SettingsRacing.MAX_SPEED * SettingsRacing.OFFROAD_SPEED_FACTOR)
        return top

    def gear_factor(self) -> float:
        """
            Manual gearbox: acceleration factor of the chosen gear at this speed.
        """
        floor = SettingsRacing.GEAR_SPEED_RATIOS[self.manual_gear - 1]
        ratio = self.speed_ratio / self.spec.top_speed
        if ratio >= floor:
            return SettingsRacing.MANUAL_ACCELERATION
        return max(SettingsRacing.MANUAL_BOG_FACTOR, ratio / floor)

    def gear_limit(self) -> float:
        """
            Manual gearbox: top speed of the chosen gear (the last one has no limit).
        """
        ratios = SettingsRacing.GEAR_SPEED_RATIOS
        if self.manual_gear >= len(ratios) - 1:
            return math.inf
        return ratios[self.manual_gear] * SettingsRacing.MAX_SPEED * self.spec.top_speed

    def update_speed(self, delta_time: float):
        top = self.top_speed()

        if self.braking:
            self.speed = max(0.0, self.speed - SettingsRacing.BRAKE_DECELERATION * delta_time)
        elif self.accelerating and self.speed < top:
            factor = max(SettingsRacing.ACCELERATION_MIN_FACTOR, 1.0 - self.speed / top)
            acceleration = SettingsRacing.ACCELERATION * self.spec.acceleration * factor
            if self.manual:
                acceleration *= self.gear_factor()
            if self.nitro_active:
                acceleration *= SettingsRacing.NITRO_ACCEL_FACTOR
            limit = top
            if self.manual:
                # the gear holds the speed; above it, the engine brakes (below)
                limit = max(self.speed, min(top, self.gear_limit()))
            self.speed = min(limit, self.speed + acceleration * delta_time)
        elif not self.accelerating:
            self.speed = max(0.0, self.speed - SettingsRacing.COAST_DECELERATION * delta_time)

        # above the current top speed: slow down to it, hard off the road, slowly after a nitro
        if self.speed > top:
            deceleration = SettingsRacing.OFFROAD_DECELERATION if self.offroad else SettingsRacing.NITRO_DECAY
            self.speed = max(top, self.speed - deceleration * delta_time)

        # manual gearbox in a gear too low
        if self.manual and self.speed > self.gear_limit():
            self.speed = max(self.gear_limit(), self.speed - SettingsRacing.MANUAL_ENGINE_BRAKE * delta_time)

    @staticmethod
    def curve_push(curve: float) -> float:
        """
            Push of a curve at top speed with a grip of 1.0, in lane units per second and with the
            sign of the curve. It grows faster on a sharp curve.
        """
        sharp = max(0.0, abs(curve) - SettingsRacing.SHARP_CURVE)
        return curve * SettingsRacing.CENTRIFUGAL + MathTools.sign(curve) * sharp * SettingsRacing.SHARP_CENTRIFUGAL

    def update_lateral(self, delta_time: float):
        speed_ratio = self.speed_ratio

        # steering needs some speed, full response from STEER_FULL_SPEED_RATIO
        steer_factor = min(1.0, speed_ratio / SettingsRacing.STEER_FULL_SPEED_RATIO)
        self.x += self.steer * SettingsRacing.STEER_RATE * self.spec.grip * steer_factor * delta_time

        # a curve pushes the car to its outside edge (positive curve bends right, push left)
        curve = self.segment.racing_curve_factor
        self.x -= self.curve_push(curve) * (speed_ratio ** 2) / self.spec.grip * delta_time

        self.x = MathTools.clamp_range(self.x, -SettingsRacing.X_LIMIT, SettingsRacing.X_LIMIT)
        self.offroad = abs(self.x) > SettingsRacing.OFFROAD_LIMIT

    def update_turn(self):
        """
            Side the car is drawn turning to, with a little inertia against flicker.
        """
        start, stop = SettingsRacing.TURN_STEER
        if abs(self.steer) >= start:
            self.turn = MathTools.sign(self.steer)
        elif abs(self.steer) < stop or MathTools.sign(self.steer) != self.turn:
            self.turn = 0

    def steering_load(self) -> float:
        """
            Share of the full steering that the curve under the car takes to hold its line.
        """
        push = abs(self.curve_push(self.segment.racing_curve_factor)) * self.speed_ratio ** 2
        return push / (SettingsRacing.STEER_RATE * self.spec.grip ** 2)

    def update_skid(self, delta_time: float):
        """
            The tires smoke while the car turns into a strong curve, and only while it is drawn
            turning: letting go of the key ends the smoke at once. When the curve itself ends, the
            last puffs fade.
        """
        side = MathTools.sign(self.segment.racing_curve_factor)
        if self.offroad or self.turn == 0 or (side != 0 and self.turn != side):
            self.skid_timer = 0.0
        elif side != 0 and self.steering_load() >= SettingsRacing.SKID_LOAD:
            self.skid_timer = SettingsRacing.SKID_HOLD
        self.skid_time = self.skid_time + delta_time if self.skidding else 0.0

    def update_fuel(self, delta_time: float):
        rate = SettingsRacing.FUEL_IDLE_RATE
        if self.accelerating:
            rate += SettingsRacing.FUEL_THROTTLE_RATE * MathTools.clamp_range(self.speed_ratio, 0.0, 1.0)
        if self.nitro_active:
            rate *= SettingsRacing.NITRO_FUEL_FACTOR
        rate *= self.spec.fuel_use * self.racing_track.fuel_use
        self.fuel = max(0.0, self.fuel - rate * delta_time)

    def fuel_for(self, distance: float) -> float:
        """
            Tank share this many slices take at top speed with the gas held down.
        """
        rate = SettingsRacing.FUEL_IDLE_RATE + SettingsRacing.FUEL_THROTTLE_RATE
        rate *= self.spec.fuel_use * self.racing_track.fuel_use
        return rate * distance / (SettingsRacing.MAX_SPEED * self.spec.top_speed)

    def needs_pit(self, race) -> bool:
        """
            True when the tank does not last until the next lap's pit, or until the finish.
        """
        length = self.racing_track.get_max_distance()
        laps_left = race.laps - race.lap
        distance = length - self.z + min(laps_left * length, self.racing_track.pit.end)
        return self.fuel < self.fuel_for(distance) * SettingsRacing.PIT_CALL_MARGIN

    def advance(self, delta_time: float, active: bool) -> int:
        """
            Move along the track and check every subsegment passed (no tunneling).
        """
        length = self.racing_track.get_max_distance()
        previous_z = self.z
        new_z = previous_z + self.speed * delta_time

        if active:
            for distance in range(MathTools.floor(previous_z) + 1, MathTools.floor(new_z) + 1):
                self.check_collisions(distance)

        self.z = new_z % length
        return int(new_z // length)

    def check_collisions(self, distance: int):
        if self.invulnerable_timer > 0.0:
            return

        road_half_width = self.road_half_width_world(distance)
        if road_half_width <= 0.0:
            return

        for prop in self.racing_track.get_props_at(distance):
            if not prop.solid:
                continue

            gap_world = abs(self.x - prop.x) * road_half_width
            if gap_world < SettingsRacing.CAR_HALF_WIDTH_WORLD + prop.half_width_world:
                self.hit(prop)
                return

    def hit(self, prop):
        """
            Hard slowdown, a push away from the prop, sparks and a short invulnerability.
        """
        side = MathTools.sign(self.x - prop.x)
        if side == 0:
            side = 1

        self.speed *= SettingsRacing.HIT_SPEED_FACTOR
        self.x = MathTools.clamp_range(self.x + side * SettingsRacing.HIT_PUSH, -SettingsRacing.X_LIMIT, SettingsRacing.X_LIMIT)

        self.hits += 1
        self.invulnerable_timer = SettingsRacing.HIT_INVULNERABLE
        self.spark_timer = SettingsRacing.SPARK_DURATION
        self.last_hit_side = -side

        logging.info(f"hit {prop.sprite} at z={prop.z} (x={self.x:.2f})")

    def bump(self, side: int, speed_limit: float = None):
        """
            Car-vs-car contact: the speed is capped at 'speed_limit' (the car behind), the car is
            pushed to 'side' (-1 left, +1 right, 0 none) and throws sparks on the other side.
            Only the speed and x change, never z, so a lap crossing is never undone.
        """
        if speed_limit is not None:
            self.speed = max(0.0, min(self.speed, speed_limit))

        if side != 0:
            self.x = MathTools.clamp_range(self.x + side * SettingsRacing.BUMP_PUSH, -SettingsRacing.X_LIMIT, SettingsRacing.X_LIMIT)
            self.offroad = abs(self.x) > SettingsRacing.OFFROAD_LIMIT
            self.last_hit_side = -side
        elif self.last_hit_side == 0:
            self.last_hit_side = 1

        self.bumps += 1
        self.bump_timer = SettingsRacing.BUMP_COOLDOWN
        self.spark_timer = SettingsRacing.SPARK_DURATION
