import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.segment_racing import SubSegmentRacing, SegmentColorsRacing, SegmentObjectsRacing
from src.retrogear.racing.settings_racing import SettingsRacing
from src.retrogear.racing.road_racing import RoadRacing, ColorsRacing, ObjectsRacing
from src.retrogear.racing.prop_racing import PropRacing

from src.retrogear.render.backdrop_render import BackdropRender
from src.retrogear.render.sky_render import SkyRender
from src.retrogear.render.traffic_render import TrafficRender

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class RacingRender(IEngine):
    def __init__(self, racing_track: TrackRacing=None):
        self.racing_track = racing_track

        # size of one view of the split screen (pixel art resolution)
        self.view_width: int = SettingsRacing.VIEW_WIDTH
        self.view_height: int = SettingsRacing.VIEW_HEIGHT

        self.center_screen_x: int = self.view_width // 2
        self.horizon_y: int = SettingsRacing.HORIZON_Y

        self.depth: float = SettingsRacing.MAX_VISIBLE_SLICE_Z * SettingsRacing.DEPTH_FACTOR

        # camera, set from outside (it follows the player)
        self.camera_z: float = 0.0
        self.camera_offset: float = 0.0

        # projected slices of the last render, and the hill clip line for each slice
        self.p_road = []
        self.clip_y = []

        self.sky_render = SkyRender()
        self.backdrop_render = BackdropRender(racing_track.backdrop if racing_track is not None else None)

        # other cars on the road (racers), drawn between the props by depth
        self.traffic = []
        self.traffic_render = TrafficRender(night=racing_track is not None and racing_track.night)

    def set_racing_track(self,
                         racing_track: TrackRacing
        ):
        """
            Set the racing track to be rendered.
        """
        self.racing_track = racing_track
        self.backdrop_render.backdrop = racing_track.backdrop
        self.traffic_render.night = racing_track.night

    def set_traffic(self, racers: list):
        """
            Cars to draw in this view (every racer but the followed one).
        """
        self.traffic = racers

    def follow(self, camera_z: float, camera_offset: float):
        """
            Place the camera (distance along the track, lateral offset in world units).
        """
        self.camera_z = camera_z
        self.camera_offset = camera_offset

    def perspective(self, distance: float):
        return self.depth / (distance + 0.1)

    def project(
            self,
            slice_z: int,
            x_offset: int,
            curve_accumulator: int,
            elevator_accumulator: int,
            width_factor: float=1.0
        ) -> RoadRacing:
        perspective = self.perspective(slice_z)

        relative_z = self.horizon_y - elevator_accumulator + (SettingsRacing.CAMERA_HEIGHT * perspective)
        relative_x = self.center_screen_x + (curve_accumulator + x_offset) * perspective

        road_width = self.view_width * (width_factor * perspective) * SettingsRacing.ROAD_WIDTH_PERSPECTIVE
        left_road = int(relative_x - road_width)
        right_road = int(relative_x + road_width)

        return RoadRacing(
            slice_z=slice_z,
            left_road=left_road,
            right_road=right_road,
            relative_z=relative_z,
            width_factor=width_factor
        )
    
    def project_road(self):
        p_road: [RoadRacing] = []

        heading_accumulator = 0.0
        curve_accumulator = 0.0
        elevator_accumulator = 0.0

        # project road
        for slice_z in range(0, SettingsRacing.MAX_VISIBLE_SLICE_Z):
            world_z = self.camera_z + slice_z

            segment = self.racing_track.get_racing_sub_segment(distance=world_z)

            heading_accumulator += segment.racing_curve_factor
            curve_accumulator += heading_accumulator
            elevator_accumulator += segment.racing_elevation_factor * SettingsRacing.ELEVATION_SCALE

            road: RoadRacing = self.project(
                slice_z=slice_z,
                x_offset=self.camera_offset,
                curve_accumulator=curve_accumulator,
                elevator_accumulator=elevator_accumulator,
                width_factor=segment.racing_width_factor
            )

            p_road.append((road, segment))

        return p_road

    def lerp_road(self, p_road):
        r_road: [RoadRacing] = []

        # lerp road line to next road line 
        for index_road in range(0, len(p_road)):
            current_road: RoadRacing = p_road[index_road - 1][0]
            road_next: RoadRacing = p_road[index_road][0]

            segment: SubSegmentRacing = p_road[index_road - 1][1]

            dy = current_road.relative_z - road_next.relative_z

            # if the segment is behind something already drawn (hill clipping), we ignore it.
            if dy <= 0.0:
                continue

            relative_current = int(MathTools.ceil(current_road.relative_z))
            relative_next = int(MathTools.ceil(road_next.relative_z))

            # ignore everything outside the screen.
            if  relative_current <= 0.0 or \
                relative_current >= self.view_height * 1.2:
                continue

            # lerp road with current road and next road
            for relative_z in range(relative_next, relative_current):
                t = (relative_z - relative_next) / dy

                left_road = MathTools.lerp(road_next.left_road, current_road.left_road, t)
                right_road = MathTools.lerp(road_next.right_road, current_road.right_road, t)
                width_road = MathTools.lerp(road_next.width_factor, current_road.width_factor, t)

                t_road:RoadRacing = RoadRacing(
                    left_road=left_road,
                    right_road=right_road,
                    slice_z=current_road.slice_z,
                    relative_z=relative_z,
                    absolute_z=current_road.absolute_z,
                    relative_t=t,
                    width_factor=width_road
                )
                
                r_road.append((t_road, segment))

        return r_road
    
    def stribe_mod(self,
            road: RoadRacing,
            factor:float = 1.0,
        ) -> bool:
    
        stribe = road.slice_z
        displacement = self.camera_z

        phase = (stribe + displacement + 1.0) / factor

        return MathTools.floor(phase) % 2

    def event(self, event):
        '''
            Event management method
        '''
        pass

    def update(self, delta_time: float):
        """
            Update the renderer state (the camera is set by follow()).
        """
        pass

    def build_clip(self, p_road):
        """
            clip_y[k]: highest screen row of the road nearer than slice k (hill clipping for props).
        """
        clip_y = [float(self.view_height)]
        for road, _ in p_road:
            clip_y.append(min(clip_y[-1], road.relative_z))
        return clip_y

    def render(self, screen):
        """
            Render sky, backdrop, road and the props farther than the car.
        """
        if self.racing_track is None:
            return

        p_road = self.project_road()
        r_road = self.lerp_road(p_road)

        self.p_road = p_road
        self.clip_y = self.build_clip(p_road)

        # draw sky and backdrop, flush on the farthest road row
        horizon_y = self.horizon_y
        if len(r_road) > 0:
            horizon_y = min(road.relative_z for road, _ in r_road)

        self.sky_render.horizon_y = horizon_y
        self.sky_render.render(screen, self.racing_track.sky)

        self.backdrop_render.horizon_y = horizon_y
        self.backdrop_render.render(screen)

        # draw road line
        for road, segment in reversed(r_road):
            self.render_road(
                screen,
                road=road,
                colors=segment.racing_colors,
                objects=segment.racing_objects
            )

            self.render_stribe_track_line(
                screen=screen,
                road=road,
                colors=segment.racing_colors,
                objects=segment.racing_objects
            )

            self.render_stribe_border_line(
                screen=screen,
                road=road,
                colors=segment.racing_colors,
                objects=segment.racing_objects
            )

        self.render_props(screen, near=False)

    def render_near_props(self, screen):
        """
            Props nearer than the car, drawn after it.
        """
        if self.racing_track is None or len(self.p_road) == 0:
            return
        self.render_props(screen, near=True)

    def render_props(self, screen, near: bool):
        """
            Props and cars from far to near. A prop on world index j sits between slices k and k-1
            (k = j - floor(camera_z)), interpolated by the camera's fractional distance. A car is
            drawn before the props of the first slice nearer than it.
        """
        base_z = MathTools.floor(self.camera_z)
        fraction = self.camera_z - base_z

        cars = self.cars_by_depth(near)
        next_car = 0

        for slice_z in range(len(self.p_road) - 1, 0, -1):
            depth = slice_z - fraction
            if (depth <= SettingsRacing.CAR_Z_OFFSET) != near:
                continue

            while next_car < len(cars) and cars[next_car][0] > depth:
                self.render_traffic_car(screen, depth=cars[next_car][0], racer=cars[next_car][1])
                next_car += 1

            props = self.racing_track.get_props_at(base_z + slice_z)
            if len(props) == 0:
                continue

            road_far = self.p_road[slice_z][0]
            road_near = self.p_road[slice_z - 1][0]

            base_y = MathTools.lerp(road_far.relative_z, road_near.relative_z, fraction)
            center_x = MathTools.lerp(road_far.center_road, road_near.center_road, fraction)
            # its own slice gives the width: the nearer one has another width where the road steps
            half_width = self.unit_half_width(road_far, road_near, fraction) * road_far.width_factor
            perspective = MathTools.lerp(self.perspective(slice_z), self.perspective(slice_z - 1), fraction)
            clip_y = self.clip_y[slice_z]

            for prop in props:
                if prop.kind == PropRacing.KIND_GANTRY:
                    self.render_gantry(
                        screen=screen,
                        prop=prop,
                        center_x=center_x,
                        base_y=base_y,
                        half_width=half_width,
                        clip_y=clip_y
                    )
                else:
                    self.render_prop(
                        screen=screen,
                        prop=prop,
                        center_x=center_x,
                        base_y=base_y,
                        half_width=half_width,
                        perspective=perspective,
                        clip_y=clip_y
                    )

        # cars nearer than every slice of this pass
        while next_car < len(cars):
            self.render_traffic_car(screen, depth=cars[next_car][0], racer=cars[next_car][1])
            next_car += 1

    def cars_by_depth(self, near: bool) -> list:
        """
            (depth, racer) of the visible cars of this pass, far to near.
            Depth is the distance in slices from the camera.
        """
        if len(self.traffic) == 0 or len(self.p_road) < 2:
            return []

        length = self.racing_track.get_max_distance()
        far_limit = len(self.p_road) - 1
        cars = []
        for racer in self.traffic:
            depth = (racer.car.z - self.camera_z) % length
            if depth < SettingsRacing.MIN_CAR_DEPTH or depth >= far_limit:
                continue
            if (depth <= SettingsRacing.CAR_Z_OFFSET) != near:
                continue
            cars.append((depth, racer))

        cars.sort(key=lambda item: (-item[0], item[1].grid_index))
        return cars

    @staticmethod
    def unit_half_width(road_a: RoadRacing, road_b: RoadRacing, t: float) -> float:
        """
            Half the width a road of width factor 1.0 has on the screen between two projected slices.
        """
        return MathTools.lerp(road_a.road_width / road_a.width_factor, road_b.road_width / road_b.width_factor, t) / 2

    def road_at_depth(self, depth: float) -> tuple:
        """
            (center_x, base_y, half width of a road of width factor 1.0, perspective, clip_y) at a
            fractional depth, interpolated like the props between the projected slices around it.
        """
        index = MathTools.floor(depth)
        t = depth - index

        road_near = self.p_road[index][0]
        road_far = self.p_road[index + 1][0]

        center_x = MathTools.lerp(road_near.center_road, road_far.center_road, t)
        base_y = MathTools.lerp(road_near.relative_z, road_far.relative_z, t)
        unit_half_width = self.unit_half_width(road_near, road_far, t)
        perspective = MathTools.lerp(self.perspective(index), self.perspective(index + 1), t)

        return center_x, base_y, unit_half_width, perspective, self.clip_y[index + 1]

    def render_traffic_car(self, screen, depth: float, racer):
        center_x, base_y, unit_half_width, perspective, clip_y = self.road_at_depth(depth)

        # lane x against the eased view width, like the camera, so the car slides where the road steps
        half_width = unit_half_width * self.racing_track.view_width_factor(racer.car.z)

        self.traffic_render.render_car(
            screen=screen,
            racer=racer,
            center_x=center_x,
            base_y=base_y,
            half_width=half_width,
            perspective=perspective,
            clip_y=clip_y,
            blit=self.blit_clipped
        )

    def render_prop(self,
                    screen,
                    prop: PropRacing,
                    center_x: float,
                    base_y: float,
                    half_width: float,
                    perspective: float,
                    clip_y: float
        ):
        """
            One sprite, bottom-center anchored on the road row, scaled by perspective.
        """
        image = assets.get(prop.sprite)
        bounds = assets.get_bounds(prop.sprite)

        scale = perspective * SettingsRacing.PROP_WORLD_SCALE * prop.scale
        width = int(round(image.get_width() * scale))
        height = int(round(image.get_height() * scale))
        if width < 1 or height < 1 or height > SettingsRacing.MAX_PROP_HEIGHT:
            return

        x = center_x + prop.x * half_width
        left = int(x - width / 2)
        top = int(round(base_y - bounds.bottom * scale))

        surface = assets.get_scaled(prop.sprite, width, height, flip=prop.flip)
        self.blit_clipped(screen, surface, left, top, clip_y)

    def render_gantry(self,
                      screen,
                      prop: PropRacing,
                      center_x: float,
                      base_y: float,
                      half_width: float,
                      clip_y: float
        ):
        """
            Start/finish gantry: the left half sprite plus its mirror, spanning the road.
        """
        image = assets.get(prop.sprite)
        bounds = assets.get_bounds(prop.sprite)

        scale = half_width * SettingsRacing.GANTRY_SPAN / image.get_width()
        width = int(round(image.get_width() * scale))
        height = int(round(image.get_height() * scale))
        if width < 1 or height < 1 or height > SettingsRacing.MAX_PROP_HEIGHT:
            return

        top = int(round(base_y - bounds.bottom * scale))
        center = int(center_x)

        left_half = assets.get_scaled(prop.sprite, width, height)
        right_half = assets.get_scaled(prop.sprite, width, height, flip=True)

        self.blit_clipped(screen, left_half, center - width, top, clip_y)
        self.blit_clipped(screen, right_half, center, top, clip_y)

    def blit_clipped(self, screen, surface, left: int, top: int, clip_y: float, special_flags: int = 0):
        """
            Blit only the rows above clip_y (a nearer hill hides the rest).
        """
        width = surface.get_width()
        if left >= self.view_width or left + width <= 0:
            return

        visible_height = min(surface.get_height(), int(clip_y) - top)
        if visible_height <= 0:
            return

        screen.blit(surface, (left, top), area=pygame.Rect(0, 0, width, visible_height), special_flags=special_flags)

    def render_road(self,
                    screen,
                    road: RoadRacing,
                    colors: ColorsRacing,
                    objects: ObjectsRacing
        ):
        if self.stribe_mod(
            road,
            SettingsRacing.LANE_TRACK_STRIBE_FACTOR
        ):
            road_color = colors.road_color_a
            slope_color = colors.glass_color_a
        else:
            road_color = colors.road_color_b
            slope_color = colors.glass_color_b

        # draw road
        pygame.draw.line(
            screen, 
            road_color,
            (road.left_road, road.relative_z),
            (road.right_road, road.relative_z)
        )

        # draw slope (left and right)
        pygame.draw.line(
            screen, 
            slope_color,
            (0, road.relative_z),
            (road.left_road, road.relative_z)
        )

        pygame.draw.line(
            screen, 
            slope_color,
            (road.right_road, road.relative_z),
            (self.view_width, road.relative_z)
        )
       
    def render_stribe_track_line(self,
                      screen,
                      road: RoadRacing,
                      colors: ColorsRacing,
                      objects: ObjectsRacing
        ):
    
        if self.stribe_mod(
            road,
            SettingsRacing.LANE_TRACK_STRIBE_FACTOR
        ):
            stribe_color = colors.lane_color
        else:
            stribe_color = colors.road_color_b

        # two lines per whole unit of width, splitting the road into equal lanes
        n_lines = TrackRacing.lane_lines(road.width_factor)
        lane_spacing = road.road_width / (n_lines + 1)

        road_width_normalized = MathTools.normalize(road.road_width / road.width_factor, 0.0, 1.0) * 0.5
        lane_width_factor = road_width_normalized * SettingsRacing.LANE_TRACK_WIDTH_FACTOR

        for i in range(1, n_lines + 1):
            line_x = road.left_road + lane_spacing * i

            pygame.draw.line(
                screen,
                stribe_color,
                (line_x - lane_width_factor, road.relative_z),
                (line_x + lane_width_factor, road.relative_z)
            )

    def render_stribe_border_line(self,
                      screen,
                      road: RoadRacing,
                      colors: ColorsRacing,
                      objects: ObjectsRacing
        ):
        if self.stribe_mod(
            road,
            SettingsRacing.LANE_BORDER_STRIBE_FACTOR
        ):
            stribe_color = colors.lane_border_color_a
        else:
            stribe_color = colors.lane_border_color_b

        road_width_normalized = MathTools.normalize(road.road_width / road.width_factor, 0.0, 1.0)
        lane_width_factor = road_width_normalized * SettingsRacing.LANE_BORDER_WIDTH_FACTOR

        # Left Line
        pygame.draw.line(
           screen, 
           stribe_color,
           (road.left_road - lane_width_factor, road.relative_z), 
           (road.left_road + lane_width_factor, road.relative_z)
        )
    
        # Right Line
        pygame.draw.line(
           screen, 
           stribe_color,
           (road.right_road - lane_width_factor, road.relative_z), 
           (road.right_road + lane_width_factor, road.relative_z)
        )

