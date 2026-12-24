from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.settings_racing import SettingsRacing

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
        Player car fixed at the bottom center: shadow, body frame, brake lights,
        nitro flames, tire smoke and sparks. Effects are drawn at half size.
    """
    # positions on the half-size car (64x36), measured from car_straight
    EXHAUST_CENTERS = ((17.5, 28.0), (45.5, 28.0))
    WHEEL_CENTERS_X = (4.5, 59.5)
    SPARK_CENTERS = {-1: (6.0, 14.0), 1: (58.0, 14.0)}

    EFFECT_SCALE = 0.5
    FRAME_TIME = 0.08

    # speeds (subsegments per second) for tire smoke
    SMOKE_OFFROAD_SPEED = 2.0
    SMOKE_BRAKE_SPEED = 20.0
    SMOKE_LAUNCH_SPEED = 12.0

    def __init__(self, player_racing: PlayerRacing):
        self.player_racing = player_racing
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
            (asset name, mirrored). Steering frames are used when their art exists.
        """
        player = self.player_racing

        if player.steer != 0 and player.speed > 0.0:
            name = 'car_left_hard' if player.offroad else 'car_left_light'
            if not assets.exists(name):
                name = 'car_left_light'
            if assets.exists(name):
                return name, player.steer > 0

        if player.braking and assets.exists('car_brake_lights'):
            return 'car_brake_lights', False

        return 'car_straight', False

    def render(self, screen):
        left, top = self.car_position(screen)

        self.render_shadow(screen, left, top)
        self.render_body(screen, left, top)
        self.render_smoke(screen, left, top)
        self.render_flames(screen, left, top)
        self.render_sparks(screen, left, top)

    def render_shadow(self, screen, left: int, top: int):
        if not assets.exists('car_shadow'):
            return
        image = assets.get('car_shadow')
        width = int(image.get_width() * SettingsRacing.CAR_SCREEN_SCALE)
        height = int(image.get_height() * SettingsRacing.CAR_SCREEN_SCALE)
        shadow = assets.get_scaled('car_shadow', width, height)
        screen.blit(shadow, (left + (self.car_width - width) // 2, top + self.car_height - height + 3))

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
        for exhaust_x, exhaust_y in self.EXHAUST_CENTERS:
            self.render_effect(screen, name, left + exhaust_x, top + exhaust_y + 3)

    def smoking(self) -> bool:
        player = self.player_racing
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

    def render_sparks(self, screen, left: int, top: int):
        player = self.player_racing
        if player.spark_timer <= 0.0 or len(self.spark_frames) == 0:
            return
        name = self.spark_frames[self.frame_index(len(self.spark_frames), 0.05)]
        spark_x, spark_y = self.SPARK_CENTERS.get(player.last_hit_side, self.SPARK_CENTERS[1])
        # sparks stay at full size, half size is too small to read
        self.render_effect(screen, name, left + spark_x, top + spark_y, scale=1.0)
