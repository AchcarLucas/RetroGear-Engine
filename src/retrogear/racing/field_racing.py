import math

from bisect import bisect_left
from typing import List

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.racer_racing import RacerRacing
from src.retrogear.racing.driver_racing import DriverRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class FieldRacing():
    """
        Every car of a race: the starting grid, the AI racers' steps, car-vs-car contacts,
        the finish order and the standings.
        - drivers: the championship bot of every grid slot, from the pole (None outside one)
        - racers: grid order (0 = pole); the human and the rival (or the second human) share the back row
        - rival: the car of the bottom half, an AI or the second human
        - standings: finished cars by finish order, then by race distance, ties by grid order
        - on_road: the cars the others see and touch; one that ran dry is out of the way
        - ending: the humans are done and the others finish out of sight (start_ending)
    """
    def __init__(self, racing_track: TrackRacing, humans: List[RacerRacing], drivers: List[int] = None):
        self.racing_track = racing_track
        self.drivers = drivers
        self.length: int = racing_track.get_max_distance()

        self.humans: List[RacerRacing] = list(humans)
        self.human: RacerRacing = self.humans[0]
        self.rival: RacerRacing = None
        self.racers: List[RacerRacing] = []

        self.finish_order: List[RacerRacing] = []
        self.standings: List[RacerRacing] = []
        self.on_road: List[RacerRacing] = []

        self.ending: bool = False
        # slices driven at speed during the ending by the AI cars, and the slices their speed caps
        # alone would have given: the share of its cap a car really keeps on this track
        self.driven: float = 0.0
        self.capped: float = 0.0

        self.build_lookups()
        self.build_grid()
        self.update_on_road()
        self.update_standings()

    # -------------------------
    # track lookups for the AI (built once per race)
    # -------------------------

    def build_lookups(self):
        """
            Per slice: lane layout, narrowest layout within OBSTACLE_LOOKAHEAD, sharpest curve
            within CURVE_LOOKAHEAD, straight road within RIVAL_NITRO_LOOKAHEAD, and the solid props.
        """
        track = self.racing_track
        subsegments = track.get_list_racing_subsegments()

        layouts = {}
        self.lanes_at = []
        lane_counts = []
        curves = []
        for segment in subsegments:
            width = segment.racing_width_factor
            if width not in layouts:
                layouts[width] = TrackRacing.lane_centers(width)
            self.lanes_at.append(layouts[width])
            lane_counts.append(-len(layouts[width]))
            curves.append(abs(segment.racing_curve_factor))

        # narrowest layout ahead: the window max of the negative lane counts
        narrowest = MathTools.window_max(lane_counts, SettingsRacing.OBSTACLE_LOOKAHEAD)
        layout_of_count = {len(layout): layout for layout in layouts.values()}
        self.lanes_ahead = [
            self.lanes_at[index] if -narrowest[index] >= len(self.lanes_at[index]) else layout_of_count[-narrowest[index]]
            for index in range(len(subsegments))
        ]
        self.keep_off_pit()

        self.curve_ahead = MathTools.window_max(curves, SettingsRacing.CURVE_LOOKAHEAD)
        self.straight_ahead = [value <= 0.0 for value in MathTools.window_max(curves, SettingsRacing.RIVAL_NITRO_LOOKAHEAD)]

        self.solid_props = {}
        for z, props in track.props_racing.items():
            solid = [(prop.x, prop.half_width_world) for prop in props if prop.solid]
            if len(solid) > 0:
                self.solid_props[z] = solid
        self.solid_slices = sorted(self.solid_props)

    def keep_off_pit(self):
        """
            Along the pit, from PIT_LEAD slices before it, the lanes the AI picks from leave out the
            pit lane and the lane beside the barrels (a car going in steers there on its own).
        """
        area = self.racing_track.pit
        if area is None:
            return

        trimmed = {}
        for index in range(area.at - SettingsRacing.PIT_LEAD, area.end):
            z = index % self.length
            layout = self.lanes_ahead[z]
            if id(layout) not in trimmed:
                kept = [center for center in layout if center * area.side < area.keep_off_x]
                trimmed[id(layout)] = kept if len(kept) > 0 else layout
            self.lanes_ahead[z] = trimmed[id(layout)]

    def slice_of(self, distance: float) -> int:
        return MathTools.floor(distance) % self.length

    def solid_prop_gap(self, distance: float, x_low: float, x_high: float, lookahead: int):
        """
            Slices from 'distance' to the nearest solid prop in the next 'lookahead' slices that a car
            anywhere between x_low and x_high would hit, or None.
        """
        start = self.slice_of(distance) + 1
        end = start + max(0, int(lookahead))
        ranges = [(start, min(end, self.length), 0)]
        if end > self.length:
            ranges.append((0, end - self.length, self.length))

        for low, high, offset in ranges:
            index = bisect_left(self.solid_slices, low)
            while index < len(self.solid_slices) and self.solid_slices[index] < high:
                z = self.solid_slices[index]
                road_half_width = self.road_half_width_world(z)
                for prop_x, half_width_world in self.solid_props[z]:
                    outside = max(x_low - prop_x, prop_x - x_high, 0.0)
                    if outside * road_half_width < SettingsRacing.CAR_HALF_WIDTH_WORLD + half_width_world:
                        return z + offset - distance
                index += 1
        return None

    # -------------------------
    # grid
    # -------------------------

    def build_grid(self):
        """
            Rows of two on the lanes either side of the center lane. Bots fill the rows from
            the pole, faster to the front; the human (left) and the rival or the second human (right)
            share the back row. Bots take the body colors no human drives.
        """
        count = max(2, SettingsRacing.RACE_CARS)
        bots = count - 2
        bot_rows = max(1, (bots + 1) // 2)
        back_row = (count - 1) // 2
        laps = self.racing_track.laps
        colors = self.bot_colors()

        for index in range(bots):
            row = index // 2
            share = row / (bot_rows - 1) if bot_rows > 1 else 0.0
            high, low = SettingsRacing.OPPONENT_SPEED_RANGE[1], SettingsRacing.OPPONENT_SPEED_RANGE[0]
            cap = high - (high - low) * share - 0.005 * (index % 2)

            # the slot has the speed and the habits; a championship says who drives there
            entry = index if self.drivers is None else self.drivers[index]
            racer = RacerRacing(
                car=PlayerRacing(self.racing_track),
                race=RaceRacing(laps=laps),
                driver=DriverRacing(seed=index + 1, speed_cap=cap, block_chance=SettingsRacing.BLOCK_CHANCE),
                color=colors[entry % len(colors)],
                grid_index=index,
                entry=entry,
                name=None if self.drivers is None else SettingsRacing.DRIVER_NAMES[entry % len(SettingsRacing.DRIVER_NAMES)]
            )
            self.place(racer, row=row, side=index % 2)
            self.racers.append(racer)

        self.rival = self.humans[1] if len(self.humans) > 1 else self.make_rival(seed=count, laps=laps)
        self.rival.grid_index = self.rival.entry = count - 2
        self.place(self.rival, row=back_row, side=1)
        self.racers.append(self.rival)

        self.human.grid_index = self.human.entry = count - 1
        self.place(self.human, row=back_row, side=0)
        self.racers.append(self.human)

        logging.info(f"grid: {len(self.racers)} cars, {bots} bots, back row {back_row + 1}")

    def bot_colors(self) -> list:
        taken = [human.color for human in self.humans]
        colors = [color for color in SettingsRacing.OPPONENT_COLORS if color not in taken]
        # the red car (no color suffix) joins the bots when no human drives it
        if None not in taken:
            colors.append(None)
        return colors

    def make_rival(self, seed: int, laps: int) -> RacerRacing:
        return RacerRacing(
            car=PlayerRacing(self.racing_track),
            race=RaceRacing(laps=laps),
            driver=DriverRacing(
                seed=seed,
                speed_cap=SettingsRacing.RIVAL_SPEED,
                block_chance=SettingsRacing.RIVAL_BLOCK_CHANCE,
                rival=True,
                catchup=True
            ),
            color=SettingsRacing.RIVAL_COLOR,
            rival=True
        )

    def place(self, racer: RacerRacing, row: int, side: int):
        """
            Grid slot: 'row' rows behind the front row, side 0 left / 1 right of the center lane.
        """
        z = self.length - SettingsRacing.START_BEHIND_LINE - row * SettingsRacing.GRID_ROW_GAP
        racer.car.z = float(z % self.length)

        centers = TrackRacing.lane_centers(self.racing_track.get_racing_sub_segment(z).racing_width_factor)
        middle = len(centers) // 2
        racer.car.x = centers[middle + 1] if side == 1 else centers[middle - 1]

        if racer.driver is not None:
            racer.driver.target_x = racer.car.x

    # -------------------------
    # queries
    # -------------------------

    def progress(self, racer: RacerRacing) -> float:
        return racer.progress(self.length)

    def road_half_width_world(self, distance: float) -> float:
        segment = self.racing_track.get_racing_sub_segment(distance=distance)
        return SettingsRacing.ROAD_HALF_WIDTH_WORLD * segment.racing_width_factor

    def position_of(self, racer: RacerRacing) -> int:
        if racer not in self.standings:
            return len(self.standings)
        return self.standings.index(racer) + 1

    def others(self, racer: RacerRacing) -> List[RacerRacing]:
        """
            Every racer but this one (the cars another view sees).
        """
        return [other for other in self.racers if other is not racer]

    def nearest_human(self, racer: RacerRacing) -> RacerRacing:
        """
            The human closest to this racer along the race.
        """
        if len(self.humans) == 1:
            return self.human
        progress = self.progress(racer)
        return min(self.humans, key=lambda human: abs(self.progress(human) - progress))

    @property
    def all_ended(self) -> bool:
        """
            Every car has finished or run dry: the standings are final.
        """
        return all(racer.race.ended for racer in self.racers)

    def bots(self) -> List[RacerRacing]:
        return [racer for racer in self.racers if not racer.human and racer is not self.rival]

    # -------------------------
    # simulation
    # -------------------------

    def update(self, delta_time: float):
        """
            One step for the AI racers (the humans were stepped by the engine), then contacts,
            finishes and standings.
        """
        self.update_on_road()
        for racer in self.racers:
            if racer.human or (self.ending and racer.race.ended):
                continue
            self.step_ai(racer, delta_time)
            if self.ending:
                self.measure_pace(racer, delta_time)

        self.resolve_contacts()
        self.record_finishes()
        # nobody sees the order behind the black screen: it is sorted when the last car is in
        if not self.ending or self.all_ended:
            self.update_standings()

    def step_ai(self, racer: RacerRacing, delta_time: float):
        race = racer.race
        car = racer.car

        race.update(delta_time)

        inputs = racer.driver.inputs(racer, self, delta_time)
        crossings = car.update(
            delta_time,
            steer=inputs['steer'],
            accelerate=inputs['accelerate'],
            brake=inputs['brake'],
            nitro=inputs['nitro'],
            active=race.racing
        )

        for _ in range(crossings):
            race.cross_line()

        if car.fuel <= 0.0 and not car.pit.active and car.speed < SettingsRacing.OUT_OF_FUEL_SPEED:
            race.run_out_of_fuel()

    def resolve_contacts(self):
        """
            Two cars closer than CAR_LENGTH along the track that overlap sideways bump:
            from behind, the car behind is held to BUMP_SPEED_FACTOR of the car ahead;
            side by side, both are pushed apart. Only speed and x change.
        """
        # most pairs are far apart, whichever way around the lap: leave them out first (contacts
        # never change z)
        places = [(racer, racer.car.z) for racer in self.on_road]
        near = SettingsRacing.CAR_LENGTH
        far = self.length - near
        for index, (first, first_z) in enumerate(places):
            for second, second_z in places[index + 1:]:
                if near <= abs(first_z - second_z) <= far:
                    continue
                self.contact(first, second)

    def contact(self, first: RacerRacing, second: RacerRacing):
        if first.car.pit.active or second.car.pit.active:
            return

        gap = MathTools.wrap_delta(first.car.z, second.car.z, self.length)
        if abs(gap) >= SettingsRacing.CAR_LENGTH:
            return

        road_half_width = self.road_half_width_world(first.car.z)
        if abs(first.car.x - second.car.x) * road_half_width >= 2.0 * SettingsRacing.CAR_HALF_WIDTH_WORLD:
            return

        if first.car.bump_timer > 0.0 and second.car.bump_timer > 0.0:
            return

        front, back = (second, first) if gap > 0.0 else (first, second)

        # the car behind pushes away from the one ahead (left when level, by grid order);
        # in the single-file pit lane nobody is pushed sideways into the barrels
        side = MathTools.sign(back.car.x - front.car.x)
        if side == 0:
            side = -1 if back.grid_index < front.grid_index else 1
        area = self.racing_track.pit
        if area is not None and (area.in_lane(first.car.z, first.car.x) or area.in_lane(second.car.z, second.car.x)):
            side = 0

        if abs(gap) >= SettingsRacing.CAR_LENGTH * 0.5 and back.car.speed > front.car.speed:
            back.car.bump(side=side, speed_limit=front.car.speed * SettingsRacing.BUMP_SPEED_FACTOR)
            front.car.bump(side=0)
        else:
            back.car.bump(side=side)
            front.car.bump(side=-side)

    def record_finishes(self):
        """
            Cars that finished this step join the finish order, the one farther past the line first.
        """
        finished = [
            racer for racer in self.racers
            if racer.race.state == RaceRacing.STATE_FINISHED and racer not in self.finish_order
        ]
        finished.sort(key=lambda racer: (-racer.car.z, racer.grid_index))
        for racer in finished:
            self.finish_order.append(racer)
            logging.info(f"finish {len(self.finish_order)}: {racer} in {racer.race.total_time:.2f}s")

    def update_standings(self):
        running = [racer for racer in self.racers if racer not in self.finish_order]
        running.sort(key=lambda racer: (-self.progress(racer), racer.grid_index))
        self.standings = list(self.finish_order) + running

    def update_on_road(self):
        """
            A car that ran dry would hold up everyone behind it for good, so the others drive
            through it. During the ending the finished cars are out of the way too.
        """
        self.on_road = [
            racer for racer in self.racers
            if racer.race.state != RaceRacing.STATE_OUT_OF_FUEL and not (self.ending and racer.race.ended)
        ]

    # -------------------------
    # ending: the others finish behind the black screen
    # -------------------------

    def start_ending(self):
        self.ending = True
        self.driven = 0.0
        self.capped = 0.0

    def cruise_speed(self, racer: RacerRacing) -> float:
        return racer.driver.speed_cap * SettingsRacing.MAX_SPEED * racer.car.spec.top_speed

    def measure_pace(self, racer: RacerRacing, delta_time: float):
        # a launch, a pit stop or a jam is not its pace
        if racer.race.racing and racer.car.speed > 0.5 * self.cruise_speed(racer):
            self.driven += racer.car.speed * delta_time
            self.capped += self.cruise_speed(racer) * delta_time

    def finish_remaining(self):
        """
            Estimate the finish of the cars still running, so every car has a place and a time.
            They come in after the cars that really crossed the line.
        """
        running = [racer for racer in self.racers if racer.race.racing and not racer.human]
        times = {racer: racer.race.total_time + self.time_to_finish(racer) for racer in running}
        running.sort(key=lambda racer: (times[racer], racer.grid_index))
        for racer in running:
            racer.race.finish_at(times[racer])
            self.finish_order.append(racer)
            logging.info(f"finish {len(self.finish_order)}: {racer} in {racer.race.total_time:.2f}s (estimated)")
        self.update_standings()

    def time_to_finish(self, racer: RacerRacing) -> float:
        """
            Seconds this AI car still needs: the distance left at its cruise speed (less what the
            whole field loses to curves and traffic), plus the pit stops its tank asks for (or the
            rest of the one it is in).
        """
        car = racer.car
        driver = racer.driver
        left = max(0.0, racer.race.laps * self.length - self.progress(racer))

        share = self.driven / self.capped if self.capped > 0.0 else 1.0
        time = left / (self.cruise_speed(racer) * share)

        if car.pit.active:
            fill = max(0.0, driver.pit_fuel - car.fuel)
            return time + SettingsRacing.ENDING_PIT_TIME / 2 + fill / SettingsRacing.PIT_FUEL_RATE

        needed = left * driver.fuel_per_slice(racer, self)
        if self.racing_track.pit is not None and needed > car.fuel:
            fill = needed * SettingsRacing.PIT_FILL_MARGIN - car.fuel
            time += math.ceil(fill) * SettingsRacing.ENDING_PIT_TIME + fill / SettingsRacing.PIT_FUEL_RATE
        return time

    # -------------------------
    # debug tools
    # -------------------------

    def keep_bots(self, count: int):
        """
            Keep only the first 'count' bots (the human and the rival always stay).
        """
        bots = self.bots()
        removed = bots[max(0, count):]
        self.racers = [racer for racer in self.racers if racer not in removed]
        self.finish_order = [racer for racer in self.finish_order if racer not in removed]
        self.update_on_road()
        self.update_standings()

    def place_rival(self, gap: float):
        """
            Put the rival 'gap' slices ahead of the human (negative: behind), in its lane, at its speed.
        """
        human = self.human
        rival = self.rival
        target = self.progress(human) + gap

        if target < 0.0:
            rival.race.line_started = False
            rival.race.lap = 1
            rival.car.z = float(max(0.0, target + self.length) % self.length)
        else:
            lap = min(rival.race.laps, int(target // self.length) + 1)
            rival.race.line_started = True
            rival.race.lap = lap
            rival.car.z = float((target - (lap - 1) * self.length) % self.length)

        rival.car.x = human.car.x
        rival.car.speed = human.car.speed
        if rival.driver is not None:
            rival.driver.target_x = None
        self.update_standings()
