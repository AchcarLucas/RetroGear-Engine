import math

from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class DriverRacing():
    """
        AI driver: turns the track, the traffic and its own car into the inputs a player
        would press (steer, accelerate, brake, nitro). Top Gear-like habits: painted lanes,
        a fixed speed cap, weaving, overtaking, following, dodging obstacles, blocking the
        human now and then. Only MathTools.hash01 stands in for chance, so a race replays exactly.
        - speed_cap: top speed as a ratio of MAX_SPEED
        - block_chance: chance, per encounter, to move in front of the human close behind
        - rival: fires its nitros on straights
        - catchup: a bonus on the cap when far behind the human
    """
    # hash draws per purpose (second argument of hash01)
    DRAW_LAUNCH = 0
    DRAW_LANE_HOLD = 1000
    DRAW_WEAVE = 2000
    DRAW_BLOCK = 3000

    # simulation steps between two lane decisions (staggered by the seed); speed and steering run every step
    DECISION_STEPS = 6

    def __init__(self,
                 seed: int,
                 speed_cap: float,
                 block_chance: float = 0.0,
                 rival: bool = False,
                 catchup: bool = False
        ):
        self.seed = seed
        self.speed_cap = speed_cap
        self.block_chance = block_chance
        self.rival = rival
        self.catchup = catchup

        self.launch_delay: float = SettingsRacing.LAUNCH_DELAY_MAX * MathTools.hash01(seed, self.DRAW_LAUNCH)

        # lane the driver steers to (a lane center), and when it may weave next
        self.target_x = None
        self.weaves: int = 0
        self.lane_timer: float = self.lane_hold()

        # blocking: one roll per encounter with the human close behind
        self.encounters: int = 0
        self.near_human: bool = False
        self.blocking: bool = False

        # last decision, for debugging and the brake lights
        self.target_speed: float = 0.0
        self.steps: int = 0

    def lane_hold(self) -> float:
        low, high = SettingsRacing.LANE_HOLD
        return low + (high - low) * MathTools.hash01(self.seed, self.DRAW_LANE_HOLD + self.weaves)

    # -------------------------
    # inputs
    # -------------------------

    def inputs(self, racer, field, delta_time: float) -> dict:
        """
            Inputs for one simulation step: steer (analog -1..1), accelerate, brake, nitro.
        """
        car = racer.car
        race = racer.race

        self.lane_timer = max(0.0, self.lane_timer - delta_time)

        if race.state == RaceRacing.STATE_COUNTDOWN:
            return {'steer': 0.0, 'accelerate': False, 'brake': False, 'nitro': False}

        racing = race.racing
        launched = race.total_time >= self.launch_delay or not racing

        # lane layout to choose from: the narrowest one within the look-ahead, so a bot leaves a lane before it ends
        centers = field.lanes_ahead[field.slice_of(car.z)]
        if self.target_x is None or not self.on_layout(self.target_x, centers):
            self.target_x = self.nearest(centers, self.target_x if self.target_x is not None else car.x)

        target = self.base_target(racer, field)
        ahead = self.car_ahead(racer, field, self.target_x)

        self.steps += 1
        if launched and (self.steps + self.seed) % self.DECISION_STEPS == 0:
            lane = self.target_x
            self.choose_lane(racer, field, centers, ahead, racing, target)
            if self.target_x != lane:
                ahead = self.car_ahead(racer, field, self.target_x)

        if ahead is not None:
            target = min(target, self.follow_speed(*ahead))

        if not launched:
            target = 0.0

        self.target_speed = target

        accelerate = car.speed < target
        brake = car.speed > target + SettingsRacing.BRAKE_MARGIN
        nitro = racing and launched and self.wants_nitro(racer, field)

        return {
            'steer': self.steer_to(car, self.target_x),
            'accelerate': accelerate,
            'brake': brake,
            'nitro': nitro
        }

    # -------------------------
    # speed
    # -------------------------

    def base_target(self, racer, field) -> float:
        """
            Target speed from the cap, the curve ahead and the rival's catch-up.
        """
        car = racer.car

        if racer.race.state == RaceRacing.STATE_FINISHED:
            return SettingsRacing.COOLDOWN_SPEED * SettingsRacing.MAX_SPEED

        ratio = self.speed_cap
        if self.catchup and field.human is not None:
            behind = field.progress(field.human) - field.progress(racer)
            if behind > SettingsRacing.RIVAL_CATCHUP_GAP:
                ratio *= 1.0 + SettingsRacing.RIVAL_CATCHUP_BONUS

        curve = field.curve_ahead[field.slice_of(car.z)]
        ratio *= 1.0 - SettingsRacing.CURVE_EASE * curve

        # keep the steer needed against the push under STEER_MARGIN
        if curve > 0.0:
            ratio = min(ratio, math.sqrt(SettingsRacing.STEER_MARGIN * SettingsRacing.STEER_RATE / (curve * SettingsRacing.CENTRIFUGAL)))

        if car.nitro_active:
            ratio *= SettingsRacing.NITRO_SPEED_FACTOR

        return ratio * SettingsRacing.MAX_SPEED

    @staticmethod
    def follow_speed(other, gap: float) -> float:
        """
            Boxed in: close up to FOLLOW_GAP behind the car ahead, then match it (a little slower when very close).
        """
        if gap < SettingsRacing.CAR_LENGTH * 1.5:
            return other.car.speed * 0.9
        return other.car.speed + SettingsRacing.FOLLOW_CLOSING * max(0.0, gap - SettingsRacing.FOLLOW_GAP)

    def wants_nitro(self, racer, field) -> bool:
        """
            Rival only: on a straight, fast, one nitro per share of the race.
        """
        car = racer.car
        if not self.rival or car.nitro_left <= 0 or car.nitro_active:
            return False
        if car.speed_ratio < SettingsRacing.RIVAL_NITRO_SPEED:
            return False
        if not field.straight_ahead[field.slice_of(car.z)]:
            return False

        used = SettingsRacing.NITRO_COUNT - car.nitro_left
        allowed = math.ceil(racer.race.lap * SettingsRacing.NITRO_COUNT / max(1, racer.race.laps))
        return used < allowed

    # -------------------------
    # lanes
    # -------------------------

    @staticmethod
    def on_layout(x: float, centers: list) -> bool:
        return any(abs(x - center) < 1e-6 for center in centers)

    @staticmethod
    def nearest(centers: list, x: float) -> float:
        return min(centers, key=lambda center: abs(center - x))

    @staticmethod
    def car_width_x(field, distance: float) -> float:
        """
            Width of a car in lane units (x) on the road at this distance.
        """
        road_half_width = field.road_half_width_world(distance)
        if road_half_width <= 0.0:
            return 2.0
        return 2.0 * SettingsRacing.CAR_HALF_WIDTH_WORLD / road_half_width

    def choose_lane(self, racer, field, centers: list, ahead, racing: bool, target: float):
        """
            Dodge obstacles, overtake slower traffic, block the human, weave now and then.
        """
        car = racer.car
        index = centers.index(self.nearest(centers, self.target_x))

        # 1. a solid prop ahead in this lane: move to the nearest lane free of props, cars and props on the way;
        #    when it is close and no such lane is clear, take the nearest prop-free lane anyway (a bump costs less)
        gap = field.solid_prop_gap(car.z, self.target_x, self.target_x, SettingsRacing.OBSTACLE_LOOKAHEAD)
        if gap is not None:
            free = [candidate for candidate in self.lanes_by_distance(centers, index) if not self.prop_ahead(car, field, centers[candidate])]
            for candidate in free:
                if self.lane_clear(racer, field, centers[candidate]) and not self.path_blocked(car, field, centers[candidate]):
                    self.set_lane(centers[candidate])
                    return
            if len(free) > 0 and gap < SettingsRacing.OBSTACLE_LATE:
                self.set_lane(centers[free[0]])
            return

        if not racing:
            return

        # 2. a slower car ahead: overtake on a clear neighbor lane
        if ahead is not None and ahead[0].car.speed < target:
            for candidate in (index - 1, index + 1):
                if 0 <= candidate < len(centers) and self.lane_open(racer, field, centers[candidate]):
                    self.set_lane(centers[candidate])
                    return

        # 3. the human close behind: move one lane toward it (one roll per encounter)
        if self.update_blocking(racer, field):
            human_lane = centers.index(self.nearest(centers, field.human.car.x))
            if human_lane != index:
                candidate = index + MathTools.sign(human_lane - index)
                if self.lane_open(racer, field, centers[candidate]):
                    self.set_lane(centers[candidate])
            return

        # 4. weave to a neighbor lane once the hold time is over
        if self.lane_timer <= 0.0:
            step = -1 if MathTools.hash01(self.seed, self.DRAW_WEAVE + self.weaves) < 0.5 else 1
            for candidate in (index + step, index - step):
                if 0 <= candidate < len(centers) and self.lane_open(racer, field, centers[candidate]):
                    self.set_lane(centers[candidate])
                    return
            self.weaves += 1
            self.lane_timer = self.lane_hold()

    def set_lane(self, x: float):
        if x != self.target_x:
            self.target_x = x
            self.weaves += 1
            self.lane_timer = self.lane_hold()

    @staticmethod
    def lanes_by_distance(centers: list, index: int) -> list:
        """
            Lane indexes nearest first (left before right on a tie), without 'index'.
        """
        others = [candidate for candidate in range(len(centers)) if candidate != index]
        return sorted(others, key=lambda candidate: (abs(candidate - index), candidate))

    def lane_open(self, racer, field, lane_x: float) -> bool:
        car = racer.car
        return (
            self.lane_clear(racer, field, lane_x)
            and not self.prop_ahead(car, field, lane_x)
            and not self.path_blocked(car, field, lane_x)
        )

    def lane_clear(self, racer, field, lane_x: float) -> bool:
        """
            No other car would overlap this car once it sits on lane_x, from LANE_CLEAR_BEHIND
            slices behind to LANE_CLEAR_AHEAD ahead (uses the real car width, so on a road with
            lanes narrower than a car the neighbor lanes count as taken).
        """
        car = racer.car
        width_x = self.car_width_x(field, car.z)
        for other in field.racers:
            if other is racer:
                continue
            gap = MathTools.wrap_delta(car.z, other.car.z, field.length)
            if gap < -SettingsRacing.LANE_CLEAR_BEHIND or gap > SettingsRacing.LANE_CLEAR_AHEAD:
                continue
            if abs(other.car.x - lane_x) < width_x:
                return False
        return True

    def car_ahead(self, racer, field, lane_x: float):
        """
            (racer, gap) of the nearest car ahead overlapping lane_x within TRAFFIC_LOOKAHEAD, or None.
        """
        car = racer.car
        width_x = self.car_width_x(field, car.z)
        nearest = None
        for other in field.racers:
            if other is racer:
                continue
            gap = MathTools.wrap_delta(car.z, other.car.z, field.length)
            if gap <= 0.0 or gap > SettingsRacing.TRAFFIC_LOOKAHEAD:
                continue
            if abs(other.car.x - lane_x) >= width_x:
                continue
            if nearest is None or gap < nearest[1]:
                nearest = (other, gap)
        return nearest

    @staticmethod
    def prop_ahead(car, field, lane_x: float) -> bool:
        """
            A solid prop within OBSTACLE_LOOKAHEAD that a car on lane_x would hit.
        """
        return field.solid_prop_gap(car.z, lane_x, lane_x, SettingsRacing.OBSTACLE_LOOKAHEAD) is not None

    @staticmethod
    def path_blocked(car, field, lane_x: float) -> bool:
        """
            A solid prop the car would sweep through on its way from x to lane_x
            (the slices driven at full steer, plus LANE_CHANGE_MARGIN).
        """
        low, high = min(car.x, lane_x), max(car.x, lane_x)
        slices = car.speed * (high - low) / SettingsRacing.STEER_RATE + SettingsRacing.LANE_CHANGE_MARGIN
        return field.solid_prop_gap(car.z, low, high, slices) is not None

    def update_blocking(self, racer, field) -> bool:
        """
            True while blocking the human close behind; the roll happens when it arrives.
        """
        human = field.human
        if human is None or self.block_chance <= 0.0 or human.race.ended:
            self.near_human = False
            self.blocking = False
            return False

        behind = field.progress(racer) - field.progress(human)
        near = 0.0 < behind < SettingsRacing.BLOCK_DISTANCE

        if near and not self.near_human:
            self.encounters += 1
            self.blocking = MathTools.hash01(self.seed, self.DRAW_BLOCK + self.encounters) < self.block_chance
        if not near:
            self.blocking = False

        self.near_human = near
        return self.blocking

    # -------------------------
    # steering
    # -------------------------

    @staticmethod
    def steer_to(car, lane_x: float) -> float:
        """
            Steer toward lane_x, plus the steer that cancels the curve push.
        """
        speed_ratio = car.speed_ratio
        steer_factor = min(1.0, speed_ratio / SettingsRacing.STEER_FULL_SPEED_RATIO)
        if steer_factor <= 0.0:
            return 0.0

        curve = car.segment.racing_curve_factor
        feed = curve * (speed_ratio ** 2) * SettingsRacing.CENTRIFUGAL / (SettingsRacing.STEER_RATE * steer_factor)
        steer = SettingsRacing.LANE_STEER_GAIN * (lane_x - car.x) + feed
        return MathTools.clamp_range(steer, -1.0, 1.0)
