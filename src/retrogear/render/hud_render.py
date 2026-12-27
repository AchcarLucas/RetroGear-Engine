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
        Race HUD at 1x for one view (256x112) of the split screen: minimap with every car,
        lap timer, tachometer, speed, fuel gauge, nitro count, gear, lap, race position,
        turn warning, speech bubble, countdown and an end banner. A lone player's results are
        drawn over the whole canvas by the engine (render_results). The end screens use
        outlined text over the scene, with no panel behind it.
    """
    TACHO_FRAME_WIDTH = 48
    FUEL_FRAME_WIDTH = 8

    # interior of minimap_frame where the track outline is drawn
    MINIMAP_POSITION = (4, 4)
    MINIMAP_AREA = pygame.Rect(4, 4, 31, 22)
    MINIMAP_SAMPLE = 10

    # speech bubbles: seconds on screen; "OUCH!" and "PIT!" are shorter. Seconds since the last
    # "OUCH!" before a prop hit or a car bump may show it again: bumps are common in traffic, so
    # they rarely do, and never in the crowd of the start (it never covers another bubble either)
    SPEECH_TIME = 1.6
    QUICK_SPEECH_TIME = 1.0
    OUCH_COOLDOWN = 10.0
    BUMP_OUCH_COOLDOWN = 60.0
    BLINK_TIME = 0.25

    # layout inside a 256x112 view (right-edge pieces are offsets from the right side)
    TIMER_Y = 5
    TACHO_POSITION = (62, 4)
    SPEED_Y = 30
    FUEL_X = 10
    FUEL_LABEL_Y = 46
    FUEL_GAUGE_Y = 55
    FUEL_EMPTY_Y = 96
    FUEL_WARNING_POSITION = (22, 70)
    TURN_ARROW_Y = 16
    COUNTDOWN_Y = 28
    REC_POSITION = (4, 40)
    POSITION_RIGHT = 14
    POSITION_Y = 82

    # end of the race: checkered strips (squares of CHECKER pixels, two rows) around "FINISH",
    # the banner inside a view and the results over the whole dimmed canvas
    CHECKER = 4
    BANNER_Y = 22
    BANNER_WIDTH = 112
    RESULTS_Y = 30
    RESULTS_DIM = 150
    RESULTS_PROMPT_Y = 190

    def __init__(self,
                 racing_track: TrackRacing,
                 player_racing: PlayerRacing,
                 race_racing: RaceRacing,
                 input_recorder: InputRecorderRacing = None,
                 field_racing=None,
                 racer=None,
                 show_banner: bool = True
        ):
        self.racing_track = racing_track
        self.player_racing = player_racing
        self.race_racing = race_racing
        self.input_recorder = input_recorder
        self.field_racing = field_racing
        self.racer = racer
        self.show_banner = show_banner

        self.font = BitmapFontRender()
        self.anim_time: float = 0.0

        self.speech_text = ""
        self.speech_timer: float = 0.0
        # a prop hit may speak from the start, a car bump only later
        self.since_ouch: float = self.OUCH_COOLDOWN
        self.seen_hits: int = 0
        self.seen_bumps: int = 0
        self.fuel_warned: bool = False
        self.last_lap_said: bool = False
        self.pit_said: bool = False

        # translucent layer under the results, made on first use
        self.dim_surface = None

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
        self.since_ouch += delta_time

        player = self.player_racing
        race = self.race_racing

        self.update_ouch()

        if race.racing and player.fuel < SettingsRacing.FUEL_WARNING and not self.fuel_warned:
            self.fuel_warned = True
            self.say("FUEL!")

        if race.racing and race.lap > 1 and race.last_lap and not self.last_lap_said:
            self.last_lap_said = True
            self.say("LAST!")

        self.update_pit_call()

    def update_ouch(self):
        """
            "OUCH!" now and then on a prop hit, rarely on a car bump.
        """
        player = self.player_racing
        hit = player.hits > self.seen_hits
        bumped = player.bumps > self.seen_bumps
        self.seen_hits = player.hits
        self.seen_bumps = player.bumps
        if not hit and not bumped:
            return

        wait = self.OUCH_COOLDOWN if hit else self.BUMP_OUCH_COOLDOWN
        if self.since_ouch >= wait and self.speech_timer <= 0.0:
            self.since_ouch = 0.0
            self.say("OUCH!", self.QUICK_SPEECH_TIME)

    def update_pit_call(self):
        """
            "PIT!" once per approach to the pit when this is the last chance to refuel.
        """
        area = self.racing_track.pit
        if area is None:
            return

        player = self.player_racing
        gap = area.at - player.z
        near = 0.0 < gap < SettingsRacing.PIT_CALL_DISTANCE
        if near and not self.pit_said and self.race_racing.racing and self.needs_pit():
            self.say("PIT!", self.QUICK_SPEECH_TIME)
            self.pit_said = True
        elif not near:
            self.pit_said = False

    def needs_pit(self) -> bool:
        """
            True when the tank does not last until the next lap's pit, or until the finish.
        """
        player = self.player_racing
        length = self.racing_track.get_max_distance()
        laps_left = self.race_racing.laps - self.race_racing.lap
        distance = length - player.z + min(laps_left * length, self.racing_track.pit.end)
        return player.fuel < player.fuel_for(distance) * SettingsRacing.PIT_CALL_MARGIN

    def say(self, text: str, duration: float = SPEECH_TIME):
        self.speech_text = text
        self.speech_timer = duration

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
        self.render_position(screen)
        self.render_turn_arrow(screen)
        self.render_speech(screen)
        self.render_recording(screen)
        self.render_countdown(screen)
        self.render_banner(screen)

    def render_minimap(self, screen):
        left, top = self.MINIMAP_POSITION
        screen.blit(self.minimap_surface, (left, top))

        if len(self.minimap_points) == 0:
            return

        # every other car first (bots small, the other human or rival bigger), the own car on top
        if self.field_racing is not None:
            for racer in self.field_racing.racers:
                if racer is self.racer:
                    continue
                if racer.human or racer.rival:
                    self.render_minimap_dot(screen, racer.car.z, self.dot_color(racer), 2)
                else:
                    self.render_minimap_dot(screen, racer.car.z, ColorPalette.HUD_OPPONENT_DOT, 1)

        own_color = self.dot_color(self.racer) if self.racer is not None else ColorPalette.HUD_PLAYER_DOT
        self.render_minimap_dot(screen, self.player_racing.z, own_color, 3)

    def render_minimap_dot(self, screen, z: float, color: tuple, size: int):
        left, top = self.MINIMAP_POSITION
        index = MathTools.floor(z) % len(self.minimap_points)
        px, py = self.minimap_points[index]
        offset = (size - 1) // 2
        dot = pygame.Rect(left + int(round(px)) - offset, top + int(round(py)) - offset, size, size)
        pygame.draw.rect(screen, color, dot)

    @staticmethod
    def dot_color(racer) -> tuple:
        if racer.rival:
            return ColorPalette.HUD_RIVAL_DOT
        if racer.human:
            return ColorPalette.CAR_DOTS.get(racer.color, ColorPalette.HUD_PLAYER_DOT)
        return ColorPalette.HUD_OPPONENT_DOT

    def render_timer(self, screen):
        text = BitmapFontRender.format_time(self.race_racing.lap_time)
        self.font.draw_centered(screen, text, screen.get_width() // 2, self.TIMER_Y)

    def render_tacho(self, screen):
        frames = assets.get_frames('tacho_sprite', self.TACHO_FRAME_WIDTH)
        level = int(round(self.player_racing.rpm_ratio * (len(frames) - 1)))
        right_offset, top = self.TACHO_POSITION
        screen.blit(frames[MathTools.clamp_range(level, 0, len(frames) - 1)], (screen.get_width() - right_offset, top))

    def render_speed(self, screen):
        digits = f"{min(999, self.player_racing.speed_kmh):3d}"
        right = screen.get_width() - self.TACHO_POSITION[0]
        self.font.draw_digits(screen, digits, right + 2, self.SPEED_Y)
        self.font.draw(screen, "KM/H", right + 28, self.SPEED_Y + 7)

    def render_fuel(self, screen):
        frames = assets.get_frames('fuel_gauge_sprite', self.FUEL_FRAME_WIDTH)
        fuel = self.player_racing.fuel
        level = int(math.ceil(fuel * (len(frames) - 1)))
        x = screen.get_width() - self.FUEL_X
        screen.blit(frames[MathTools.clamp_range(level, 0, len(frames) - 1)], (x, self.FUEL_GAUGE_Y))
        self.font.draw(screen, "F", x + 1, self.FUEL_LABEL_Y)
        self.font.draw(screen, "E", x + 1, self.FUEL_EMPTY_Y)

        if fuel < SettingsRacing.FUEL_WARNING and self.blink():
            right_offset, top = self.FUEL_WARNING_POSITION
            screen.blit(assets.get('fuel_warning'), (screen.get_width() - right_offset, top))

    def render_nitro(self, screen):
        bottom = screen.get_height()
        screen.blit(assets.get('nitro_icon'), (4, bottom - 24))
        self.font.draw(screen, f"×{self.player_racing.nitro_left}", 14, bottom - 24)

    def render_gear(self, screen):
        label = "GEAR" if self.player_racing.manual else "AUTO"
        self.font.draw(screen, f"{label}:{self.player_racing.gear}", 4, screen.get_height() - 12)

    def render_lap(self, screen):
        race = self.race_racing
        self.font.draw_right(screen, f"LAP {race.lap}/{race.laps}", screen.get_width() - self.POSITION_RIGHT, screen.get_height() - 12)

    def position(self) -> int:
        if self.field_racing is None or self.racer is None:
            return 0
        return self.field_racing.position_of(self.racer)

    def render_position(self, screen):
        position = self.position()
        if position <= 0:
            return
        text = BitmapFontRender.format_position(position)
        self.font.draw_right(screen, text, screen.get_width() - self.POSITION_RIGHT, self.POSITION_Y, scale=2)

    def render_turn_arrow(self, screen):
        if not self.race_racing.racing:
            return
        direction = self.upcoming_turn()
        if direction == 0 or not self.blink():
            return
        arrow = assets.get('turn_arrow')
        if direction > 0:
            arrow = assets.get_scaled('turn_arrow', arrow.get_width(), arrow.get_height(), flip=True)
        screen.blit(arrow, (screen.get_width() // 2 - arrow.get_width() // 2, self.TURN_ARROW_Y))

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
            self.font.draw(screen, "REC", self.REC_POSITION[0], self.REC_POSITION[1], color=ColorPalette.HUD_REC)

    def render_countdown(self, screen):
        race = self.race_racing
        center_x = screen.get_width() // 2

        if race.state == RaceRacing.STATE_COUNTDOWN:
            number = str(max(1, int(math.ceil(race.countdown))))
            self.font.draw_centered(screen, number, center_x, self.COUNTDOWN_Y, scale=3)
        elif race.racing and race.go_timer > 0.0:
            self.font.draw_centered(screen, "GO!", center_x, self.COUNTDOWN_Y, scale=3)

    def render_checker(self, screen, center_x: int, y: int, width: int):
        """
            A two-row checkered strip, 'width' wide (rounded down to whole pairs of squares).
        """
        size = self.CHECKER
        squares = max(2, width // (2 * size) * 2)
        left = center_x - squares * size // 2
        for row in range(2):
            for column in range(squares):
                color = ColorPalette.WHITE if (row + column) % 2 == 0 else ColorPalette.BLACK
                pygame.draw.rect(screen, color, (left + column * size, y + row * size, size, size))

    def render_banner(self, screen):
        """
            Small end-of-race banner inside this view (the rival's half, and both halves with two players;
            a lone player gets the results over the whole canvas).
        """
        race = self.race_racing
        if not self.show_banner or not race.ended:
            return

        center_x = screen.get_width() // 2
        top = self.BANNER_Y

        if race.state == RaceRacing.STATE_OUT_OF_FUEL:
            self.font.draw_outlined(screen, "OUT OF FUEL", center_x, top + 12, color=ColorPalette.HUD_REC, scale=2)
            return

        self.render_checker(screen, center_x, top, self.BANNER_WIDTH)
        self.font.draw_outlined(screen, "FINISH", center_x, top + 11, color=ColorPalette.HUD_WARNING, scale=2)
        self.render_checker(screen, center_x, top + 30, self.BANNER_WIDTH)

        position = self.position()
        if position > 0:
            self.font.draw_outlined(screen, BitmapFontRender.format_position(position), center_x, top + 42, scale=2)

    def render_prompt(self, screen):
        """
            Two players: ENTER opens the results once both races have ended.
        """
        if self.blink(0.5):
            center_x, center_y = screen.get_width() // 2, screen.get_height() // 2
            self.font.draw_outlined(screen, "PRESS ENTER", center_x, center_y - 4, color=ColorPalette.HUD_WARNING)

    def render_dim(self, screen):
        """
            Darken the whole screen, keeping the race visible under the results.
        """
        size = screen.get_size()
        if self.dim_surface is None or self.dim_surface.get_size() != size:
            self.dim_surface = pygame.Surface(size, pygame.SRCALPHA)
            self.dim_surface.fill((0, 0, 0, self.RESULTS_DIM))
        screen.blit(self.dim_surface, (0, 0))

    def render_results(self, screen):
        """
            Results over the whole dimmed canvas when this racer's race has ended: "FINISH!" between
            two checkered strips, the position and the lap times (or the out of fuel notice).
        """
        race = self.race_racing
        if not race.ended:
            return

        self.render_dim(screen)
        center_x = screen.get_width() // 2
        top = self.RESULTS_Y

        if race.state == RaceRacing.STATE_OUT_OF_FUEL:
            self.font.draw_outlined(screen, "OUT OF FUEL", center_x, top + 30, color=ColorPalette.HUD_REC, scale=2)
            self.font.draw_outlined(screen, f"LAP {race.lap}/{race.laps}", center_x, top + 62)
            self.font.draw_outlined(screen, f"TIME {BitmapFontRender.format_time(race.total_time)}", center_x, top + 76)
        else:
            self.render_checker(screen, center_x, top, screen.get_width())
            self.font.draw_outlined(screen, "FINISH!", center_x, top + 12, color=ColorPalette.HUD_WARNING, scale=3)
            self.render_checker(screen, center_x, top + 40, screen.get_width())

            position = self.position()
            if position > 0:
                self.font.draw_outlined(screen, BitmapFontRender.format_position(position), center_x, top + 56, scale=2)

            # equal-length lines, so the times line up
            y = top + 82
            for index, lap_time in enumerate(race.lap_times):
                self.font.draw_outlined(screen, f"{'LAP ' + str(index + 1):<6}{BitmapFontRender.format_time(lap_time)}", center_x, y)
                y += 10
            self.font.draw_outlined(screen, f"{'TOTAL':<6}{BitmapFontRender.format_time(race.total_time)}", center_x, y + 4)
            if race.best_lap is not None:
                self.font.draw_outlined(screen, f"{'BEST':<6}{BitmapFontRender.format_time(race.best_lap)}", center_x, y + 14,
                                        color=ColorPalette.HUD_WARNING)

        if self.blink(0.5):
            self.font.draw_outlined(screen, "PRESS ENTER", center_x, self.RESULTS_PROMPT_Y)
