import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.flow_racing import FlowRacing
from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.track_library_racing import TrackLibraryRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.render.bitmap_font_render import BitmapFontRender
from src.retrogear.render.car_render import CarRender
from src.retrogear.render.championship_render import ChampionshipRender
from src.retrogear.render.hud_render import HudRender
from src.retrogear.render.title_render import TitleRender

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

class MenuRender(IEngine):
    """
        Every screen outside the race, over the full canvas: title, players, car, pause, the
        ending of a race and its results, and the cup screens (ChampionshipRender). It only draws what FlowRacing holds, over the scene of the title
        (TitleRender).
    """
    BLINK_TIME = 0.4

    LINE = 14
    RESULTS_LINE = 8
    RESULTS_TOP = 29
    # room for the line under the last place that stays in the cup
    RESULTS_GAP = 3

    # panels let the scene show through (0 clear, 255 solid); the pause also darkens the race,
    # and the screens after the title darken its scene
    PANEL_ALPHA = 168
    PAUSE_DIM = 110
    SCENE_DIM = 90
    FADE_STEPS = 8

    # bars of the car screen: (label, value of a spec), drawn between these two values
    BARS = (
        ("SPEED", lambda spec: spec.top_speed, 0.92, 1.06),
        ("ACCEL", lambda spec: spec.acceleration, 0.85, 1.15),
        ("GRIP", lambda spec: spec.grip, 0.80, 1.15),
        ("ECONOMY", lambda spec: 2.0 - spec.fuel_use, 0.75, 1.25),
    )
    BAR_WIDTH = 80

    def __init__(self, flow: FlowRacing):
        self.flow = flow
        self.font = BitmapFontRender()
        self.title_render = TitleRender(default_track=flow.track)
        self.anim_time: float = 0.0

        self.championship_render = ChampionshipRender(flow, self)

        # race shown by the results screen, set by the engine
        self.field_racing = None

        # minimap pictures of the track screen, by track, translucent panel fills, by size,
        # and the layers that darken what is under a panel, by strength
        self.outlines = {}
        self.panels = {}
        self.dims = {}

    def event(self, event):
        pass

    def update(self, delta_time: float):
        self.anim_time += delta_time
        if not self.flow.in_race and not self.flow.ending:
            self.title_render.update(delta_time)
            self.championship_render.update(delta_time)

    def blink(self) -> bool:
        return int(self.anim_time / self.BLINK_TIME) % 2 == 0

    def render(self, screen):
        flow = self.flow

        if flow.in_options and flow.in_race:
            self.render_dim(screen, self.PAUSE_DIM)
            self.render_volumes(screen)
            return
        if flow.paused and flow.in_race:
            self.render_pause(screen)
            return
        if flow.ending:
            self.render_ending(screen)
            return

        self.title_render.render(screen)
        if flow.screen == FlowRacing.SCREEN_TITLE:
            self.title_render.render_title(screen, FlowRacing.TITLE_OPTIONS, flow.cursor)
            self.render_help(screen, "ENTER: OK   ESC: QUIT")
            return

        self.render_dim(screen, self.SCENE_DIM)
        if flow.in_options:
            self.render_volumes(screen)
            return
        if flow.screen == FlowRacing.SCREEN_PLAYERS:
            self.render_players(screen)
        elif flow.screen == FlowRacing.SCREEN_CAR:
            self.render_car(screen)
        elif flow.screen == FlowRacing.SCREEN_RESULTS:
            self.render_results(screen)
        else:
            self.championship_render.render(screen)

        # leaving a cup between two races
        if flow.paused:
            self.render_pause(screen)

    # -------------------------
    # pieces
    # -------------------------

    def render_dim(self, screen, strength: int):
        """
            Darken the whole screen (0 not at all, 255 black).
        """
        dim = self.dims.get(strength)
        if dim is None:
            dim = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            dim.fill((0, 0, 0, strength))
            self.dims[strength] = dim
        screen.blit(dim, (0, 0))

    def render_panel(self, screen, rect: pygame.Rect):
        """
            A dark translucent panel with a white border.
        """
        fill = self.panels.get(rect.size)
        if fill is None:
            fill = pygame.Surface(rect.size, pygame.SRCALPHA)
            fill.fill((*ColorPalette.HUD_PANEL, self.PANEL_ALPHA))
            self.panels[rect.size] = fill
        screen.blit(fill, rect.topleft)
        pygame.draw.rect(screen, ColorPalette.HUD_PANEL_BORDER, rect, 1)

    def render_heading(self, screen, text: str):
        self.font.draw_centered(screen, text, screen.get_width() // 2, 12, scale=2)

    def render_help(self, screen, text: str):
        self.font.draw_centered(screen, text, screen.get_width() // 2, TitleRender.FOOTER_Y + 2)

    def render_cursor(self, screen, x: int, y: int):
        if assets.exists('menu_cursor'):
            screen.blit(assets.get('menu_cursor'), (x, y))
        else:
            pygame.draw.polygon(screen, ColorPalette.HUD_WARNING, [(x, y), (x + 5, y + 3), (x, y + 6)])

    def render_options(self, screen, options: tuple, center_x: int, top: int):
        """
            Vertical list; the chosen line is yellow, with the cursor beside it.
        """
        widest = max(self.font.text_width(option) for option in options)
        for index, option in enumerate(options):
            y = top + index * self.LINE
            chosen = index == self.flow.cursor
            self.font.draw_centered(screen, option, center_x, y, color=ColorPalette.HUD_WARNING if chosen else None)
            if chosen:
                self.render_cursor(screen, center_x - widest // 2 - 14, y)

    # -------------------------
    # screens
    # -------------------------

    def render_players(self, screen):
        center_x = screen.get_width() // 2
        self.render_heading(screen, "PLAYERS")

        panel = pygame.Rect(center_x - 108, 52, 216, 134)
        self.render_panel(screen, panel)
        self.render_options(screen, FlowRacing.PLAYERS_OPTIONS, center_x, panel.y + 12)

        if self.flow.cursor == 0:
            lines = ("DRIVE  ARROWS / WASD", "NITRO  SPACE", "GEARS  Q / E", "THE RIVAL DRIVES BELOW")
        else:
            lines = ("TOP  WASD", "NITRO SPACE  GEARS Q / E", "BOTTOM  ARROWS", "NITRO M OR RIGHT CTRL", "GEARS  COMMA / PERIOD")
        for index, line in enumerate(lines):
            self.font.draw_centered(screen, line, center_x, panel.y + 52 + index * self.LINE)

        self.render_help(screen, "ENTER: OK   ESC: BACK")

    def render_car(self, screen):
        flow = self.flow
        spec = SettingsRacing.CARS[flow.cursor]
        center_x = screen.get_width() // 2

        self.render_heading(screen, f"PLAYER {flow.chooser + 1}" if flow.players > 1 else "YOUR CAR")

        panel = pygame.Rect(center_x - 100, 34, 200, 164)
        self.render_panel(screen, panel)

        body = assets.get(CarRender.colored('car_straight', spec.color))
        screen.blit(body, (center_x - body.get_width() // 2, panel.y + 2))
        self.render_side_arrows(screen, panel, panel.y + 36)
        self.font.draw_centered(screen, spec.name, center_x, panel.y + 76, scale=2)

        for index, (label, value_of, low, high) in enumerate(self.BARS):
            y = panel.y + 96 + index * 11
            self.font.draw(screen, label, panel.x + 24, y)
            share = MathTools.clamp_range(MathTools.normalize(value_of(spec), low, high), 0.0, 1.0)
            bar = pygame.Rect(panel.x + 88, y, self.BAR_WIDTH, 6)
            pygame.draw.rect(screen, ColorPalette.MENU_BAR_EMPTY, bar)
            pygame.draw.rect(screen, ColorPalette.MENU_BAR, (bar.x, bar.y, int(bar.width * share), bar.height))

        gearbox = "MANUAL" if flow.manuals[flow.chooser] else "AUTO"
        self.font.draw_centered(screen, f"GEARBOX: {gearbox}", center_x, panel.bottom - 18, color=ColorPalette.HUD_WARNING)

        self.render_help(screen, "UP/DOWN: GEARBOX  ENTER: OK")

    def render_side_arrows(self, screen, panel: pygame.Rect, y: int):
        if not self.blink():
            return
        for x, step in ((panel.x + 10, -5), (panel.right - 11, 5)):
            pygame.draw.polygon(screen, ColorPalette.HUD_WARNING, [(x, y - 5), (x + step, y), (x, y + 5)])

    def track_outline(self, track: str) -> pygame.Surface:
        """
            The HUD minimap of a track, built once.
        """
        if track not in self.outlines:
            track_racing = TrackLibraryRacing.load(track)
            hud = HudRender(track_racing, PlayerRacing(track_racing), RaceRacing(laps=track_racing.laps))
            self.outlines[track] = hud.minimap_surface
        return self.outlines[track]

    def render_pause(self, screen):
        """
            A small panel over the frozen, darkened race.
        """
        self.render_dim(screen, self.PAUSE_DIM)

        center_x = screen.get_width() // 2
        options = self.flow.options
        height = 42 + len(options) * self.LINE
        panel = pygame.Rect(center_x - 60, (screen.get_height() - height) // 2, 120, height)
        self.render_panel(screen, panel)
        self.font.draw_centered(screen, "PAUSE", center_x, panel.y + 8, scale=2)
        self.render_options(screen, options, center_x, panel.y + 34)

    def render_volumes(self, screen):
        """
            OPTIONS: one bar of VOLUME_MAX blocks for the music and one for the effects.
        """
        flow = self.flow
        center_x = screen.get_width() // 2
        panel = pygame.Rect(center_x - 100, 54, 200, 116)
        self.render_panel(screen, panel)
        self.font.draw_centered(screen, "OPTIONS", center_x, panel.y + 8, scale=2)

        for index, label in enumerate(FlowRacing.VOLUME_OPTIONS):
            y = panel.y + 38 + index * 18
            chosen = index == flow.cursor
            color = ColorPalette.HUD_WARNING if chosen else None
            if chosen:
                self.render_cursor(screen, panel.x + 8, y)
            self.font.draw(screen, label, panel.x + 22, y, color=color)
            for block in range(FlowRacing.VOLUME_MAX):
                filled = block < flow.volumes[index] and not flow.muted
                bar = pygame.Rect(panel.x + 82 + block * 9, y, 7, 7)
                pygame.draw.rect(screen, ColorPalette.MENU_BAR if filled else ColorPalette.MENU_BAR_EMPTY, bar)
            self.font.draw_right(screen, f"{flow.volumes[index]}", panel.right - 8, y, color=color)

        text = "SOUND OFF   F9: ON" if flow.muted else "F9: SOUND OFF"
        self.font.draw_centered(screen, text, center_x, panel.y + 84, color=ColorPalette.HUD_REC if flow.muted else None)
        self.font.draw_centered(screen, "ESC: BACK", center_x, panel.y + 98)

    def render_ending(self, screen):
        """
            The race fades to black; the black screen counts the cars that are in.
        """
        if self.flow.fading:
            # in steps, like the palette fades of the time
            share = self.flow.ending_time / SettingsRacing.ENDING_FADE
            self.render_dim(screen, int(share * self.FADE_STEPS) * 255 // self.FADE_STEPS)
            return

        screen.fill(ColorPalette.BLACK)
        racers = self.field_racing.racers
        ended = sum(1 for racer in racers if racer.race.ended)
        center_x, center_y = screen.get_width() // 2, screen.get_height() // 2
        self.font.draw_centered(screen, "CARS STILL RACING", center_x, center_y - 12)
        self.font.draw_centered(screen, f"{ended}/{len(racers)}", center_x, center_y + 4, color=ColorPalette.HUD_WARNING)

    def racer_name(self, racer) -> str:
        field = self.field_racing
        if racer.human:
            if len(field.humans) == 1:
                return "YOU"
            return f"PLAYER {field.humans.index(racer) + 1}"
        if racer.rival:
            return "RIVAL"
        return racer.name if racer.name is not None else f"CAR {racer.grid_index + 1}"

    def race_points(self, racer) -> int:
        championship = self.flow.championship
        if championship is None:
            return 0
        result = championship.result_of(racer.entry, championship.race - 1)
        return result[1] if result is not None else 0

    def render_results(self, screen):
        """
            The 20 cars in order, with their time and, in a cup, the points of the race.
        """
        width, height = screen.get_size()
        self.render_panel(screen, pygame.Rect(8, 4, width - 16, height - 8))
        self.font.draw_centered(screen, "RESULTS", width // 2, 9, scale=2)

        for index, racer in enumerate(self.field_racing.standings):
            y = self.RESULTS_TOP + index * self.RESULTS_LINE
            if index >= SettingsRacing.RACE_QUALIFY:
                y += self.RESULTS_GAP
            race = racer.race
            color = ColorPalette.HUD_WARNING if racer.human else None

            if race.state == RaceRacing.STATE_FINISHED:
                time = BitmapFontRender.format_time(race.total_time)
            elif race.state == RaceRacing.STATE_OUT_OF_FUEL:
                time = "NO FUEL"
            else:
                time = "-"

            self.font.draw_right(screen, f"{index + 1}", 34, y, color=color)
            pygame.draw.rect(screen, ColorPalette.CAR_DOTS.get(racer.color, ColorPalette.WHITE), (42, y + 1, 6, 5))
            self.font.draw(screen, self.racer_name(racer), 56, y, color=color)
            self.font.draw_right(screen, time, 176, y, color=color)
            if racer.car.pit.stops > 0:
                self.font.draw(screen, f"PIT {racer.car.pit.stops}", 182, y, color=color)

            points = self.race_points(racer)
            if points > 0:
                self.font.draw_right(screen, f"+{points}", 242, y, color=color)

        self.render_table_line(screen, self.RESULTS_TOP + SettingsRacing.RACE_QUALIFY * self.RESULTS_LINE)
        self.render_verdict(screen, height - 17)

    def render_table_line(self, screen, y: int):
        """
            Under the last place that goes on.
        """
        pygame.draw.line(screen, ColorPalette.HUD_WARNING, (16, y), (screen.get_width() - 17, y))

    def render_verdict(self, screen, y: int):
        """
            Whether the humans stay in the cup.
        """
        center_x = screen.get_width() // 2
        if self.flow.championship is None:
            self.font.draw_centered(screen, "PRESS ENTER", center_x, y)
        elif self.flow.championship.race_passed():
            self.font.draw_centered(screen, "QUALIFIED!   PRESS ENTER", center_x, y, color=ColorPalette.HUD_WARNING)
        else:
            text = f"DISQUALIFIED: TOP {SettingsRacing.RACE_QUALIFY} NEEDED"
            self.font.draw_centered(screen, text, center_x, y, color=ColorPalette.HUD_REC)
