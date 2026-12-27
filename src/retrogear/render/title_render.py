import math
import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.demo_racing import DemoRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.render.bitmap_font_render import BitmapFontRender
from src.retrogear.render.view_render import ViewRender

from src.retrogear.utils.color_palette import ColorPalette
from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class TitleRender(IEngine):
    """
        What the menus are drawn over, on the full canvas: a race driven by the AI (DemoRacing)
        at sunset, under a dithered sky with stars and a sliced sun. The title screen adds the logo,
        with a shine sweeping over it, and its options on slanted plates.
        Everything is drawn by code from the game's own art; the animation follows the simulation
        steps, so it replays exactly.
    """
    # the race view (VIEW_HEIGHT rows) sits over a dark strip kept for the help line
    SCENE_Y = 100
    FOOTER_Y = SCENE_Y + SettingsRacing.VIEW_HEIGHT

    # sky: the colors are spread down to this row, each one dithered into the next over this
    # share of its height (2x2 thresholds)
    SKY_BOTTOM = 152
    DITHER = ((0.125, 0.625), (0.875, 0.375))
    DITHER_SHARE = 0.5
    STARS = 46
    STARS_BOTTOM = 84
    TWINKLE_TIME = 0.35

    # sun: center row, radius, and its slits as (rows under the center, thickness)
    SUN_Y = 136
    SUN_RADIUS = 36
    SUN_SLITS = ((-18, 1), (-11, 1), (-4, 2), (3, 2), (10, 3))

    LOGO_NAME = 'title_logo'
    LOGO_Y = 4
    # the shine crosses the logo in SHINE_TIME, once every SHINE_PERIOD seconds
    SHINE_PERIOD = 4.0
    SHINE_TIME = 0.7
    SHINE_BANDS = ((0, 7), (10, 2))
    SHINE_SLANT = 0.5

    # option plates, one under the other: size, slant, first row and the rows between them
    PLATE_SIZE = (112, 18)
    PLATE_SKEW = 8
    PLATE_TOP = 54
    PLATE_GAP = 7
    CURSOR_TIME = 0.15

    def __init__(self, default_track: str):
        self.default_track = default_track
        self.font = BitmapFontRender()
        self.anim_time: float = 0.0

        # built when a menu is first shown
        self.demo = None
        self.view = None

        size = (SettingsRacing.VIEW_WIDTH, SettingsRacing.VIEW_HEIGHT)
        self.scene = pygame.Surface(size, pygame.SRCALPHA)
        self.near = pygame.Surface(size, pygame.SRCALPHA)
        self.sky = None
        self.stars = []
        self.logo_face = None
        # built plates, by (text, chosen)
        self.plates = {}

    def event(self, event):
        pass

    def open(self):
        """
            Start the race behind the menus (the first time only).
        """
        if self.demo is not None:
            return
        self.demo = DemoRacing(self.default_track)
        # nothing behind the hills: the title has its own sky
        self.demo.racing_track.sky = (0, 0, 0, 0)
        self.view = ViewRender(
            racing_track=self.demo.racing_track,
            racer=self.demo.star,
            field_racing=self.demo.field_racing
        )

    def update(self, delta_time: float):
        self.open()
        self.anim_time += delta_time
        self.demo.update(delta_time)
        self.view.update(delta_time)

    def render(self, screen):
        self.open()
        self.render_sky(screen)
        self.render_scene(screen)
        pygame.draw.rect(screen, ColorPalette.HUD_PANEL, (0, self.FOOTER_Y, screen.get_width(), screen.get_height() - self.FOOTER_Y))

    # -------------------------
    # sky
    # -------------------------

    def render_sky(self, screen):
        if self.sky is None:
            self.sky = self.build_sky(screen.get_size())
            self.stars = self.build_stars(screen.get_width())
        screen.blit(self.sky, (0, 0))

        moment = int(self.anim_time / self.TWINKLE_TIME)
        for index, (x, y, bright) in enumerate(self.stars):
            # now and then a star goes dim for a moment
            dim = MathTools.hash01(index, moment) < 0.12
            screen.set_at((x, y), ColorPalette.TITLE_STARS[0 if bright and not dim else 1])

    def build_sky(self, size: tuple) -> pygame.Surface:
        """
            The colors of TITLE_SKY from the top to SKY_BOTTOM, with the sun over them.
        """
        width, height = size
        colors = ColorPalette.TITLE_SKY
        sky = pygame.Surface(size)
        for y in range(height):
            for x in range(width):
                sky.set_at((x, y), self.dithered(colors, y / self.SKY_BOTTOM, x, y))

        self.draw_sun(sky, width // 2)
        return sky

    def dithered(self, colors: tuple, share: float, x: int, y: int) -> tuple:
        """
            Color of a pixel at this share (0 to 1) of a run of colors: flat bands, dithered into
            one another.
        """
        place = MathTools.clamp_range(share, 0.0, 1.0) * (len(colors) - 1)
        index = min(int(place), len(colors) - 2)
        blend = (place - index - 0.5) / self.DITHER_SHARE + 0.5
        return colors[index + 1 if blend > self.DITHER[y % 2][x % 2] else index]

    def draw_sun(self, sky, center_x: int):
        gaps = {self.SUN_Y + row + step for row, thickness in self.SUN_SLITS for step in range(thickness)}
        for y in range(self.SUN_Y - self.SUN_RADIUS, self.SUN_Y + self.SUN_RADIUS):
            if y in gaps:
                continue
            rows = y + 0.5 - self.SUN_Y
            half = int(round(math.sqrt(max(0.0, self.SUN_RADIUS ** 2 - rows ** 2))))
            for x in range(center_x - half, center_x + half):
                sky.set_at((x, y), self.dithered(ColorPalette.TITLE_SUN, rows / self.SUN_RADIUS + 1.0, x, y))

    def build_stars(self, width: int) -> list:
        """
            (x, y, bright), fewer toward the horizon.
        """
        stars = []
        for index in range(self.STARS):
            x = int(MathTools.hash01(index, 1) * width)
            y = int(MathTools.hash01(index, 2) ** 1.6 * self.STARS_BOTTOM)
            stars.append((x, y, MathTools.hash01(index, 3) < 0.4))
        return stars

    # -------------------------
    # race
    # -------------------------

    def render_scene(self, screen):
        """
            The view of the race in the light of the sunset; the star keeps its own colors.
        """
        view = self.view
        road = view.racing_render
        road.set_traffic(self.demo.field_racing.others(self.demo.star))

        road.render(self.scene)
        self.scene.fill(ColorPalette.TITLE_LIGHT, special_flags=pygame.BLEND_RGB_MULT)
        view.car_render.render(self.scene)

        self.near.fill((0, 0, 0, 0))
        road.render_near_props(self.near)
        self.near.fill(ColorPalette.TITLE_LIGHT, special_flags=pygame.BLEND_RGB_MULT)
        self.scene.blit(self.near, (0, 0))

        screen.blit(self.scene, (0, self.SCENE_Y))

    # -------------------------
    # title screen
    # -------------------------

    def render_title(self, screen, options: tuple, cursor: int):
        self.render_logo(screen)
        for index, option in enumerate(options):
            self.render_plate(screen, option, index, chosen=index == cursor)

    def render_logo(self, screen):
        center_x = screen.get_width() // 2
        if not assets.exists(self.LOGO_NAME):
            self.font.draw_centered(screen, "RETROGEAR", center_x, self.LOGO_Y + 12, scale=3)
            return

        logo = assets.get(self.LOGO_NAME)
        left = center_x - logo.get_width() // 2
        screen.blit(logo, (left, self.LOGO_Y))

        moment = self.anim_time % self.SHINE_PERIOD
        if moment < self.SHINE_TIME:
            screen.blit(self.build_shine(logo, moment / self.SHINE_TIME), (left, self.LOGO_Y))

    def build_shine(self, logo, share: float) -> pygame.Surface:
        """
            Two slanted white bands, only over the letters (never on their black outline).
        """
        width, height = logo.get_size()
        if self.logo_face is None:
            self.logo_face = pygame.Surface((width, height), pygame.SRCALPHA)
            for y in range(height):
                for x in range(width):
                    pixel = logo.get_at((x, y))
                    if pixel.a > 0 and pixel.r > 0:
                        self.logo_face.set_at((x, y), ColorPalette.WHITE)

        slant = int(height * self.SHINE_SLANT)
        reach = width + slant + sum(self.SHINE_BANDS[-1])
        start = int(share * reach) - sum(self.SHINE_BANDS[-1])

        shine = pygame.Surface((width, height), pygame.SRCALPHA)
        for offset, thickness in self.SHINE_BANDS:
            left = start + offset
            pygame.draw.polygon(shine, ColorPalette.WHITE, [
                (left, 0), (left + thickness - 1, 0), (left + thickness - 1 - slant, height - 1), (left - slant, height - 1)
            ])
        shine.blit(self.logo_face, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return shine

    def render_plate(self, screen, text: str, index: int, chosen: bool):
        """
            One option on a slanted plate. The chosen one only lights up, with the cursor beside
            it: the plates never move.
        """
        width, height = self.PLATE_SIZE
        left = (screen.get_width() - width - self.PLATE_SKEW) // 2
        top = self.PLATE_TOP + index * (height + self.PLATE_GAP)

        if (text, chosen) not in self.plates:
            self.plates[(text, chosen)] = self.build_plate(text, chosen)
        screen.blit(self.plates[(text, chosen)], (left - 2, top - 2))

        if chosen and assets.exists('menu_cursor'):
            cursor = assets.get_scaled('menu_cursor', 16, 16)
            nudge = int(self.anim_time / self.CURSOR_TIME) % 4
            screen.blit(cursor, (left - 20 + (nudge if nudge < 3 else 1), top + 2))

    def plate_slant(self, row: int) -> int:
        """
            Columns a row of a plate leans to the right (the top row the most).
        """
        last = self.PLATE_SIZE[1] - 1
        return int(round((last - MathTools.clamp_range(row, 0, last)) * self.PLATE_SKEW / last))

    def build_plate(self, text: str, chosen: bool) -> pygame.Surface:
        """
            A plate with a 2-px black outline, two tones dithered into each other and its text in
            bold letters that lean with it, like the logo.
        """
        width, height = self.PLATE_SIZE
        plate = pygame.Surface((width + self.PLATE_SKEW + 4, height + 4), pygame.SRCALPHA)
        colors = ColorPalette.TITLE_PLATE_HOT if chosen else ColorPalette.TITLE_PLATE

        for row in range(-2, height + 2):
            slant = self.plate_slant(row)
            pygame.draw.line(plate, ColorPalette.BLACK, (slant, row + 2), (slant + width + 3, row + 2))
            if not 0 <= row < height:
                continue
            for x in range(width):
                if row == 0:
                    color = colors[0]
                elif row < height // 2 - 1:
                    color = colors[1]
                elif row < height // 2 + 1:
                    color = colors[1 + (x + row) % 2]
                else:
                    color = colors[2]
                plate.set_at((slant + 2 + x, row + 2), color)

        letters = pygame.Surface((width, height), pygame.SRCALPHA)
        color = ColorPalette.BLACK if chosen else ColorPalette.TITLE_PLATE_TEXT
        text_x = (width - self.font.text_width(text, 2)) // 2
        for bold in (0, 1):
            self.font.draw(letters, text, text_x + bold, 2, color=color, scale=2)
        for row in range(height):
            plate.blit(letters, (self.plate_slant(row) + 2, row + 2), area=pygame.Rect(0, row, width, 1))
        return plate
