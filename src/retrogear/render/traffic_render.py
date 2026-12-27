import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.render.car_render import CarRender

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class TrafficRender(IEngine):
    """
        The other cars seen from a view: projected and scaled like props (PROP_WORLD_SCALE),
        bottom-anchored on their road row and clipped by nearer hills. Shadow, body frame in
        the car's color (brake lights included), nitro flames, the tire smoke of a strong curve
        and the sparks of a hit or a bump. At 'night' a pool of light takes the place of the shadow.
    """
    # position on the full-size car sprite (128x72), measured from car_straight
    SPARK_CENTERS = {-1: (12.0, 28.0), 1: (116.0, 28.0)}
    SHADOW_OFFSET = 6.0

    FLAME_FRAME_TIME = 0.05
    SPARK_FRAME_TIME = 0.05
    # sparks at this many times the car's scale (the followed car draws them at full size on a half-size body)
    SPARK_SCALE = 2.0

    def __init__(self, night: bool = False):
        self.night = night
        self.anim_time: float = 0.0
        self.flame_frames = assets.get_sequence('nitro_flame')
        self.smoke_frames = assets.get_sequence('tire_smoke')
        self.spark_frames = assets.get_sequence('spark')

    def event(self, event):
        pass

    def update(self, delta_time: float):
        self.anim_time += delta_time

    def render(self, screen):
        pass

    def render_car(self,
                   screen,
                   racer,
                   center_x: float,
                   base_y: float,
                   half_width: float,
                   perspective: float,
                   clip_y: float,
                   blit
        ):
        """
            One car on the road row (center_x, base_y). 'blit' draws a surface clipped at clip_y.
        """
        car = racer.car
        name, flip = CarRender.body_name(car, racer.color)
        bounds = assets.get_bounds(name)

        scale = perspective * SettingsRacing.PROP_WORLD_SCALE
        width = int(round(SettingsRacing.CAR_SPRITE_WIDTH * scale))
        height = int(round(SettingsRacing.CAR_SPRITE_HEIGHT * scale))
        if width < 2 or height < 1 or height > SettingsRacing.MAX_PROP_HEIGHT:
            return

        x = center_x + car.x * half_width
        left = int(x - width / 2)
        top = int(round(base_y - bounds.bottom * scale))

        if self.night:
            self.render_pool(screen, left + width // 2, top + height, scale, clip_y, blit)
        else:
            self.render_shadow(screen, left, top, scale, clip_y, blit, CarRender.shadow_name(name), flip)

        body = assets.get_scaled(name, width, height, flip=flip)
        blit(screen, body, left, top, clip_y)

        center = left + SettingsRacing.CAR_SPRITE_WIDTH * scale / 2
        if car.skidding:
            self.render_skid(screen, center, top, scale, clip_y, blit, CarRender.skid_puffs(car, name, flip))

        if car.nitro_active:
            exhausts = CarRender.frame_points(CarRender.EXHAUSTS, name, flip)
            self.render_flames(screen, center, top, scale, clip_y, blit, exhausts)

        if car.spark_timer > 0.0:
            self.render_sparks(screen, car, left, top, scale, clip_y, blit)

    def render_shadow(self, screen, left: int, top: int, scale: float, clip_y: float, blit, name: str, flip: bool):
        if not assets.exists(name):
            return
        image = assets.get(name)
        width = int(round(image.get_width() * scale))
        height = int(round(image.get_height() * scale))
        if width < 2 or height < 1:
            return
        car_width = int(round(SettingsRacing.CAR_SPRITE_WIDTH * scale))
        car_height = int(round(SettingsRacing.CAR_SPRITE_HEIGHT * scale))
        shadow = assets.get_scaled(name, width, height, flip=flip)
        shadow_top = top + car_height - height + int(round(self.SHADOW_OFFSET * scale))
        blit(screen, shadow, left + (car_width - width) // 2, shadow_top, clip_y)

    def render_pool(self, screen, center_x: int, bottom: int, scale: float, clip_y: float, blit):
        pool = CarRender.pool_image(scale)
        pool_left = center_x - pool.get_width() // 2
        pool_top = int(bottom - CarRender.POOL_RISE * scale - pool.get_height() / 2)
        blit(screen, pool, pool_left, pool_top, clip_y, special_flags=pygame.BLEND_RGB_ADD)

    def render_skid(self, screen, center: float, top: int, scale: float, clip_y: float, blit, puffs: list):
        """
            Smoke off the rear tires in a strong curve ('puffs' from the center of the car).
        """
        if len(self.smoke_frames) == 0:
            return
        for x, y, size, stage in puffs:
            name = self.smoke_frames[stage % len(self.smoke_frames)]
            image = assets.get(name)
            width = int(round(image.get_width() * size * scale))
            height = int(round(image.get_height() * size * scale))
            if width < 2 or height < 2:
                continue
            puff = assets.get_scaled(name, width, height)
            blit(screen, puff, int(center + x * scale - width / 2), int(top + y * scale - height), clip_y)

    def render_flames(self, screen, center: float, top: int, scale: float, clip_y: float, blit, exhausts: tuple):
        """
            A flame on each exhaust ('exhausts' from the center of the car).
        """
        if len(self.flame_frames) == 0:
            return
        name = self.flame_frames[int(self.anim_time / self.FLAME_FRAME_TIME) % len(self.flame_frames)]
        image = assets.get(name)
        width = int(round(image.get_width() * scale))
        height = int(round(image.get_height() * scale))
        if width < 2 or height < 2:
            return
        flame = assets.get_scaled(name, width, height)
        for exhaust_x, exhaust_y in exhausts:
            center_x = center + exhaust_x * scale
            center_y = top + exhaust_y * scale
            blit(screen, flame, int(center_x - width / 2), int(center_y - height / 2), clip_y)

    def render_sparks(self, screen, car, left: int, top: int, scale: float, clip_y: float, blit):
        if len(self.spark_frames) == 0:
            return
        name = self.spark_frames[int(self.anim_time / self.SPARK_FRAME_TIME) % len(self.spark_frames)]
        image = assets.get(name)
        spark_scale = min(1.0, scale * self.SPARK_SCALE)
        width = int(round(image.get_width() * spark_scale))
        height = int(round(image.get_height() * spark_scale))
        if width < 2 or height < 2:
            return
        spark = assets.get_scaled(name, width, height)
        spark_x, spark_y = self.SPARK_CENTERS.get(car.last_hit_side, self.SPARK_CENTERS[1])
        center_x = left + spark_x * scale
        center_y = top + spark_y * scale
        blit(screen, spark, int(center_x - width / 2), int(center_y - height / 2), clip_y)
