import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.racer_racing import RacerRacing

from src.retrogear.render.bitmap_font_render import BitmapFontRender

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

class PitRender(IEngine):
    """
        The pit stop seen from above, like the reference, in the half of the car being served
        (a human's or the rival's). The half cuts to it once the car has braked on the road: the
        car rolls slowly into the box, the crew steps up and works while the tank fills, steps
        back, and the car pulls away slowly; then the half goes back to the road. The track's own
        colors paint it: the roadside and its kerb on top, the pit lane with the box, the barrel
        line and the racing lane below. The tank level stays written under the box; a human also
        gets a quick "ACCELERATE TO GO" when the car is in the box and when the tank is full.
    """
    CAR_NAME = 'car_top'
    PUMP_NAME = 'pit_pump'
    CREW_NAME = 'pit_crew'

    # rows inside a 256x112 view: roadside down to EDGE_BOTTOM (its last KERB_HEIGHT rows are
    # the kerb), the pit lane down to LANE_BOTTOM, the barrel line, then the racing lane
    EDGE_BOTTOM = 34
    KERB_HEIGHT = 4
    KERB_WIDTH = 8
    LANE_BOTTOM = 86
    BARREL_SIZE = 6
    BARREL_GAP = 4
    LANE_DASH = (12, 12)
    LANE_DASH_Y = 110

    # the car in its box, the pump above it (below the HUD timer) and a helper on each side
    CAR_Y = 48
    BOX_MARGIN = 4
    BOX_BORDER = 2
    PUMP_Y = 14
    CREW_OFFSET = 26
    # rows of a helper over the car while it works, and between them while the car is moving
    CREW_OVERLAP = 4
    CREW_BACK = 6

    # seconds: a helper's way to the car and back, one crew frame while the tank fills, a quick message
    CREW_STEP_TIME = 0.35
    CREW_FRAME_TIME = 0.2
    MESSAGE_TIME = 1.5

    FUEL_Y = 92
    HELP_Y = 101

    def __init__(self, racer: RacerRacing):
        self.racer = racer
        self.font = BitmapFontRender()
        self.crew_frames = assets.get_sequence(self.CREW_NAME)
        # service time at which the tank became full during this stop
        self.full_at = None

    def event(self, event):
        pass

    def update(self, delta_time: float):
        car = self.racer.car
        if not car.pit.active:
            self.full_at = None
        elif car.fuel >= 1.0 and self.full_at is None:
            self.full_at = car.pit.service_time

    def showing(self) -> bool:
        return self.racer.car.pit.in_scene

    def crew_step(self) -> float:
        """
            0 while the crew stands back from a moving car, 1 once it is at the car.
        """
        pit = self.racer.car.pit
        if pit.serving:
            return min(1.0, pit.service_time / self.CREW_STEP_TIME)
        if pit.leaving:
            return max(0.0, 1.0 - pit.roll_time / self.CREW_STEP_TIME)
        return 0.0

    # -------------------------
    # render
    # -------------------------

    def render(self, screen):
        if not self.showing():
            return

        colors = self.racer.car.segment.racing_colors
        self.render_ground(screen, colors)
        self.render_box(screen)
        self.render_car(screen)
        self.render_crew(screen)
        self.render_text(screen)

    def render_ground(self, screen, colors):
        width, height = screen.get_size()

        # roadside, then its kerb in alternating blocks
        screen.fill(colors.glass_color_a)
        kerb_top = self.EDGE_BOTTOM - self.KERB_HEIGHT
        for index, left in enumerate(range(0, width, self.KERB_WIDTH)):
            color = colors.lane_border_color_a if index % 2 == 0 else colors.lane_border_color_b
            pygame.draw.rect(screen, color, (left, kerb_top, self.KERB_WIDTH, self.KERB_HEIGHT))

        # pit lane, barrel line (the tops of the stacks), racing lane with a dashed lane line
        pygame.draw.rect(screen, colors.road_color_a, (0, self.EDGE_BOTTOM, width, self.LANE_BOTTOM - self.EDGE_BOTTOM))
        pygame.draw.rect(screen, colors.road_color_b, (0, self.LANE_BOTTOM, width, height - self.LANE_BOTTOM))
        for left in range(0, width, self.BARREL_SIZE + self.BARREL_GAP):
            barrel = pygame.Rect(left, self.LANE_BOTTOM, self.BARREL_SIZE, self.BARREL_SIZE)
            pygame.draw.rect(screen, colors.lane_border_color_b, barrel)
            pygame.draw.rect(screen, colors.lane_border_color_a, barrel.inflate(-2, -2))

        dash, gap = self.LANE_DASH
        for left in range(0, width, dash + gap):
            pygame.draw.rect(screen, ColorPalette.WHITE, (left, self.LANE_DASH_Y, dash, 1))

    def car_size(self) -> tuple:
        if assets.exists(self.CAR_NAME):
            return assets.get(self.CAR_NAME).get_size()
        return (64, 32)

    def box_rect(self, screen) -> pygame.Rect:
        car_width, car_height = self.car_size()
        left = (screen.get_width() - car_width) // 2
        return pygame.Rect(left, self.CAR_Y, car_width, car_height).inflate(2 * self.BOX_MARGIN, 2 * self.BOX_MARGIN)

    def render_box(self, screen):
        box = self.box_rect(screen)
        pygame.draw.rect(screen, ColorPalette.HUD_WARNING, box, self.BOX_BORDER)

        if assets.exists(self.PUMP_NAME):
            pump = assets.get(self.PUMP_NAME)
            screen.blit(pump, (box.centerx - pump.get_width() // 2, self.PUMP_Y))

    def car_name(self) -> str:
        color = self.racer.color
        if color is not None and assets.exists(f"{self.CAR_NAME}_{color}"):
            return f"{self.CAR_NAME}_{color}"
        return self.CAR_NAME

    def render_car(self, screen):
        """
            The car comes in from behind and leaves ahead, in the driving direction: to the right
            for a pit on the left of the road (the roadside is above it), mirrored for a pit on
            the right.
        """
        width = screen.get_width()
        car_width, car_height = self.car_size()
        box_left = (width - car_width) // 2

        area = self.racer.car.racing_track.pit
        mirrored = area is not None and area.side > 0
        # both edges of the view are this far from the box
        distance = box_left + car_width
        left = int(round(box_left + self.racer.car.pit.travel * (-distance if mirrored else distance)))

        name = self.car_name()
        if not assets.exists(name):
            pygame.draw.rect(screen, ColorPalette.CAR_DOTS.get(self.racer.color, ColorPalette.WHITE), (left, self.CAR_Y, car_width, car_height))
            return
        image = assets.get(name)
        if mirrored:
            image = pygame.transform.flip(image, True, False)
        screen.blit(image, (left, self.CAR_Y))

    def render_crew(self, screen):
        """
            A helper on each side of the pump: they step up to the car in the box, work while the
            tank fills and step back when it leaves.
        """
        if len(self.crew_frames) == 0:
            return

        step = self.crew_step()
        car = self.racer.car
        working = car.pit.serving and step >= 1.0 and car.fuel < 1.0
        frame = int(car.pit.service_time / self.CREW_FRAME_TIME) % len(self.crew_frames) if working else 0
        crew = assets.get(self.crew_frames[frame])

        overlap = int(round(MathTools.lerp(-self.CREW_BACK, self.CREW_OVERLAP, step)))
        top = self.CAR_Y - crew.get_height() + overlap
        center = screen.get_width() // 2
        for offset in (-self.CREW_OFFSET, self.CREW_OFFSET):
            screen.blit(crew, (center + offset - crew.get_width() // 2, top))

    def render_text(self, screen):
        car = self.racer.car
        if not car.pit.serving:
            return

        center = screen.get_width() // 2
        time = car.pit.service_time
        if car.fuel >= 1.0:
            self.font.draw_outlined(screen, "FULL TANK", center, self.FUEL_Y, color=ColorPalette.MENU_BAR)
        else:
            self.font.draw_outlined(screen, f"FUEL {int(car.fuel * 100)}%", center, self.FUEL_Y)

        if not self.racer.human:
            return
        since_full = car.pit.service_time - self.full_at if self.full_at is not None else None
        if time < self.MESSAGE_TIME or (since_full is not None and since_full < self.MESSAGE_TIME):
            self.font.draw_outlined(screen, "ACCELERATE TO GO", center, self.HELP_Y, color=ColorPalette.HUD_WARNING)
