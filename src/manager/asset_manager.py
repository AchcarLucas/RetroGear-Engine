import pygame

from pathlib import Path

from src.utils.singleton_meta import SingletonMeta

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting logging manager
logging = locator.get_locator('logging')

class AssetManager(metaclass=SingletonMeta):
    """
        Loads PNGs from 'assets/' lazily (after the display mode is set) and caches
        the images, sprite sheet frames and nearest-neighbor scaled copies.
        Assets live in category folders ('assets/props/cone.png') and are found by
        name alone, so the code and the track files never hold a folder.
    """
    ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"

    # editable sources (.pxo / .pvx) and their folders are not game images
    SOURCE_DIR_NAME = "raw"

    MAX_SCALED_CACHE = 800

    def __init__(self):
        self.images = {}
        self.frames = {}
        self.scaled = {}
        self.bounds = {}
        self.index = self.build_index()

    def build_index(self) -> dict:
        """
            Asset name -> PNG path, from every folder under 'assets/' except the 'raw' ones.
        """
        index = {}
        for file in sorted(self.ASSETS_DIR.rglob("*.png")):
            if self.SOURCE_DIR_NAME in file.relative_to(self.ASSETS_DIR).parts:
                continue
            if file.stem in index:
                logging.info(f"asset name used twice, keeping {index[file.stem]}: {file}")
                continue
            index[file.stem] = file
        logging.info(f"asset index: {len(index)} images")
        return index

    def path(self, name: str) -> Path:
        # unknown names keep the old flat path, so the load error names the missing file
        return self.index.get(name, self.ASSETS_DIR / f"{name}.png")

    def exists(self, name: str) -> bool:
        return name in self.index

    def get(self, name: str) -> pygame.Surface:
        """
            Image by asset name (file name without '.png').
        """
        if name not in self.images:
            self.images[name] = pygame.image.load(str(self.path(name))).convert_alpha()
            logging.info(f"asset loaded: {name}")
        return self.images[name]

    def get_frames(self, name: str, frame_width: int) -> list:
        """
            Frames of a horizontal sprite sheet, as subsurfaces.
        """
        key = (name, frame_width)
        if key not in self.frames:
            sheet = self.get(name)
            count = sheet.get_width() // frame_width
            self.frames[key] = [
                sheet.subsurface(pygame.Rect(index * frame_width, 0, frame_width, sheet.get_height()))
                for index in range(count)
            ]
        return self.frames[key]

    def get_sequence(self, prefix: str) -> list:
        """
            Names '<prefix>_1', '<prefix>_2', ... while the files exist.
        """
        names = []
        while self.exists(f"{prefix}_{len(names) + 1}"):
            names.append(f"{prefix}_{len(names) + 1}")
        return names

    def get_bounds(self, name: str) -> pygame.Rect:
        """
            Bounding rectangle of the opaque pixels.
        """
        if name not in self.bounds:
            self.bounds[name] = self.get(name).get_bounding_rect()
        return self.bounds[name]

    def get_scaled(self,
                   name: str,
                   width: int,
                   height: int,
                   flip: bool = False,
                   surface: pygame.Surface = None,
                   key: str = None
        ) -> pygame.Surface:
        """
            Nearest-neighbor scaled (and optionally mirrored) copy, cached by size.
            'surface' and 'key' allow scaling a frame that is not a whole asset.
        """
        cache_key = (key or name, width, height, flip)
        if cache_key not in self.scaled:
            # props near the camera produce many sizes: keep the cache bounded
            if len(self.scaled) >= self.MAX_SCALED_CACHE:
                self.scaled.clear()
            source = surface if surface is not None else self.get(name)
            scaled = pygame.transform.scale(source, (max(1, width), max(1, height)))
            if flip:
                scaled = pygame.transform.flip(scaled, True, False)
            self.scaled[cache_key] = scaled
        return self.scaled[cache_key]
