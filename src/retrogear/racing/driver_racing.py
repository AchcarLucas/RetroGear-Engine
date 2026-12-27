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
        a fixed speed cap, a home lane it settles in, overtaking, following, dodging obstacles,
        blocking the human now and then. Only MathTools.hash01 stands in for chance, so a race
        replays exactly.
        - speed_cap: top speed as a ratio of MAX_SPEED
        - block_chance: chance, per encounter, to move in front of the human close behind
        - rival: fires its nitros on straights
        - catchup: a bonus on the cap when far behind the human
    """
    # hash draws per purpose (second argument of hash01)
    DRAW_LAUNCH = 0
    DRAW_HOME_HOLD = 1000
    DRAW_HOME = 2000
    DRAW_BLOCK = 3000
    DRAW_PIT = 4000
    DRAW_PIT_STOP = 5000

    # simulation steps between two lane decisions (staggered by the seed); speed and steering run every step
    DECISION_STEPS = 6
    # target speed ratio above the current one, so the gas stays on after a nitro
    SURPLUS_MARGIN = 0.02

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

        # lane the driver steers to (a lane center), the seconds before it may leave it by choice,
        # and whether it takes the full steering to get there
        self.target_x = None
        self.lane_timer: float = SettingsRacing.LANE_SETTLE
        self.hurry: bool = False

        # where on the road it settles (x, the nearest lane is its home), until it picks another place
        self.homes: int = 0
        self.home_x: float = 0.0
        self.home_timer: float = 0.0
        self.pick_home()

        # blocking: one roll per encounter with the human close behind, and the moves left in it
        self.encounters: int = 0
        self.near_human: bool = False
        self.blocking: bool = False
        self.block_moves: int = 0

        # pit stop: decided once per approach, with the tank level it wants to leave with
        # and the slice where it plans to stop
        self.pit_lap = None
        self.pitting: bool = False
        self.pit_fuel: float = 1.0
        self.pit_stop_z: float = 0.0

        # (progress, tank) at the start and after the last fill, to measure the real fuel use
        self.fuel_mark = None

        # last decision, for debugging and the brake lights
        self.target_speed: float = 0.0
        self.steps: int = 0

    def pick_home(self):
        low, high = SettingsRacing.HOME_HOLD
        self.home_x = -1.0 + 2.0 * MathTools.hash01(self.seed, self.DRAW_HOME + self.homes)
        self.home_timer = low + (high - low) * MathTools.hash01(self.seed, self.DRAW_HOME_HOLD + self.homes)
        self.homes += 1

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
        self.home_timer -= delta_time
        if self.home_timer <= 0.0:
            self.pick_home()

        if race.state == RaceRacing.STATE_COUNTDOWN:
            self.mark_fuel(racer, field)
            return {'steer': 0.0, 'accelerate': False, 'brake': False, 'nitro': False}

        if car.pit.active:
            # being served: leave once the tank holds what the rest of the race needs
            self.pitting = False
            self.target_x = None
            self.mark_fuel(racer, field)
            return {'steer': 0.0, 'accelerate': car.fuel >= self.pit_fuel, 'brake': False, 'nitro': False}

        racing = race.racing
        launched = race.total_time >= self.launch_delay or not racing

        # lane layout to choose from: the narrowest one within the look-ahead, so a bot leaves a lane before it ends
        centers = field.lanes_ahead[field.slice_of(car.z)]
        if self.target_x is None:
            self.target_x = self.nearest(centers, car.x)
        elif not self.on_layout(self.target_x, centers):
            self.target_x = self.merge_lane(racer, field, centers)
            self.hurry = False

        # going in for fuel, or already behind the barrels: the inner pit lane until they end,
        # the outer one to stop
        area = field.racing_track.pit
        stop_z = self.pit_plan(racer, field) if racing else None
        in_pit_lane = area is not None and area.in_lane(car.z, car.x)
        if stop_z is not None and stop_z - car.z < SettingsRacing.PIT_AI_PULL_IN:
            self.target_x = area.stop_x
            self.hurry = True
        elif stop_z is not None or in_pit_lane:
            self.target_x = area.travel_x
            self.hurry = True

        target = self.base_target(racer, field)
        ahead = self.car_ahead(racer, field, self.target_x)

        self.steps += 1
        if launched and stop_z is None and not in_pit_lane and (self.steps + self.seed) % self.DECISION_STEPS == 0:
            lane = self.target_x
            self.choose_lane(racer, field, centers, racing, target)
            if self.target_x != lane:
                ahead = self.car_ahead(racer, field, self.target_x)

        if ahead is not None:
            target = min(target, self.follow_speed(*ahead))

        if not launched:
            target = 0.0

        brake_margin = SettingsRacing.BRAKE_MARGIN
        if stop_z is not None:
            target = min(target, self.pit_speed(car, area, stop_z))
            brake_margin = SettingsRacing.PIT_AI_BRAKE_MARGIN

        self.target_speed = target

        accelerate = car.speed < target
        brake = car.speed > target + brake_margin
        nitro = racing and launched and stop_z is None and not in_pit_lane and self.wants_nitro(racer, field)

        return {
            'steer': self.steer_to(car, self.target_x, self.lane_steer()),
            'accelerate': accelerate,
            'brake': brake,
            'nitro': nitro
        }

    # -------------------------
    # pit stop
    # -------------------------

    def mark_fuel(self, racer, field):
        self.fuel_mark = (field.progress(racer), racer.car.fuel)

    def fuel_per_slice(self, racer, field) -> float:
        """
            Tank share per slice, with a margin: measured since the start or the last fill once
            the car has driven PIT_AI_MEASURE slices, estimated from its cruise speed before that.
        """
        car = racer.car
        if self.fuel_mark is not None:
            progress, fuel = self.fuel_mark
            distance = field.progress(racer) - progress
            if distance >= SettingsRacing.PIT_AI_MEASURE and fuel > car.fuel:
                return (fuel - car.fuel) / distance * SettingsRacing.PIT_FUEL_MARGIN

        rate = SettingsRacing.FUEL_IDLE_RATE + SettingsRacing.FUEL_THROTTLE_RATE * min(1.0, self.speed_cap)
        rate *= car.spec.fuel_use * car.racing_track.fuel_use * SettingsRacing.PIT_FUEL_MARGIN
        return rate / (self.speed_cap * SettingsRacing.MAX_SPEED)

    def pit_plan(self, racer, field):
        """
            The slice where this driver plans to stop in the pit lane while it is going in, or None.
            Decided once per lap on the approach; a car that reaches the end of the pit unserved
            gives up until the next lap.
        """
        area = field.racing_track.pit
        if area is None:
            return None

        car = racer.car
        gap = area.at - car.z
        if gap > SettingsRacing.PIT_APPROACH or car.z >= area.end:
            self.pitting = False
            return None

        lap = racer.race.lap if racer.race.line_started else 0
        if self.pit_lap != lap:
            self.pit_lap = lap
            self.pitting = lap > 0 and self.wants_pit(racer, field)
            if self.pitting:
                low, high = SettingsRacing.PIT_AI_STOP
                share = low + (high - low) * MathTools.hash01(self.seed, self.DRAW_PIT_STOP + lap)
                self.pit_stop_z = area.at + area.length * share
        if not self.pitting:
            return None

        if car.z >= area.end - SettingsRacing.CAR_LENGTH:
            self.pitting = False
            logging.info(f"{racer}: missed the pit, no stop this lap")
            return None
        return self.pit_stop_z

    @staticmethod
    def pit_speed(car, area, stop_z: float) -> float:
        """
            Speed that stops the car at stop_z, braking at PIT_AI_DECELERATION; it keeps rolling
            slowly while it is not yet behind the barrels.
        """
        remaining = max(0.0, stop_z - car.z)
        speed = math.sqrt(2.0 * SettingsRacing.PIT_AI_DECELERATION * remaining)
        if not area.in_lane(car.z, car.x):
            speed = max(speed, SettingsRacing.PIT_AI_CREEP)
        return speed

    def wants_pit(self, racer, field) -> bool:
        """
            True when the tank does not reach the finish, and either not the end of the next
            lap's pit, or this driver likes to stop as soon as one fill is enough.
        """
        car = racer.car
        area = field.racing_track.pit
        per_slice = self.fuel_per_slice(racer, field)
        to_finish = (racer.race.laps * field.length - field.progress(racer)) * per_slice
        if car.fuel >= to_finish:
            return False

        self.pit_fuel = min(1.0, to_finish * SettingsRacing.PIT_FILL_MARGIN)
        to_next = (field.length + area.end - car.z) * per_slice
        reaches_next = racer.race.lap < racer.race.laps and car.fuel >= to_next
        early = to_finish <= 1.0 and MathTools.hash01(self.seed, self.DRAW_PIT) < 0.5
        return early or not reaches_next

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

        if car.nitro_active:
            ratio *= SettingsRacing.NITRO_SPEED_FACTOR
        elif not car.offroad and car.speed > car.top_speed():
            # ride out what a nitro left, on the gas
            ratio = car.speed_ratio / car.spec.top_speed + self.SURPLUS_MARGIN

        curve = field.curve_ahead[field.slice_of(car.z)]
        ratio *= 1.0 - SettingsRacing.CURVE_EASE * curve

        # keep the steer needed against the push under STEER_MARGIN
        if curve > 0.0:
            ratio = min(ratio, math.sqrt(SettingsRacing.STEER_MARGIN * SettingsRacing.STEER_RATE / car.curve_push(curve)) * car.spec.grip)

        return ratio * SettingsRacing.MAX_SPEED * car.spec.top_speed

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

    def merge_lane(self, racer, field, centers: list) -> float:
        """
            Lane to take when the road ahead has other lanes: a near one, free, on the way home.
        """
        car = racer.car

        def cost(center: float) -> float:
            taken = 0.0 if self.lane_clear(racer, field, center) else 1.0
            return abs(center - car.x) + 0.3 * abs(center - self.home_x) + taken

        return min(centers, key=cost)

    def choose_lane(self, racer, field, centers: list, racing: bool, target: float):
        """
            Dodge obstacles, overtake slower traffic, block the human; with no reason to be
            elsewhere, settle in the home lane.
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
                    self.set_lane(centers[candidate], hurry=True)
                    return
            if len(free) > 0 and gap < SettingsRacing.OBSTACLE_LATE:
                self.set_lane(centers[free[0]], hurry=True)
            return

        # a lane just taken is kept for a while
        if not racing or self.lane_timer > 0.0:
            return

        # 2. a slower car ahead: overtake on the neighbor lane that is faster, if any
        if self.overtake(racer, field, centers, index, target):
            return

        # 3. the human close behind: move in front of it, one lane at a time, a few times per encounter
        if self.update_blocking(racer, field):
            human_lane = centers.index(self.nearest(centers, field.nearest_human(racer).car.x))
            if human_lane != index and self.block_moves > 0:
                candidate = index + MathTools.sign(human_lane - index)
                if self.lane_open(racer, field, centers[candidate]):
                    self.set_lane(centers[candidate], settle=SettingsRacing.BLOCK_SETTLE)
                    self.block_moves -= 1
            return

        # 4. back to the home lane, one lane at a time, when nothing slower is near there
        home = centers.index(self.nearest(centers, self.home_x))
        if home != index:
            candidate = index + MathTools.sign(home - index)
            lane_x = centers[candidate]
            if (
                self.lane_open(racer, field, lane_x, SettingsRacing.HOME_LOOKAHEAD)
                and self.lane_pace(racer, field, lane_x, target, SettingsRacing.HOME_LOOKAHEAD) >= target
            ):
                self.set_lane(lane_x)

    def overtake(self, racer, field, centers: list, index: int, target: float) -> bool:
        """
            Take the neighbor lane that lets this car go faster, if it is held up. Returns True
            when it is held up, moving or not, so it does not think of anything else.
        """
        car = racer.car
        look = SettingsRacing.OVERTAKE_LOOKAHEAD
        pace = self.lane_pace(racer, field, centers[index], target, look)
        if pace >= target:
            return False

        best, best_pace = None, pace + SettingsRacing.OVERTAKE_GAIN
        for candidate in (index - 1, index + 1):
            if not 0 <= candidate < len(centers) or not self.lane_open(racer, field, centers[candidate]):
                continue
            other_pace = self.lane_pace(racer, field, centers[candidate], target, look)
            if other_pace > best_pace:
                best, best_pace = candidate, other_pace

        if best is not None:
            ahead = self.car_ahead(racer, field, centers[index])
            closing = car.speed - ahead[0].car.speed if ahead is not None else 0.0
            self.set_lane(centers[best], hurry=closing > 0.0 and ahead[1] < closing * SettingsRacing.HURRY_TIME)
        return True

    def lane_pace(self, racer, field, lane_x: float, target: float, lookahead: float) -> float:
        """
            Speed this lane allows: the target speed, or the speed of the slowest car in it
            within 'lookahead' slices.
        """
        car = racer.car
        width_x = self.car_width_x(field, car.z)
        pace = target
        for other in field.on_road:
            if other is racer or other.car.speed >= pace:
                continue
            gap = MathTools.wrap_delta(car.z, other.car.z, field.length)
            if 0.0 < gap <= lookahead and abs(other.car.x - lane_x) < width_x:
                pace = other.car.speed
        return pace

    def set_lane(self, x: float, hurry: bool = False, settle: float = SettingsRacing.LANE_SETTLE):
        if x != self.target_x:
            self.target_x = x
            self.hurry = hurry
            self.lane_timer = settle

    @staticmethod
    def lanes_by_distance(centers: list, index: int) -> list:
        """
            Lane indexes nearest first (left before right on a tie), without 'index'.
        """
        others = [candidate for candidate in range(len(centers)) if candidate != index]
        return sorted(others, key=lambda candidate: (abs(candidate - index), candidate))

    def lane_open(self, racer, field, lane_x: float, lookahead: int = SettingsRacing.OBSTACLE_LOOKAHEAD) -> bool:
        """
            Room beside this car, no solid prop in that lane within 'lookahead' and none on the
            way there.
        """
        car = racer.car
        return (
            self.lane_clear(racer, field, lane_x)
            and not self.prop_ahead(car, field, lane_x, lookahead)
            and not self.path_blocked(car, field, lane_x, SettingsRacing.LANE_CHANGE_STEER)
        )

    def lane_clear(self, racer, field, lane_x: float) -> bool:
        """
            No other car would overlap this car once it sits on lane_x, from LANE_CLEAR_BEHIND
            slices behind to LANE_CLEAR_AHEAD ahead (uses the real car width, so on a road with
            lanes narrower than a car the neighbor lanes count as taken).
        """
        car = racer.car
        width_x = self.car_width_x(field, car.z)
        for other in field.on_road:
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
        for other in field.on_road:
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
    def prop_ahead(car, field, lane_x: float, lookahead: int = SettingsRacing.OBSTACLE_LOOKAHEAD) -> bool:
        """
            A solid prop within 'lookahead' slices that a car on lane_x would hit.
        """
        return field.solid_prop_gap(car.z, lane_x, lane_x, lookahead) is not None

    @staticmethod
    def path_blocked(car, field, lane_x: float, steer: float = 1.0) -> bool:
        """
            A solid prop the car would sweep through on its way from x to lane_x
            (the slices driven with this much steer, plus LANE_CHANGE_MARGIN).
        """
        low, high = min(car.x, lane_x), max(car.x, lane_x)
        slices = car.speed * (high - low) / (SettingsRacing.STEER_RATE * steer) + SettingsRacing.LANE_CHANGE_MARGIN
        return field.solid_prop_gap(car.z, low, high, slices) is not None

    def update_blocking(self, racer, field) -> bool:
        """
            True while blocking the human close behind; the roll happens when it arrives, and
            the encounter lasts until it is well out of reach.
        """
        human = field.nearest_human(racer)
        if human is None or self.block_chance <= 0.0 or human.race.ended:
            self.near_human = False
            self.blocking = False
            return False

        behind = field.progress(racer) - field.progress(human)
        reach = SettingsRacing.BLOCK_DISTANCE * (1.5 if self.near_human else 1.0)
        near = 0.0 < behind < reach

        if near and not self.near_human:
            self.encounters += 1
            self.block_moves = SettingsRacing.BLOCK_MOVES
            self.blocking = MathTools.hash01(self.seed, self.DRAW_BLOCK + self.encounters) < self.block_chance
        if not near:
            self.blocking = False

        self.near_human = near
        return self.blocking

    # -------------------------
    # steering
    # -------------------------

    def lane_steer(self) -> float:
        """
            Most steer a lane change takes: all of it in a hurry, LANE_CHANGE_STEER otherwise.
        """
        return 1.0 if self.hurry else SettingsRacing.LANE_CHANGE_STEER

    @staticmethod
    def steer_to(car, lane_x: float, limit: float = 1.0) -> float:
        """
            Steer toward lane_x (at most 'limit'), plus the steer that cancels the curve push.
        """
        speed_ratio = car.speed_ratio
        steer_factor = min(1.0, speed_ratio / SettingsRacing.STEER_FULL_SPEED_RATIO)
        if steer_factor <= 0.0:
            return 0.0

        push = car.curve_push(car.segment.racing_curve_factor) * speed_ratio ** 2
        feed = push / (SettingsRacing.STEER_RATE * steer_factor * car.spec.grip ** 2)
        steer = MathTools.clamp_range(SettingsRacing.LANE_STEER_GAIN * (lane_x - car.x), -limit, limit)
        return MathTools.clamp_range(steer + feed, -1.0, 1.0)
