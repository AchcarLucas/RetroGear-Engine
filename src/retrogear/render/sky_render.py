import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class SkyRender(IEngine):
    """
        The sky of a view: one color, or a (top, horizon) pair drawn as flat bands dithered into
        one another. The bands go up and down with the horizon, like the backdrop, so a crest
        shows more of the top color.
    """
    def __init__(self):
        self.horizon_y: float = SettingsRacing.HORIZON_Y

        # the bands, built once per pair of colors and width
        self.strip = None
        self.strip_key = None

    def event(self, event):
        pass

    def update(self, delta_time: float):
        pass

    def render(self, screen, sky: tuple):
        if not isinstance(sky[0], tuple):
            screen.fill(sky)
            return

        top_color, horizon_color = sky
        strip = self.get_strip(sky, screen.get_width())
        strip_top = int(self.horizon_y) - SettingsRacing.SKY_BANDS_RISE - strip.get_height()

        # the top color above the bands, and the horizon color under them
        screen.fill(horizon_color)
        if strip_top > 0:
            screen.fill(top_color, (0, 0, screen.get_width(), strip_top))
        screen.blit(strip, (0, strip_top))

    def get_strip(self, sky: tuple, width: int) -> pygame.Surface:
        if self.strip_key != (sky, width):
            self.strip = self.build_strip(sky, width)
            self.strip_key = (sky, width)
        return self.strip

    def build_strip(self, sky: tuple, width: int) -> pygame.Surface:
        height = SettingsRacing.SKY_BANDS_HEIGHT
        last = SettingsRacing.SKY_BANDS - 1
        colors = [
            tuple(int(round(MathTools.lerp(a, b, index / last))) for a, b in zip(*sky))
            for index in range(SettingsRacing.SKY_BANDS)
        ]

        strip = pygame.Surface((width, height))
        for y in range(height):
            for x in range(width):
                strip.set_at((x, y), MathTools.dithered(colors, y / height, x, y))
        return strip
