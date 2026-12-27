import os
import tempfile

from src.utils.singleton_meta import SingletonMeta

class EnvManager(metaclass=SingletonMeta):
    def __init__(self):
        # name project
        self.CAPTION = self.get_env("CAPTION", "RetroGame - Engine")

        # debug mode
        self.DEBUG_MODE = str(self.get_env('DEBUG_MODE', False)).lower() == "true"

        # logger config json
        self.LOGGEING_CONFIG_JSON = self.get_env('LOGGEING_CONFIG_JSON', "./src/json/logging/logging_config_default.json")

        # retrogear config
        self.SCREEN_WIDTH = int(self.get_env("SCREEN_WIDTH", 800))
        self.SCREEN_HEIGHT = int(self.get_env("SCREEN_HEIGHT", 600))

        self.FPS = int(self.get_env("FPS", 60))

        # internal pixel art resolution, upscaled by an integer factor to the window
        self.RENDER_WIDTH = int(self.get_env("RENDER_WIDTH", 256))
        self.RENDER_HEIGHT = int(self.get_env("RENDER_HEIGHT", 224))

        # folder for debug captures (F12) and input recordings (F11), outside the repo by default
        self.CAPTURE_DIR = self.get_env("CAPTURE_DIR", "") or os.path.join(tempfile.gettempdir(), "retrogear_captures")

        # track to race: an id from tracks/ ('green_hills') or a path to a .json file
        self.TRACK = self.get_env("TRACK", "") or "green_hills"

        # first screen: 'title' (menus) or 'race' (straight into the race, ENTER restarts it)
        self.START_SCREEN = (self.get_env("START_SCREEN", "") or "title").lower()

        # volumes the game opens with, from 0 (off) to 10; the OPTIONS screen changes them
        self.MUSIC_VOLUME = min(10, max(0, int(self.get_env("MUSIC_VOLUME", "") or 7)))
        self.EFFECTS_VOLUME = min(10, max(0, int(self.get_env("EFFECTS_VOLUME", "") or 8)))

    def get_env(self, key, otherwise=None):
        return os.getenv(key, otherwise)
    
    def set_env(self, key, value):
        os.environ[key] = value