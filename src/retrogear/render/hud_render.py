import math
import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.input_recorder_racing import InputRecorderRacing
from src.retrogear.racing.settings_racing import SettingsRacing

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

class HudRender(IEngine):
    """
        Race HUD at 1x on the internal canvas: minimap, lap timer, tachometer, speed,
        fuel gauge, nitro count, gear, lap, turn warning, speech bubble, countdown and results.
    """
    TACHO_FRAME_WIDTH = 48
    FUEL_FRAME_WIDTH = 8

    # interior of minimap_frame where the track outline is drawn
    MINIMAP_POSITION = (4, 4)
    MINIMAP_AREA = pygame.Rect(4, 4, 31, 22)
    MINIMAP_SAMPLE = 10

    SPEECH_TIME = 1.6
    BLINK_TIME = 0.25

    def __init__(self,
                 racing_track: TrackRacing,
                 player_racing: PlayerRacing,
                 race_racing: RaceRacing,
                 input_recorder: InputRecorderRacing = None
        ):
        self.racing_track = racing_track
        self.player_racing = player_racing
        self.race_racing = race_racing
        self.input_recorder = input_recorder

        self.font = BitmapFontRender()
        self.anim_time: float = 0.0

        self.speech_text = ""
        self.speech_timer: float = 0.0
        self.seen_hits: int = 0
        self.fuel_warned: bool = False
        self.last_lap_said: bool = False

        self.minimap_points = self.build_minimap_points()
        self.minimap_surface = self.build_minimap_surface()

    # -------------------------
    # minimap
    # -------------------------

    def build_minimap_points(self) -> list:
        """
            Track outline integrated from the curve factors, scaled so the heading turns
            a full circle, closed by spreading the end gap along the lap.
        """
        subsegments = self.racing_track.get_list_racing_subsegments()
        if len(subsegments) == 0:
            return []

        total_curve = sum(segment.racing_curve_factor for segment in subsegments)
        turn = (2.0 * math.pi / total_curve) if abs(total_curve) > 1.0 else 0.0

        heading = 0.0
        x = y = 0.0
        raw = []
        for segment in subsegments:
            raw.append((x, y))
            heading += segment.racing_curve_factor * turn
            x += math.sin(heading)
            y -= math.cos(heading)

        count = len(raw)
        gap_x, gap_y = x, y
        closed = [(px - gap_x * i / count, py - gap_y * i / count) for i, (px, py) in enumerate(raw)]

        min_x = min(p[0] for p in closed)
        max_x = max(p[0] for p in closed)
        min_y = min(p[1] for p in closed)
        max_y = max(p[1] for p in closed)

        area = self.MINIMAP_AREA
        scale = min(area.width / max(max_x - min_x, 1e-6), area.height / max(max_y - min_y, 1e-6))
        offset_x = area.x + (area.width - (max_x - min_x) * scale) / 2
        offset_y = area.y + (area.height - (max_y - min_y) * scale) / 2

        return [(offset_x + (px - min_x) * scale, offset_y + (py - min_y) * scale) for px, py in closed]

    def build_minimap_surface(self) -> pygame.Surface:
        frame = assets.get('minimap_frame')
        surface = frame.copy()
        if len(self.minimap_points) < 2:
            return surface

        outline = [
            (int(round(px)), int(round(py)))
            for px, py in self.minimap_points[::self.MINIMAP_SAMPLE]
        ]
        shadow = [(px + 1, py + 1) for px, py in outline]
        pygame.draw.lines(surface, ColorPalette.HUD_SHADOW, True, shadow)
        pygame.draw.lines(surface, ColorPalette.WHITE, True, outline)
        return surface

    # -------------------------
    # state
    # -------------------------

    def event(self, event):
        pass

    def update(self, delta_time: float):
        self.anim_time += delta_time
        self.speech_timer = max(0.0, self.speech_timer - delta_time)

        player = self.player_racing
        race = self.race_racing

        if player.hits > self.seen_hits:
            self.seen_hits = player.hits
            self.say("OUCH!")

        if race.racing and player.fuel < SettingsRacing.FUEL_WARNING and not self.fuel_warned:
            self.fuel_warned = True
            self.say("FUEL!")

        if race.racing and race.lap > 1 and race.last_lap and not self.last_lap_said:
            self.last_lap_said = True
            self.say("LAST!")

    def say(self, text: str):
        self.speech_text = text
        self.speech_timer = self.SPEECH_TIME

    def blink(self, period: float = BLINK_TIME) -> bool:
        return int(self.anim_time / period) % 2 == 0

    def upcoming_turn(self) -> int:
        """
            -1 / +1 when a sharp curve starts inside the look-ahead window, else 0.
        """
        near, far = SettingsRacing.TURN_LOOKAHEAD
        for ahead in range(near, far):
            curve = self.racing_track.get_racing_sub_segment(self.player_racing.z + ahead).racing_curve_factor
            if abs(curve) >= SettingsRacing.TURN_ARROW_CURVE:
                return MathTools.sign(curve)
        return 0

    # -------------------------
    # render
    # -------------------------

    def render(self, screen):
        self.render_minimap(screen)
        self.render_timer(screen)
        self.render_tacho(screen)
        self.render_speed(screen)
        self.render_fuel(screen)
        self.render_nitro(screen)
        self.render_gear(screen)
        self.render_lap(screen)
        self.render_turn_arrow(screen)
        self.render_speech(screen)
        self.render_recording(screen)
        self.render_countdown(screen)
        self.render_results(screen)

    def render_minimap(self, screen):
        left, top = self.MINIMAP_POSITION
        screen.blit(self.minimap_surface, (left, top))

        if len(self.minimap_points) == 0:
            return
        index = MathTools.floor(self.player_racing.z) % len(self.minimap_points)
        px, py = self.minimap_points[index]
        dot = pygame.Rect(left + int(round(px)) - 1, top + int(round(py)) - 1, 3, 3)
        pygame.draw.rect(screen, ColorPalette.HUD_PLAYER_DOT, dot)

    def render_timer(self, screen):
        text = BitmapFontRender.format_time(self.race_racing.lap_time)
        self.font.draw_centered(screen, text, screen.get_width() // 2, 6)

    def render_tacho(self, screen):
        frames = assets.get_frames('tacho_sprite', self.TACHO_FRAME_WIDTH)
        level = int(round(self.player_racing.rpm_ratio * (len(frames) - 1)))
        screen.blit(frames[MathTools.clamp_range(level, 0, len(frames) - 1)], (screen.get_width() - 62, 4))

    def render_speed(self, screen):
        digits = f"{min(999, self.player_racing.speed_kmh):3d}"
        right = screen.get_width() - 62
        self.font.draw_digits(screen, digits, right + 2, 30)
        self.font.draw(screen, "KM/H", right + 28, 37)

    def render_fuel(self, screen):
        frames = assets.get_frames('fuel_gauge_sprite', self.FUEL_FRAME_WIDTH)
        fuel = self.player_racing.fuel
        level = int(math.ceil(fuel * (len(frames) - 1)))
        x = screen.get_width() - 10
        screen.blit(frames[MathTools.clamp_range(level, 0, len(frames) - 1)], (x, 58))
        self.font.draw(screen, "F", x + 1, 49)
        self.font.draw(screen, "E", x + 1, 100)

        if fuel < SettingsRacing.FUEL_WARNING and self.blink():
            screen.blit(assets.get('fuel_warning'), (x - 1, 110))

    def render_nitro(self, screen):
        bottom = screen.get_height()
        screen.blit(assets.get('nitro_icon'), (4, bottom - 24))
        self.font.draw(screen, f"×{self.player_racing.nitro_left}", 14, bottom - 24)

    def render_gear(self, screen):
        self.font.draw(screen, f"AUTO:{self.player_racing.gear}", 4, screen.get_height() - 12)

    def render_lap(self, screen):
        race = self.race_racing
        self.font.draw_right(screen, f"LAP {race.lap}/{race.laps}", screen.get_width() - 4, screen.get_height() - 12)

    def render_turn_arrow(self, screen):
        if not self.race_racing.racing:
            return
        direction = self.upcoming_turn()
        if direction == 0 or not self.blink():
            return
        arrow = assets.get('turn_arrow')
        if direction > 0:
            arrow = assets.get_scaled('turn_arrow', arrow.get_width(), arrow.get_height(), flip=True)
        screen.blit(arrow, (screen.get_width() // 2 - arrow.get_width() // 2, 30))

    def render_speech(self, screen):
        if self.speech_timer <= 0.0 or self.race_racing.ended:
            return
        bubble = assets.get('speech_bubble')
        left = screen.get_width() // 2 - 8
        top = screen.get_height() - 66
        screen.blit(bubble, (left, top))
        # interior: x 2..45, y 1..14
        self.font.draw_centered(screen, self.speech_text, left + 24, top + 4, color=ColorPalette.BLACK)

    def render_recording(self, screen):
        if self.input_recorder is None or not self.input_recorder.active:
            return
        if self.blink(0.5):
            self.font.draw(screen, "REC", 4, 40, color=ColorPalette.HUD_REC)

    def render_countdown(self, screen):
        race = self.race_racing
        center_x = screen.get_width() // 2

        if race.state == RaceRacing.STATE_COUNTDOWN:
            number = str(max(1, int(math.ceil(race.countdown))))
            self.font.draw_centered(screen, number, center_x, 64, scale=3)
        elif race.racing and race.go_timer > 0.0:
            self.font.draw_centered(screen, "GO!", center_x, 64, scale=3)

    def render_panel(self, screen, rect: pygame.Rect):
        pygame.draw.rect(screen, ColorPalette.HUD_PANEL, rect)
        pygame.draw.rect(screen, ColorPalette.HUD_PANEL_BORDER, rect, 1)

    def render_results(self, screen):
        race = self.race_racing
        if not race.ended:
            return

        center_x = screen.get_width() // 2
        panel = pygame.Rect(center_x - 80, 52, 160, 104)
        self.render_panel(screen, panel)

        if race.state == RaceRacing.STATE_OUT_OF_FUEL:
            self.font.draw_centered(screen, "OUT OF FUEL", center_x, panel.y + 10, scale=2)
            self.font.draw_centered(screen, f"LAP {race.lap}/{race.laps}", center_x, panel.y + 42)
            self.font.draw_centered(screen, f"TIME {BitmapFontRender.format_time(race.total_time)}", center_x, panel.y + 56)
        else:
            self.font.draw_centered(screen, "FINISH!", center_x, panel.y + 8, scale=2)
            y = panel.y + 30
            for index, lap_time in enumerate(race.lap_times):
                self.font.draw_centered(screen, f"LAP {index + 1} {BitmapFontRender.format_time(lap_time)}", center_x, y)
                y += 10
            self.font.draw_centered(screen, f"TOTAL {BitmapFontRender.format_time(race.total_time)}", center_x, y + 2)
            if race.best_lap is not None:
                self.font.draw_centered(screen, f"BEST {BitmapFontRender.format_time(race.best_lap)}", center_x, y + 12)

        if self.blink(0.5):
            self.font.draw_centered(screen, "PRESS ENTER", center_x, panel.bottom - 14)
