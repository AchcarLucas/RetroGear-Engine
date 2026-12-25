from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.segment_racing import SubSegmentRacing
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
    """
    def __init__(self, racing_track: TrackRacing):
        self.racing_track = racing_track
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
        self.accelerating: bool = False
        self.braking: bool = False

    @property
    def segment(self) -> SubSegmentRacing:
        return self.racing_track.get_racing_sub_segment(distance=self.z)

    @property
    def nitro_active(self) -> bool:
        return self.nitro_timer > 0.0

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
        """
        ratios = SettingsRacing.GEAR_SPEED_RATIOS
        ratio = MathTools.clamp_range(self.speed_ratio, 0.0, 1.0)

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
               active: bool
        ) -> int:
        """
            Advance one simulation step. Returns how many times the car crossed the line (z = 0).
            'active' is False before the start and after the end (no fuel use, no hits).
        """
        if self.fuel <= 0.0:
            accelerate = False
            nitro = False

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

        if active:
            self.update_fuel(delta_time)

        return self.advance(delta_time, active)

    def update_timers(self, delta_time: float):
        self.nitro_timer = max(0.0, self.nitro_timer - delta_time)
        self.invulnerable_timer = max(0.0, self.invulnerable_timer - delta_time)
        self.spark_timer = max(0.0, self.spark_timer - delta_time)
        self.bump_timer = max(0.0, self.bump_timer - delta_time)

    def top_speed(self) -> float:
        top = SettingsRacing.MAX_SPEED
        if self.nitro_active:
            top *= SettingsRacing.NITRO_SPEED_FACTOR
        if self.offroad:
            top = min(top, SettingsRacing.MAX_SPEED * SettingsRacing.OFFROAD_SPEED_FACTOR)
        return top

    def update_speed(self, delta_time: float):
        top = self.top_speed()

        if self.braking:
            self.speed = max(0.0, self.speed - SettingsRacing.BRAKE_DECELERATION * delta_time)
        elif self.accelerating and self.speed < top:
            factor = max(SettingsRacing.ACCELERATION_MIN_FACTOR, 1.0 - self.speed / top)
            acceleration = SettingsRacing.ACCELERATION * factor
            if self.nitro_active:
                acceleration *= SettingsRacing.NITRO_ACCEL_FACTOR
            self.speed = min(top, self.speed + acceleration * delta_time)
        elif not self.accelerating:
            self.speed = max(0.0, self.speed - SettingsRacing.COAST_DECELERATION * delta_time)

        # above the current top speed (after nitro, or off the road): slow down to it
        if self.speed > top:
            deceleration = SettingsRacing.OFFROAD_DECELERATION if self.offroad else SettingsRacing.OVERSPEED_DECELERATION
            self.speed = max(top, self.speed - deceleration * delta_time)

    def update_lateral(self, delta_time: float):
        speed_ratio = self.speed_ratio

        # steering needs some speed, full response from STEER_FULL_SPEED_RATIO
        steer_factor = min(1.0, speed_ratio / SettingsRacing.STEER_FULL_SPEED_RATIO)
        self.x += self.steer * SettingsRacing.STEER_RATE * steer_factor * delta_time

        # a curve pushes the car to its outside edge (positive curve bends right, push left)
        curve = self.segment.racing_curve_factor
        self.x -= curve * (speed_ratio ** 2) * SettingsRacing.CENTRIFUGAL * delta_time

        self.x = MathTools.clamp_range(self.x, -SettingsRacing.X_LIMIT, SettingsRacing.X_LIMIT)
        self.offroad = abs(self.x) > SettingsRacing.OFFROAD_LIMIT

    def update_fuel(self, delta_time: float):
        rate = SettingsRacing.FUEL_IDLE_RATE
        if self.accelerating:
            rate += SettingsRacing.FUEL_THROTTLE_RATE * MathTools.clamp_range(self.speed_ratio, 0.0, 1.0)
        if self.nitro_active:
            rate *= SettingsRacing.NITRO_FUEL_FACTOR
        self.fuel = max(0.0, self.fuel - rate * delta_time)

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
