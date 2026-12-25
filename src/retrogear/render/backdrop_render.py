from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.racing.settings_racing import SettingsRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting asset manager
assets = locator.get_locator('assets')

class BackdropRender(IEngine):
    """
        Horizon strip (tiled landscape) with its bottom on the farthest road row, sunk
        BACKDROP_SINK rows under it so the hill tops fit in a split-screen view.
        Curves scroll it sideways.
    """
    def __init__(self, backdrop: str = None):
        self.backdrop = backdrop
        self.offset: float = 0.0
        self.horizon_y: float = SettingsRacing.HORIZON_Y

    def scroll(self, curve: float, distance: float):
        """
            A right curve (positive) moves the scenery to the left.
        """
        self.offset -= curve * distance * SettingsRacing.BACKDROP_SCROLL

    def event(self, event):
        pass

    def update(self, delta_time: float):
        pass

    def render(self, screen):
        if self.backdrop is None:
            return

        image = assets.get(self.backdrop)
        width = image.get_width()

        y = int(self.horizon_y) - image.get_height() + SettingsRacing.BACKDROP_SINK
        x = int(self.offset % width) - width

        while x < screen.get_width():
            screen.blit(image, (x, y))
            x += width
