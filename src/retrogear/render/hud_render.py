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
        turn warning, speech bubble, big messages (name of the half, position changes, laps left,
        fuel, pit), countdown and an end banner. A lone player's results are drawn over the whole
        canvas by the engine (render_results). Messages and end screens use outlined text over the
        scene, with no panel behind it.
    """
    TACHO_FRAME_WIDTH = 48
    FUEL_FRAME_WIDTH = 8

    # interior of minimap_frame where the track outline is drawn
    MINIMAP_POSITION = (4, 4)
    MINIMAP_AREA = pygame.Rect(4, 4, 31, 22)
    MINIMAP_SAMPLE = 10

    # speech bubbles: seconds on screen; a bubble never covers another one or a message. Seconds
    # since the last "OUCH!" before a prop hit or a car bump may show it again: bumps are common
    # in traffic, so they rarely do, and never in the crowd of the start
    SPEECH_TIME = 1.0
    OUCH_COOLDOWN = 10.0
    BUMP_OUCH_COOLDOWN = 60.0
    # a nitro fired during the race gets a cheer; passing a car gets a taunt, at most once in
    # TAUNT_COOLDOWN seconds. At most 6 characters fit in the bubble
    NITRO_LINES = ("BOOST!", "ZOOM!")
    TAUNT_LINES = ("BYE!", "LATER!")
    TAUNT_COOLDOWN = 20.0
    BLINK_TIME = 0.25

    # big messages in the middle of the view: the new position after every change, and below it
    # one message at a time (seconds on screen)
    CALLOUT_TIME = 0.6
    MESSAGE_TIME = 1.5
    LABEL_TIME = 1.0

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
    LABEL_Y = 60
    CALLOUT_Y = 31
    MESSAGE_Y = 54
    REC_POSITION = (4, 40)
    POSITION_RIGHT = 14
    POSITION_Y = 82

    # end of the race: the banner inside a view, and the results over the whole dimmed canvas with
    # checkered strips (squares of CHECKER pixels, two rows) around "FINISH!"
    CHECKER = 4
    BANNER_Y = 20
    OUT_OF_FUEL_Y = 34
    RESULTS_Y = 30
    RESULTS_DIM = 150
    RESULTS_PROMPT_Y = 190

    def __init__(self,
                 racing_track: TrackRacing,
                 player_racing: PlayerRacing,
                 race_racing: RaceRacing,
                 input_recorder: InputRecorderRacing = None,
                 field_racing=None,
                 racer=None
        ):
        self.racing_track = racing_track
        self.player_racing = player_racing
        self.race_racing = race_racing
        self.input_recorder = input_recorder
        self.field_racing = field_racing
        self.racer = racer
        # off while a lone player's results cover both halves
        self.show_banner = True

        self.font = BitmapFontRender()
        self.anim_time: float = 0.0

        self.speech_text = ""
        self.speech_timer: float = 0.0
        # a prop hit may speak from the start, a car bump only later
        self.since_ouch: float = self.OUCH_COOLDOWN
        self.seen_hits: int = 0
        self.seen_bumps: int = 0
        self.since_taunt: float = 0.0
        self.lines_said: int = 0
        self.seen_nitro: bool = False
        self.fuel_warned: bool = False
        self.pit_said: bool = False

        # messages waiting for their turn, as (text, color, side of the arrow or 0); the first shows
        self.messages: list = []
        self.message_timer: float = 0.0
        self.callout_timer: float = 0.0
        self.seen_position: int = self.position()
        self.seen_lap: int = race_racing.lap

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
        self.callout_timer = max(0.0, self.callout_timer - delta_time)
        self.since_ouch += delta_time
        self.since_taunt += delta_time

        self.update_messages(delta_time)
        self.update_laps()
        self.update_fuel()
        self.update_pit_call()
        self.update_position()
        self.update_ouch()
        self.update_nitro()

    def update_messages(self, delta_time: float):
        """
            The first message leaves when its time is over and the next one takes its place.
        """
        if len(self.messages) == 0:
            return
        self.message_timer -= delta_time
        if self.message_timer <= 0.0:
            self.messages.pop(0)
            self.message_timer = self.MESSAGE_TIME

    def show_message(self, text: str, color: tuple = ColorPalette.HUD_WARNING, side: int = 0):
        """
            Blink a big message in the middle of the view, after the ones already waiting. 'side'
            adds an arrow to that side.
        """
        if len(self.messages) == 0:
            self.message_timer = self.MESSAGE_TIME
        self.messages.append((text, color, side))
        self.speech_timer = 0.0

    def update_laps(self):
        """
            Laps left (the one just begun included) at every crossing of the line.
        """
        race = self.race_racing
        if race.lap > self.seen_lap and race.racing:
            left = race.laps - race.lap + 1
            self.show_message("FINAL LAP" if left == 1 else f"{left} LAPS LEFT")
        self.seen_lap = race.lap

    def update_fuel(self):
        low = self.player_racing.fuel < SettingsRacing.FUEL_WARNING
        if low and self.race_racing.racing and not self.fuel_warned:
            self.show_message("FUEL LOW", color=ColorPalette.HUD_REC)
        # a car refuelled at the pit may run low again
        self.fuel_warned = low

    def update_position(self):
        """
            Every change of position is called out, and passing a car may get a taunt; not in the
            crowd of the start nor during a pit stop.
        """
        position = self.position()
        gained = position < self.seen_position
        changed = position != self.seen_position
        self.seen_position = position

        race = self.race_racing
        if not changed or not race.racing or race.go_timer > 0.0 or self.player_racing.pit.active:
            return

        self.callout_timer = self.CALLOUT_TIME
        if gained and self.since_taunt >= self.TAUNT_COOLDOWN and self.can_speak():
            self.since_taunt = 0.0
            self.say_one_of(self.TAUNT_LINES)

    def update_nitro(self):
        """
            A cheer when a nitro fires (not at the start).
        """
        active = self.player_racing.nitro_active
        fired = active and not self.seen_nitro
        self.seen_nitro = active
        if fired and self.race_racing.racing and self.race_racing.go_timer <= 0.0 and self.can_speak():
            self.say_one_of(self.NITRO_LINES)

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
        if self.since_ouch >= wait and self.can_speak():
            self.since_ouch = 0.0
            self.say("OUCH!")

    def update_pit_call(self):
        """
            "PIT" and an arrow to its side, once per approach to the pit, when this is the last
            chance to refuel.
        """
        area = self.racing_track.pit
        if area is None:
            return

        player = self.player_racing
        gap = area.at - player.z
        near = 0.0 < gap < SettingsRacing.PIT_CALL_DISTANCE
        if near and not self.pit_said and self.race_racing.racing and self.needs_pit():
            self.show_message("PIT", side=area.side)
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

    def can_speak(self) -> bool:
        """
            The bubble shares its place with the messages and never covers another bubble.
        """
        return self.speech_timer <= 0.0 and len(self.messages) == 0

    def say(self, text: str):
        self.speech_text = text
        self.speech_timer = self.SPEECH_TIME

    def say_one_of(self, lines: tuple):
        """
            One of the lines, picked by the stateless hash (another one for each racer and time).
        """
        seed = self.racer.grid_index if self.racer is not None else 0
        self.lines_said += 1
        self.say(lines[int(MathTools.hash01(seed, self.lines_said) * len(lines))])

    def blink(self, period: float = BLINK_TIME, since: float = None) -> bool:
        """
            On and off by turns; with 'since' (seconds since something began), on at its start.
        """
        time = self.anim_time if since is None else since
        return int(time / period) % 2 == 0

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
        self.render_label(screen)
        self.render_callout(screen)
        self.render_message(screen)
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

    def render_label(self, screen):
        """
            Whose half this is, on the empty road, while the camera flies to the grid.
        """
        race = self.race_racing
        if race.state != RaceRacing.STATE_COUNTDOWN or self.racer is None or self.field_racing is None:
            return
        if SettingsRacing.COUNTDOWN_TIME - race.countdown > self.LABEL_TIME:
            return
        text = "RIVAL"
        if self.racer.human:
            text = f"PLAYER {self.field_racing.humans.index(self.racer) + 1}"
        self.font.draw_outlined(screen, text, screen.get_width() // 2, self.LABEL_Y, scale=2)

    def render_callout(self, screen):
        """
            The new position, right after a change.
        """
        position = self.position()
        if self.callout_timer <= 0.0 or position <= 0 or not self.race_racing.racing or self.player_racing.pit.active:
            return
        text = BitmapFontRender.format_position(position)
        self.font.draw_outlined(screen, text, screen.get_width() // 2, self.CALLOUT_Y, scale=2)

    def render_message(self, screen):
        """
            The first message, blinking, with its arrow beside it.
        """
        if len(self.messages) == 0 or not self.race_racing.racing or self.player_racing.pit.active:
            return
        if not self.blink(since=self.MESSAGE_TIME - self.message_timer):
            return
        text, color, side = self.messages[0]
        center_x = screen.get_width() // 2
        self.font.draw_outlined(screen, text, center_x, self.MESSAGE_Y, color=color, scale=2)

        if side != 0:
            arrow = assets.get('turn_arrow')
            if side > 0:
                arrow = assets.get_scaled('turn_arrow', arrow.get_width(), arrow.get_height(), flip=True)
            offset = side * (self.font.text_width(text, 2) + arrow.get_width() + 8) // 2
            screen.blit(arrow, (center_x + offset - arrow.get_width() // 2, self.MESSAGE_Y - 1))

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
            End of the race inside this view: the final position, blinking over the parked camera,
            or the out of fuel notice (a lone player's results cover both halves later).
        """
        race = self.race_racing
        if not self.show_banner or not race.ended:
            return

        center_x = screen.get_width() // 2

        if race.state == RaceRacing.STATE_OUT_OF_FUEL:
            self.font.draw_outlined(screen, "OUT OF FUEL", center_x, self.OUT_OF_FUEL_Y, color=ColorPalette.HUD_REC, scale=2)
            return

        position = self.position()
        if position > 0 and self.blink(since=race.end_timer):
            text = BitmapFontRender.format_position(position)
            self.font.draw_outlined(screen, text, center_x, self.BANNER_Y, color=ColorPalette.HUD_WARNING, scale=3)

    def results_ready(self) -> bool:
        """
            A lone player's results come FINISH_HOLD seconds after the finish, or at once when
            the tank is empty.
        """
        race = self.race_racing
        if race.state == RaceRacing.STATE_FINISHED:
            return race.end_timer >= SettingsRacing.FINISH_HOLD
        return race.ended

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
            Results over the whole dimmed canvas once they are ready: "FINISH!" between two
            checkered strips, the position and the lap times (or the out of fuel notice).
        """
        race = self.race_racing
        if not self.results_ready():
            return

        self.render_dim(screen)
        center_x = screen.get_width() // 2
        top = self.RESULTS_Y
        prompt_y = self.RESULTS_PROMPT_Y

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
            # many laps push the prompt down
            prompt_y = max(prompt_y, y + 28)
            if race.best_lap is not None:
                self.font.draw_outlined(screen, f"{'BEST':<6}{BitmapFontRender.format_time(race.best_lap)}", center_x, y + 14,
                                        color=ColorPalette.HUD_WARNING)

        if self.blink(0.5):
            self.font.draw_outlined(screen, "PRESS ENTER", center_x, prompt_y)
