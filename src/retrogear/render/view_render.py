from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.racer_racing import RacerRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.render.racing_render import RacingRender
from src.retrogear.render.car_render import CarRender
from src.retrogear.render.hud_render import HudRender
from src.retrogear.render.pit_render import PitRender

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class ViewRender(IEngine):
    """
        One half of the split screen, following one racer: its camera (RacingRender),
        its car fixed at the bottom (CarRender) and its HUD (HudRender). While its car is
        in the pit, the half shows the pit from above instead (PitRender).
        Draw order: road, far props and cars, own car, near props and cars (or the pit), HUD.
    """
    def __init__(self,
                 racing_track: TrackRacing,
                 racer: RacerRacing,
                 field_racing,
                 input_recorder=None,
                 show_banner: bool = True
        ):
        self.racing_track = racing_track
        self.racer = racer
        self.field_racing = field_racing

        self.racing_render = RacingRender(racing_track)
        self.car_render = CarRender(racer.car, color=racer.color)
        self.pit_render = PitRender(racer)
        self.hud_render = HudRender(
            racing_track=racing_track,
            player_racing=racer.car,
            race_racing=racer.race,
            input_recorder=input_recorder,
            field_racing=field_racing,
            racer=racer,
            show_banner=show_banner
        )

        self.follow()

    def event(self, event):
        self.racing_render.event(event)

    def follow(self):
        """
            Camera behind the car: same lane position (against the eased view width, so it slides
            where the road steps to another width), CAR_Z_OFFSET slices back.
        """
        car = self.racer.car
        length = self.racing_track.get_max_distance()

        camera_z = (car.z - SettingsRacing.CAR_Z_OFFSET) % length
        camera_offset = -car.x * SettingsRacing.ROAD_HALF_WIDTH_WORLD * self.racing_track.view_width_factor(car.z)

        self.racing_render.follow(camera_z=camera_z, camera_offset=camera_offset)

    def update(self, delta_time: float):
        car = self.racer.car

        self.racing_render.backdrop_render.scroll(
            curve=car.segment.racing_curve_factor,
            distance=car.speed * delta_time
        )
        self.follow()

        self.car_render.update(delta_time)
        self.racing_render.traffic_render.update(delta_time)
        self.pit_render.update(delta_time)
        self.hud_render.update(delta_time)

    def render(self, screen):
        self.racing_render.set_traffic(self.field_racing.others(self.racer))

        if self.pit_render.showing():
            self.pit_render.render(screen)
        else:
            self.racing_render.render(screen)
            self.car_render.render(screen)
            self.racing_render.render_near_props(screen)
        self.hud_render.render(screen)
