import pygame

from src.retrogear.utils.color_palette import ColorPalette

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class BitmapFontRender():
    """
        Text from the pixel fonts:
        - font_main: 8x8 cells, 5x7 white glyphs with a black shadow at +1,+1
        - font_speed: 8x14 seven-segment digits
        A color variant recolors the glyph and drops the shadow.
    """
    MAIN_FONT = 'font_main'
    SPEED_FONT = 'font_speed'

    LAYOUT = (
        "0123456789'\":.×/",
        "ABCDEFGHIJKLMNOP",
        "QRSTUVWXYZ-%!? +",
    )

    CELL = 8
    ADVANCE = 7

    # the eight neighbors drawn under outlined text
    OUTLINE_OFFSETS = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))
    SPEED_DIGIT_WIDTH = 8
    SPEED_DIGITS = "0123456789"

    def __init__(self):
        self.glyphs = {}
        for row, line in enumerate(self.LAYOUT):
            for column, char in enumerate(line):
                self.glyphs[char] = (column, row)

        # recolored sheets, by color
        self.sheets = {}

    def get_sheet(self, color: tuple = None) -> pygame.Surface:
        if color is None:
            return assets.get(self.MAIN_FONT)

        if color not in self.sheets:
            source = assets.get(self.MAIN_FONT)
            sheet = source.copy()
            for y in range(sheet.get_height()):
                for x in range(sheet.get_width()):
                    pixel = source.get_at((x, y))
                    if pixel.a == 0:
                        continue
                    # white glyph pixels take the color, shadow pixels are removed
                    if pixel.r > 127:
                        sheet.set_at((x, y), (color[0], color[1], color[2], 255))
                    else:
                        sheet.set_at((x, y), (0, 0, 0, 0))
            self.sheets[color] = sheet

        return self.sheets[color]

    def text_width(self, text: str, scale: int = 1) -> int:
        if len(text) == 0:
            return 0
        return ((len(text) - 1) * self.ADVANCE + self.CELL - 2) * scale

    def draw(self, screen, text: str, x: int, y: int, color: tuple = None, scale: int = 1):
        """
            Draw text with its top-left at (x, y). Unknown characters become spaces.
        """
        sheet = self.get_sheet(color)
        if scale != 1:
            key = f"{self.MAIN_FONT}_{color}"
            sheet = assets.get_scaled(
                self.MAIN_FONT,
                sheet.get_width() * scale,
                sheet.get_height() * scale,
                surface=sheet,
                key=key
            )

        cell = self.CELL * scale
        for index, char in enumerate(text.upper()):
            glyph = self.glyphs.get(char)
            if glyph is None or char == ' ':
                continue
            area = pygame.Rect(glyph[0] * cell, glyph[1] * cell, cell, cell)
            screen.blit(sheet, (x + index * self.ADVANCE * scale, y), area=area)

    def draw_centered(self, screen, text: str, center_x: int, y: int, color: tuple = None, scale: int = 1):
        self.draw(screen, text, center_x - self.text_width(text, scale) // 2, y, color, scale)

    def draw_right(self, screen, text: str, right_x: int, y: int, color: tuple = None, scale: int = 1):
        self.draw(screen, text, right_x - self.text_width(text, scale), y, color, scale)

    def draw_outlined(self, screen, text: str, center_x: int, y: int, color: tuple = ColorPalette.WHITE,
                      scale: int = 1, outline: tuple = ColorPalette.BLACK):
        """
            Centered text with a 1-px outline all around, readable over any part of the scene.
        """
        x = center_x - self.text_width(text, scale) // 2
        for dx, dy in self.OUTLINE_OFFSETS:
            self.draw(screen, text, x + dx, y + dy, color=outline, scale=scale)
        self.draw(screen, text, x, y, color=color, scale=scale)

    def draw_digits(self, screen, digits: str, x: int, y: int):
        """
            Seven-segment digits (spaces leave a gap).
        """
        sheet = assets.get(self.SPEED_FONT)
        height = sheet.get_height()
        for index, char in enumerate(digits):
            column = self.SPEED_DIGITS.find(char)
            if column < 0:
                continue
            area = pygame.Rect(column * self.SPEED_DIGIT_WIDTH, 0, self.SPEED_DIGIT_WIDTH, height)
            screen.blit(sheet, (x + index * self.SPEED_DIGIT_WIDTH, y), area=area)

    @staticmethod
    def format_time(seconds: float) -> str:
        """
            00'00"00 (minutes, seconds, hundredths).
        """
        hundredths = int(seconds * 100 + 0.5)
        minutes = min(99, hundredths // 6000)
        return f"{minutes:02d}'{(hundredths // 100) % 60:02d}\"{hundredths % 100:02d}"

    @staticmethod
    def format_position(position: int) -> str:
        """
            1ST, 2ND, 3RD, 4TH ... 11TH, 12TH, 13TH ... 21ST.
        """
        if 10 <= position % 100 <= 20:
            suffix = "TH"
        else:
            suffix = {1: "ST", 2: "ND", 3: "RD"}.get(position % 10, "TH")
        return f"{position}{suffix}"
