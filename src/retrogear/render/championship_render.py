import math
import pygame

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.flow_racing import FlowRacing
from src.retrogear.racing.settings_racing import SettingsRacing

from src.retrogear.render.bitmap_font_render import BitmapFontRender
from src.retrogear.render.car_render import CarRender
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

class ChampionshipRender(IEngine):
    """
        The screens of a cup: the choice, its tracks, the points, the winner and the end of
        the last cup. MenuRender ('menu') hands them over and lends its panels, headings and
        track outlines.
    """
    # rows of the points table, and the gap under the last place that goes on
    TABLE_TOP = 37
    TABLE_LINE = 8
    TABLE_GAP = 3
    RACE_COLUMNS = (128, 150, 172, 194)
    TOTAL_COLUMN = 236

    # the choice of a cup: its panel, the box of the track outlines (up to two of them fit at
    # twice their size), and the rows of the name, the count and the tracks
    CUP_PANEL = (200, 156)
    CUP_PANEL_TOP = 40
    CUP_MAPS = (150, 48)
    CUP_MAPS_TOP = 9
    CUP_MAPS_BIG = 2
    CUP_NAME_TOP = 64
    CUP_COUNT_TOP = 84
    CUP_TRACKS_TOP = 103
    CUP_TRACK_LINE = 12

    # cards of the tracks: size, gap, and the tops of the two rows; a cup of one or two races has
    # a single row, between them
    CARD_SIZE = (118, 80)
    CARD_GAP = 4
    CARD_TOPS = (42, 125)
    CARDS_PER_ROW = 2

    # end of the last cup: rows of a cup (most, fewest) and the first one
    HISTORY_TOP = 62
    HISTORY_LINES = (17, 9)

    # the winner: left edge and bottom of the driver, seconds per frame, center of the texts
    DRIVER_LEFT = 14
    DRIVER_TIME = 0.35
    TEXT_X = 186

    # confetti: pieces, rows per second (slowest, fastest) and the columns they sway
    CONFETTI = 70
    CONFETTI_SPEED = (22.0, 46.0)
    CONFETTI_SWAY = 5.0

    def __init__(self, flow: FlowRacing, menu):
        self.flow = flow
        self.menu = menu
        self.font: BitmapFontRender = menu.font
        self.anim_time: float = 0.0

    def event(self, event):
        pass

    def update(self, delta_time: float):
        self.anim_time += delta_time

    def render(self, screen):
        screens = {
            FlowRacing.SCREEN_CUP: self.render_cup,
            FlowRacing.SCREEN_CUP_TRACKS: self.render_tracks,
            FlowRacing.SCREEN_STANDINGS: self.render_standings,
            FlowRacing.SCREEN_WINNER: self.render_winner,
            FlowRacing.SCREEN_ALL_CUPS: self.render_all_cups,
        }
        if self.flow.screen in screens:
            screens[self.flow.screen](screen)

    # -------------------------
    # choosing a cup
    # -------------------------

    def render_cup(self, screen):
        """
            One cup at a time, so there is room for any number of them: the outlines of its
            tracks, its name and what is raced in it.
        """
        flow = self.flow
        cup = flow.cups[flow.cursor]
        tracks = cup['tracks']
        center_x = screen.get_width() // 2
        self.menu.render_heading(screen, "CHAMPIONSHIP")

        width, height = self.CUP_PANEL
        panel = pygame.Rect(center_x - width // 2, self.CUP_PANEL_TOP, width, height)
        self.menu.render_panel(screen, panel)
        if len(flow.cups) > 1:
            self.menu.render_side_arrows(screen, panel, panel.y + self.CUP_MAPS_TOP + self.CUP_MAPS[1] // 2)
        self.render_cup_maps(screen, tracks, center_x, panel.y + self.CUP_MAPS_TOP)

        self.font.draw_centered(screen, cup['name'], center_x, panel.y + self.CUP_NAME_TOP, scale=2)
        races = "1 RACE" if len(tracks) == 1 else f"{len(tracks)} RACES"
        self.font.draw_centered(screen, f"CUP {flow.cursor + 1}/{len(flow.cups)}   {races}", center_x,
                                panel.y + self.CUP_COUNT_TOP, color=ColorPalette.HUD_WARNING)

        for index, info in enumerate(tracks):
            y = panel.y + self.CUP_TRACKS_TOP + index * self.CUP_TRACK_LINE
            self.font.draw(screen, info['name'], center_x - 88, y)
            self.font.draw_right(screen, f"{info['laps']} LAPS", center_x + 88, y)
            if info['pit']:
                self.font.draw_right(screen, "PIT", center_x + 38, y, color=ColorPalette.HUD_WARNING)

        self.menu.render_help(screen, "ENTER: TRACKS   ESC: BACK")

    def render_cup_maps(self, screen, tracks: list, center_x: int, top: int):
        """
            The outlines of the tracks side by side, each in the middle of its share of the box.
        """
        width, height = self.CUP_MAPS
        scale = 2 if len(tracks) <= self.CUP_MAPS_BIG else 1
        share = width // len(tracks)
        left = center_x - share * len(tracks) // 2
        for index, info in enumerate(tracks):
            picture = self.track_picture(info, scale)
            x = left + index * share + (share - picture.get_width()) // 2
            screen.blit(picture, (x, top + (height - picture.get_height()) // 2))

    def track_picture(self, info: dict, scale: int) -> pygame.Surface:
        """
            The outline of the minimap, without its frame.
        """
        area = HudRender.MINIMAP_AREA.inflate(2, 2)
        outline = self.menu.track_outline(info['track']).subsurface(area)
        return assets.get_scaled(f"card_{info['track']}", area.width * scale, area.height * scale, surface=outline)

    def card_rect(self, screen, index: int, races: int) -> pygame.Rect:
        """
            Place of a card: two to a row, every row centered.
        """
        width, height = self.CARD_SIZE
        row = index // self.CARDS_PER_ROW
        in_row = min(self.CARDS_PER_ROW, races - row * self.CARDS_PER_ROW)
        left = (screen.get_width() - in_row * width - (in_row - 1) * self.CARD_GAP) // 2
        top = self.CARD_TOPS[row] if races > self.CARDS_PER_ROW else sum(self.CARD_TOPS) // 2
        return pygame.Rect(left + (index % self.CARDS_PER_ROW) * (width + self.CARD_GAP), top, width, height)

    def render_tracks(self, screen):
        """
            The tracks of the cup, the next one framed; the ones done show the human places.
        """
        cup = self.flow.championship
        center_x = screen.get_width() // 2
        self.font.draw_centered(screen, cup.cup['name'], center_x, 8, scale=2)
        self.font.draw_centered(screen, f"RACE {cup.race + 1}/{cup.races}: {cup.track['name']}", center_x, 29,
                                color=ColorPalette.HUD_WARNING)

        for index, info in enumerate(cup.cup['tracks']):
            self.render_card(screen, self.card_rect(screen, index, cup.races), info, index)

        first = cup.race == 0
        self.menu.render_help(screen, "ENTER: RACE   ESC: BACK" if first else "ENTER: RACE   ESC: QUIT CUP")

    def render_card(self, screen, card: pygame.Rect, info: dict, race: int):
        cup = self.flow.championship
        chosen = race == cup.race
        self.menu.render_panel(screen, card)
        if chosen:
            pygame.draw.rect(screen, ColorPalette.HUD_WARNING, card.inflate(2, 2), 2)

        self.font.draw(screen, info['name'], card.x + 6, card.y + 5, color=ColorPalette.HUD_WARNING if chosen else None)

        screen.blit(self.track_picture(info, scale=2), (card.x + 5, card.y + 15))

        kilometers = info['length'] * SettingsRacing.TOP_SPEED_KMH / 3600.0 / SettingsRacing.MAX_SPEED
        lines = [(f"{info['laps']} LAPS", None), (f"{kilometers:.1f} KM", None)]
        if info['pit']:
            lines.append(("PIT", ColorPalette.HUD_WARNING))
        if info['night']:
            lines.append(("NIGHT", ColorPalette.MENU_NIGHT))
        for index, (text, color) in enumerate(lines):
            self.font.draw_right(screen, text, card.right - 4, card.y + 18 + index * 11, color=color)
        self.font.draw(screen, f"{info['curves']} CURVES", card.x + 6, card.bottom - 13)

        places = [cup.result_of(entry, race) for entry in cup.humans]
        if None not in places:
            text = " ".join(BitmapFontRender.format_position(place[0]) for place in places)
            self.font.draw_right(screen, text, card.right - 4, card.bottom - 13, color=ColorPalette.HUD_WARNING)

    # -------------------------
    # points
    # -------------------------

    def driver_dot(self, screen, entry: int, x: int, y: int):
        color = self.flow.championship.colors.get(entry)
        pygame.draw.rect(screen, ColorPalette.CAR_DOTS.get(color, ColorPalette.WHITE), (x, y + 1, 6, 5))

    def render_standings(self, screen):
        """
            The 20 drivers by points: every race and the total, the podium apart from the rest.
        """
        cup = self.flow.championship
        width, height = screen.get_size()
        self.menu.render_panel(screen, pygame.Rect(8, 4, width - 16, height - 8))
        self.font.draw_centered(screen, cup.cup['name'], width // 2, 8, scale=2)
        if assets.exists('trophy_icon'):
            trophy = assets.get('trophy_icon')
            screen.blit(trophy, (14, 7))
            screen.blit(trophy, (width - 14 - trophy.get_width(), 7))

        # a short cup has fewer columns, next to the total
        columns = self.RACE_COLUMNS[-cup.races:]
        for race, right in enumerate(columns):
            self.font.draw_right(screen, f"R{race + 1}", right, self.TABLE_TOP - 10)
        self.font.draw_right(screen, "TOTAL", self.TOTAL_COLUMN, self.TABLE_TOP - 10)

        for index, entry in enumerate(cup.ranking()):
            y = self.TABLE_TOP + index * self.TABLE_LINE
            if index >= SettingsRacing.CUP_QUALIFY:
                y += self.TABLE_GAP
            color = ColorPalette.HUD_WARNING if entry in cup.humans else None
            self.font.draw_right(screen, f"{index + 1}", 30, y, color=color)
            self.driver_dot(screen, entry, 36, y)
            self.font.draw(screen, cup.name_of(entry), 48, y, color=color)
            for race, right in enumerate(columns):
                result = cup.result_of(entry, race)
                self.font.draw_right(screen, "-" if result is None else f"{result[1]}", right, y, color=color)
            self.font.draw_right(screen, f"{cup.total(entry)}", self.TOTAL_COLUMN, y, color=color)

        self.menu.render_table_line(screen, self.TABLE_TOP + SettingsRacing.CUP_QUALIFY * self.TABLE_LINE)
        left = cup.races - cup.race
        text = "ENTER: THE WINNER" if left == 0 else f"{left} {'RACE' if left == 1 else 'RACES'} LEFT   ENTER: GO ON"
        self.font.draw_centered(screen, text, width // 2, height - 17)

    # -------------------------
    # celebrations
    # -------------------------

    def render_confetti(self, screen):
        """
            Paper falling over the whole screen: every piece has its own column, speed and color.
        """
        width, height = screen.get_size()
        slow, fast = self.CONFETTI_SPEED
        for piece in range(self.CONFETTI):
            speed = slow + (fast - slow) * MathTools.hash01(piece, 1)
            y = (MathTools.hash01(piece, 2) * height + self.anim_time * speed) % height
            sway = math.sin(self.anim_time * 3.0 + piece) * self.CONFETTI_SWAY
            x = MathTools.hash01(piece, 3) * width + sway
            color = ColorPalette.CONFETTI[piece % len(ColorPalette.CONFETTI)]
            # it turns as it falls: wide, then on its edge
            flat = int(self.anim_time * 6.0 + piece) % 2 == 0
            pygame.draw.rect(screen, color, (int(x), int(y), 3 if flat else 1, 2))

    def render_driver(self, screen, color: str, bottom: int):
        """
            The driver celebrating, in the color of the car, cut off at the 'bottom' row.
        """
        frames = [name for name in ('driver_win_1', 'driver_win_2') if assets.exists(name)]
        if len(frames) == 0:
            body = assets.get(CarRender.colored('car_straight', color))
            screen.blit(body, (self.DRIVER_LEFT - 12, bottom - body.get_height()))
            return
        name = frames[int(self.anim_time / self.DRIVER_TIME) % len(frames)]
        if color is not None and assets.exists(f"{name}_{color}"):
            name = f"{name}_{color}"
        image = assets.get(name)
        screen.blit(image, (self.DRIVER_LEFT, bottom - image.get_height()))

    def render_winner(self, screen):
        """
            Who won the cup, and what the humans made of it.
        """
        flow = self.flow
        cup = flow.championship
        width, height = screen.get_size()
        winner = cup.ranking()[0]

        self.render_confetti(screen)
        name = cup.name_of(winner)
        self.font.draw_outlined(screen, cup.cup['name'], self.TEXT_X, 52)
        self.font.draw_outlined(screen, name, self.TEXT_X, 72, color=ColorPalette.HUD_WARNING, scale=2)
        self.font.draw_outlined(screen, "WIN THE CUP" if name == "YOU" else "WINS THE CUP", self.TEXT_X, 96)
        self.font.draw_outlined(screen, f"{cup.total(winner)} POINTS", self.TEXT_X, 110)

        lines = []
        for entry in cup.humans:
            place = BitmapFontRender.format_position(cup.place_of(entry))
            lines.append((f"{cup.name_of(entry)}: {place}   {cup.total(entry)} POINTS", None))
        if not cup.cup_passed():
            lines.append((f"TOP {SettingsRacing.CUP_QUALIFY} NEEDED TO GO ON", ColorPalette.HUD_REC))
        elif flow.last_cup:
            lines.append(("THAT WAS THE LAST CUP!", ColorPalette.HUD_WARNING))
        else:
            lines.append((f"NEXT: {flow.cups[flow.cup + 1]['name']}", ColorPalette.HUD_WARNING))

        panel_height = 10 + len(lines) * 12
        panel = pygame.Rect(16, height - 14 - panel_height, width - 32, panel_height)
        self.render_driver(screen, cup.colors.get(winner), panel.y)
        self.menu.render_panel(screen, panel)
        for index, (text, color) in enumerate(lines):
            self.font.draw_centered(screen, text, width // 2, panel.y + 7 + index * 12, color=color)
        self.menu.render_help(screen, "ENTER: GO ON")

    def render_all_cups(self, screen):
        """
            No cups left: the champion of them all, and the place in each cup since the title
            (closer together when there are many, and only the latest that fit).
        """
        flow = self.flow
        self.render_confetti(screen)
        self.render_driver(screen, SettingsRacing.CARS[flow.cars[0]].color, TitleRender.FOOTER_Y)

        center_x = screen.get_width() // 2
        self.font.draw_outlined(screen, "CHAMPION", center_x, 10, color=ColorPalette.HUD_WARNING, scale=3)
        self.font.draw_outlined(screen, "OF ALL THE CUPS", center_x, 38)

        top = self.HISTORY_TOP
        room = TitleRender.FOOTER_Y - top - 14
        most, fewest = self.HISTORY_LINES
        history = flow.history[-(room // fewest):]
        line = min(most, room // max(1, len(history)))
        self.menu.render_panel(screen, pygame.Rect(122, top, 126, 12 + len(history) * line))
        for index, (name, place) in enumerate(history):
            y = top + 6 + (line - 7) // 2 + index * line
            if place == 1 and line == most and assets.exists('trophy_icon'):
                screen.blit(assets.get('trophy_icon'), (125, y - 5))
            self.font.draw(screen, name.replace(" CUP", ""), 144, y)
            self.font.draw_right(screen, BitmapFontRender.format_position(place), 242, y, color=ColorPalette.HUD_WARNING)
        self.menu.render_help(screen, "ENTER: TITLE")
