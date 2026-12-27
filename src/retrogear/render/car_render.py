import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.color_palette import ColorPalette

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class CarRender(IEngine):
    """
        The followed car, fixed at the bottom center of its view: shadow, body frame,
        brake lights, nitro flames, tire smoke and sparks. Effects are drawn at half size.
        'color' picks the body color variant (car_straight_<color>); None is the red car.
        At 'night' a pool of light takes the place of the shadow.
    """
    # measured on the full-size art, as (columns from the center of the frame, row): the flames'
    # centers and the road under the rear tires, by body frame. The turning frames are drawn to
    # the left and mirrored with the body
    EXHAUSTS = {
        'car_straight': ((-29.0, 62.0), (27.0, 62.0)),
        'car_left': ((-15.0, 62.0), (33.0, 62.0)),
    }
    REAR_TIRES = {
        'car_straight': ((-55.0, 74.0), (55.0, 74.0)),
        'car_left': ((-42.0, 74.0), (42.0, 74.0)),
    }
    WHEEL_CENTERS_X = (4.5, 59.5)
    SPARK_CENTERS = {-1: (6.0, 14.0), 1: (58.0, 14.0)}

    # rows from the center of the pool of light up to the bottom of the full-size car sprite
    POOL_RISE = 6.0

    EFFECT_SCALE = 0.5
    FRAME_TIME = 0.08

    # speeds (subsegments per second) for tire smoke
    SMOKE_OFFROAD_SPEED = 2.0
    SMOKE_BRAKE_SPEED = 20.0
    SMOKE_LAUNCH_SPEED = 12.0

    # smoke of a strong curve: a puff lasts SKID_TIME seconds, and each rear tire has SKID_PUFFS
    # of them in the air. A puff goes through the smoke frames (at these scales) while it moves
    # this far out to the side and up, in pixels of the full-size car
    SKID_TIME = 0.33
    SKID_PUFFS = 3
    SKID_REACH = (40.0, 14.0)
    SKID_SCALES = (1.0, 1.25, 1.25)

    def __init__(self, player_racing: PlayerRacing, color: str = None, night: bool = False):
        self.player_racing = player_racing
        self.color = color
        self.night = night
        self.anim_time: float = 0.0

        self.car_width = int(SettingsRacing.CAR_SPRITE_WIDTH * SettingsRacing.CAR_SCREEN_SCALE)
        self.car_height = int(SettingsRacing.CAR_SPRITE_HEIGHT * SettingsRacing.CAR_SCREEN_SCALE)

        self.flame_frames = assets.get_sequence('nitro_flame')
        self.smoke_frames = assets.get_sequence('tire_smoke')
        self.spark_frames = assets.get_sequence('spark')

    def event(self, event):
        pass

    def update(self, delta_time: float):
        self.anim_time += delta_time

    def frame_index(self, count: int, frame_time: float = FRAME_TIME) -> int:
        if count == 0:
            return 0
        return int(self.anim_time / frame_time) % count

    def car_position(self, screen) -> tuple:
        left = screen.get_width() // 2 - self.car_width // 2
        top = screen.get_height() - SettingsRacing.CAR_BOTTOM_MARGIN - self.car_height

        # bumpy ride off the road
        player = self.player_racing
        if player.offroad and player.speed > self.SMOKE_OFFROAD_SPEED:
            top -= self.frame_index(2, 0.05)

        return left, top

    def body_frame(self) -> tuple:
        """
            (asset name, mirrored) for the followed car.
        """
        return CarRender.body_name(self.player_racing, self.color)

    @staticmethod
    def body_name(car: PlayerRacing, color: str = None) -> tuple:
        """
            (asset name, mirrored) of a car's body. Turning frames are used when their art exists.
            A color variant adds '_<color>'; a frame missing in that color falls back to the
            color's straight frame, then to the red frame.
        """
        name, flip = 'car_straight', False

        if car.turn != 0 and car.speed > 0.0:
            steer_name = 'car_left_hard' if car.offroad else 'car_left_light'
            if not assets.exists(steer_name):
                steer_name = 'car_left_light'
            if assets.exists(steer_name):
                name, flip = steer_name, car.turn > 0

        if name == 'car_straight' and car.braking and assets.exists('car_brake_lights'):
            name = 'car_brake_lights'

        return CarRender.colored(name, color), flip

    @staticmethod
    def colored(name: str, color: str = None) -> str:
        if color is None:
            return name
        if assets.exists(f"{name}_{color}"):
            return f"{name}_{color}"
        if assets.exists(f"car_straight_{color}"):
            return f"car_straight_{color}"
        return name

    @staticmethod
    def shadow_name(name: str) -> str:
        """
            Shadow of a body frame: the turning car has its own, mirrored with the body.
        """
        if name.startswith('car_left') and assets.exists('car_shadow_left'):
            return 'car_shadow_left'
        return 'car_shadow'

    @staticmethod
    def pool_image(scale: float) -> pygame.Surface:
        """
            Pool of light at this scale of the full-size car: two flat ovals on black, to be added
            to the road (BLEND_RGB_ADD).
        """
        size = SettingsRacing.NIGHT_POOL_SIZE
        pool = pygame.Surface(size)
        rim = pygame.Rect((0, 0), size)
        core = pygame.Rect(0, 0, int(size[0] * SettingsRacing.NIGHT_POOL_CORE), int(size[1] * SettingsRacing.NIGHT_POOL_CORE))
        core.center = rim.center
        pygame.draw.ellipse(pool, ColorPalette.NIGHT_POOL_RIM, rim)
        pygame.draw.ellipse(pool, ColorPalette.NIGHT_POOL_CORE, core)
        return pygame.transform.scale(pool, (max(1, int(round(size[0] * scale))), max(1, int(round(size[1] * scale)))))

    @staticmethod
    def frame_points(table: dict, name: str, flip: bool) -> tuple:
        """
            Points of a body frame from EXHAUSTS or REAR_TIRES, mirrored with it (any color).
        """
        points = table['car_straight']
        for frame, frame_points in table.items():
            if name.startswith(frame):
                points = frame_points
        return tuple((-x, y) for x, y in points) if flip else points

    @staticmethod
    def skid_puffs(car: PlayerRacing, name: str, flip: bool) -> list:
        """
            Smoke of a strong curve on the rear tires of a body frame, the oldest puffs first, as
            (columns from the center of the frame, row of the base, scale, smoke frame index).
        """
        # the smoke builds up (no puff is older than it) and trails off (no new ones at its end)
        oldest = car.skid_time / CarRender.SKID_TIME
        youngest = 1.0 - car.skid_timer / CarRender.SKID_TIME

        ages = []
        for tire, point in enumerate(CarRender.frame_points(CarRender.REAR_TIRES, name, flip)):
            for puff in range(CarRender.SKID_PUFFS):
                # share of its life, from 0 to 1; the tires take turns, so they do not puff together
                age = (oldest + (puff + tire * 0.5) / CarRender.SKID_PUFFS) % 1.0
                if youngest <= age <= oldest:
                    ages.append((age, point))

        puffs = []
        reach_x, reach_y = CarRender.SKID_REACH
        for age, (x, y) in sorted(ages, reverse=True):
            stage = int(age * len(CarRender.SKID_SCALES))
            x += reach_x * age if x > 0 else -reach_x * age
            puffs.append((x, y - reach_y * age, CarRender.SKID_SCALES[stage], stage))
        return puffs

    def render(self, screen):
        left, top = self.car_position(screen)

        if self.night:
            self.render_pool(screen, left, top)
        else:
            self.render_shadow(screen, left, top)
        self.render_body(screen, left, top)
        self.render_smoke(screen, left, top)
        self.render_skid(screen, left, top)
        self.render_flames(screen, left, top)
        self.render_sparks(screen, left, top)

    def render_shadow(self, screen, left: int, top: int):
        body_name, flip = self.body_frame()
        name = self.shadow_name(body_name)
        if not assets.exists(name):
            return
        image = assets.get(name)
        width = int(image.get_width() * SettingsRacing.CAR_SCREEN_SCALE)
        height = int(image.get_height() * SettingsRacing.CAR_SCREEN_SCALE)
        shadow = assets.get_scaled(name, width, height, flip=flip)
        screen.blit(shadow, (left + (self.car_width - width) // 2, top + self.car_height - height + 3))

    def render_pool(self, screen, left: int, top: int):
        scale = SettingsRacing.CAR_SCREEN_SCALE
        pool = self.pool_image(scale)
        center_y = top + self.car_height - self.POOL_RISE * scale
        screen.blit(
            pool,
            (left + (self.car_width - pool.get_width()) // 2, int(center_y - pool.get_height() / 2)),
            special_flags=pygame.BLEND_RGB_ADD
        )

    def render_body(self, screen, left: int, top: int):
        name, flip = self.body_frame()
        body = assets.get_scaled(name, self.car_width, self.car_height, flip=flip)
        screen.blit(body, (left, top))

    def render_effect(self, screen, name: str, center_x: float, center_y: float, scale: float = EFFECT_SCALE):
        image = assets.get(name)
        width = int(image.get_width() * scale)
        height = int(image.get_height() * scale)
        effect = assets.get_scaled(name, width, height)
        screen.blit(effect, (int(center_x - width / 2), int(center_y - height / 2)))

    def render_flames(self, screen, left: int, top: int):
        if not self.player_racing.nitro_active or len(self.flame_frames) == 0:
            return
        name = self.flame_frames[self.frame_index(len(self.flame_frames), 0.05)]
        scale = SettingsRacing.CAR_SCREEN_SCALE
        for x, y in self.frame_points(self.EXHAUSTS, *self.body_frame()):
            self.render_effect(screen, name, left + self.car_width / 2 + x * scale, top + y * scale)

    def smoking(self) -> bool:
        player = self.player_racing
        if player.skidding:
            # a strong curve has its own smoke
            return False
        if player.offroad and player.speed > self.SMOKE_OFFROAD_SPEED:
            return True
        if player.braking and player.speed > self.SMOKE_BRAKE_SPEED:
            return True
        return player.accelerating and 0.0 < player.speed < self.SMOKE_LAUNCH_SPEED

    def render_smoke(self, screen, left: int, top: int):
        if not self.smoking() or len(self.smoke_frames) == 0:
            return
        name = self.smoke_frames[self.frame_index(len(self.smoke_frames))]
        image = assets.get(name)
        height = int(image.get_height() * self.EFFECT_SCALE)
        for wheel_x in self.WHEEL_CENTERS_X:
            self.render_effect(screen, name, left + wheel_x, top + self.car_height + 2 - height / 2)

    def render_skid(self, screen, left: int, top: int):
        """
            Smoke off the rear tires in a strong curve.
        """
        if not self.player_racing.skidding or len(self.smoke_frames) == 0:
            return
        scale = SettingsRacing.CAR_SCREEN_SCALE
        for x, y, size, stage in self.skid_puffs(self.player_racing, *self.body_frame()):
            name = self.smoke_frames[stage % len(self.smoke_frames)]
            center_x = left + self.car_width / 2 + x * scale
            center_y = top + y * scale - assets.get(name).get_height() * size * scale / 2
            self.render_effect(screen, name, center_x, center_y, scale=size * scale)

    def render_sparks(self, screen, left: int, top: int):
        player = self.player_racing
        if player.spark_timer <= 0.0 or len(self.spark_frames) == 0:
            return
        name = self.spark_frames[self.frame_index(len(self.spark_frames), 0.05)]
        spark_x, spark_y = self.SPARK_CENTERS.get(player.last_hit_side, self.SPARK_CENTERS[1])
        # sparks stay at full size, half size is too small to read
        self.render_effect(screen, name, left + spark_x, top + spark_y, scale=1.0)
