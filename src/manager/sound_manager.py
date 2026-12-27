import pygame

from array import array
from pathlib import Path

from src.utils.singleton_meta import SingletonMeta

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting logging manager
logging = locator.get_locator('logging')

class SoundManager(metaclass=SingletonMeta):
    """
        Finds the songs ('assets/music/*.ogg') and the effects ('assets/sounds/*.wav') by name and
        loads the effects lazily. Without an audio device 'ready' is False and nothing is loaded; a
        name with no file is silence (logged once).
    """
    ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"

    MUSIC_DIR_NAME = "music"
    SOUNDS_DIR_NAME = "sounds"

    # the format of the files, so nothing is converted; a small buffer keeps the delay short
    RATE = 32000
    SAMPLE_BITS = -16
    CHANNELS = 2
    BUFFER = 512

    def __init__(self):
        self.music = self.build_index(self.MUSIC_DIR_NAME, "*.ogg")
        self.effects = self.build_index(self.SOUNDS_DIR_NAME, "*.wav")
        self.sounds = {}
        self.loops = {}
        # pygame.init() opens the device with these values, and goes on without one if it fails
        pygame.mixer.pre_init(self.RATE, self.SAMPLE_BITS, self.CHANNELS, self.BUFFER, allowedchanges=0)
        logging.info(f"sound index: {len(self.music)} songs, {len(self.effects)} effects")

    def build_index(self, folder: str, pattern: str) -> dict:
        return {file.stem: file for file in sorted((self.ASSETS_DIR / folder).glob(pattern))}

    @property
    def ready(self) -> bool:
        return pygame.mixer.get_init() is not None

    def has_music(self, name: str) -> bool:
        return name in self.music

    def has_effect(self, name: str) -> bool:
        return name in self.effects

    def get(self, name: str) -> pygame.mixer.Sound:
        """
            Effect (or jingle) by name, or None when it has no file.
        """
        if name not in self.sounds:
            path = self.effects.get(name) or self.music.get(name)
            if path is None:
                logging.info(f"no sound file: {name}")
            self.sounds[name] = pygame.mixer.Sound(str(path)) if path is not None else None
        return self.sounds[name]

    def get_loops(self, name: str, count: int, pan: float = 0.0) -> list:
        """
            The 'count' short loops of a sheet, one after the other in one file (an engine: one per
            rpm step), or an empty list. The pan (-1 left, +1 right) is in the samples: the mixer
            forgets the pan of a channel whenever a queued loop begins.
        """
        key = (name, count, pan)
        if key not in self.loops:
            sheet = self.get(name)
            self.loops[key] = self.cut(sheet, count, pan) if sheet is not None else []
        return self.loops[key]

    def cut(self, sheet: pygame.mixer.Sound, count: int, pan: float) -> list:
        samples = array('h', sheet.get_raw())
        for side, gain in enumerate(self.pan_gains(pan)):
            if gain < 1.0:
                samples[side::2] = array('h', [int(gain * sample) for sample in samples[side::2]])
        size = len(samples) // count
        return [pygame.mixer.Sound(buffer=samples[index * size:(index + 1) * size].tobytes()) for index in range(count)]

    @staticmethod
    def pan_gains(pan: float) -> tuple:
        """
            Left and right volume; the side the sound comes from keeps its full volume.
        """
        return min(1.0, 1.0 - pan), min(1.0, 1.0 + pan)
