import os
import pygame

from pathlib import Path

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting logging manager
logging = locator.get_locator('logging')

class CaptureTools():
    """
        Screenshots and contact sheets for debugging, with hard size caps so no
        output image is ever giant. Never writes inside the repository.
    """
    REPO_ROOT = Path(__file__).resolve().parents[3]

    MAX_SIDE = 1024
    MAX_PIXELS = 1_000_000
    MAX_ZOOM_SIDE = 512

    SHEET_COLUMNS = 4
    SHEET_LABEL_HEIGHT = 12
    SHEET_GAP = 2
    SHEET_BG = (40, 40, 40)
    SHEET_LABEL_COLOR = (255, 255, 255)

    @staticmethod
    def is_inside_repo(path) -> bool:
        resolved = Path(path).resolve()
        return resolved == CaptureTools.REPO_ROOT or CaptureTools.REPO_ROOT in resolved.parents

    @staticmethod
    def within_caps(width: int, height: int) -> bool:
        return max(width, height) <= CaptureTools.MAX_SIDE and width * height <= CaptureTools.MAX_PIXELS

    @staticmethod
    def save_surface(surface: pygame.Surface, directory, name: str):
        """
            Save a surface as PNG. Returns the path, or None when refused.
        """
        if CaptureTools.is_inside_repo(directory):
            logging.info(f"capture refused, folder is inside the repository: {directory}")
            return None

        if not CaptureTools.within_caps(surface.get_width(), surface.get_height()):
            logging.info(f"capture refused, image too large: {surface.get_size()}")
            return None

        os.makedirs(directory, exist_ok=True)
        path = os.path.join(str(directory), name)
        pygame.image.save(surface, path)
        return path

    @staticmethod
    def fit_zoom(width: int, height: int, zoom: int, max_side: int) -> int:
        """
            Largest integer zoom (<= requested, >= 1) that keeps both sides under max_side.
        """
        zoom = max(1, int(zoom))
        while zoom > 1 and (width * zoom > max_side or height * zoom > max_side):
            zoom -= 1
        return zoom

    @staticmethod
    def crop_zoom(surface: pygame.Surface, rect: pygame.Rect, zoom: int) -> pygame.Surface:
        """
            Crop a region first, then upscale it (nearest-neighbor), clamped to MAX_ZOOM_SIDE.
        """
        rect = pygame.Rect(rect).clip(surface.get_rect())
        if rect.width == 0 or rect.height == 0:
            return surface.copy()

        fitted = CaptureTools.fit_zoom(rect.width, rect.height, zoom, CaptureTools.MAX_ZOOM_SIDE)
        if fitted != zoom:
            logging.info(f"zoom {zoom} clamped to {fitted} for a {rect.width}x{rect.height} crop")

        cropped = surface.subsurface(rect).copy()
        return pygame.transform.scale(cropped, (rect.width * fitted, rect.height * fitted))

    @staticmethod
    def contact_sheets(frames: list, columns: int = SHEET_COLUMNS) -> list:
        """
            Lay out (label, surface) frames in one or more sheets, each within the size caps.
        """
        if len(frames) == 0:
            return []

        cell_width = max(surface.get_width() for _, surface in frames) + CaptureTools.SHEET_GAP
        cell_height = max(surface.get_height() for _, surface in frames) + CaptureTools.SHEET_LABEL_HEIGHT + CaptureTools.SHEET_GAP

        columns = max(1, min(columns, CaptureTools.MAX_SIDE // cell_width, len(frames)))
        rows_per_sheet = max(1, CaptureTools.MAX_SIDE // cell_height)
        while rows_per_sheet > 1 and not CaptureTools.within_caps(columns * cell_width, rows_per_sheet * cell_height):
            rows_per_sheet -= 1

        per_sheet = columns * rows_per_sheet
        font = pygame.font.SysFont(None, 14)

        sheets = []
        for start in range(0, len(frames), per_sheet):
            chunk = frames[start:start + per_sheet]
            rows = (len(chunk) + columns - 1) // columns
            sheet = pygame.Surface((min(columns, len(chunk)) * cell_width, rows * cell_height))
            sheet.fill(CaptureTools.SHEET_BG)

            for index, (label, surface) in enumerate(chunk):
                x = (index % columns) * cell_width
                y = (index // columns) * cell_height
                text = font.render(f"{start + index + 1}. {label}", False, CaptureTools.SHEET_LABEL_COLOR)
                sheet.blit(text, (x + 1, y))
                sheet.blit(surface, (x, y + CaptureTools.SHEET_LABEL_HEIGHT))

            sheets.append(sheet)

        return sheets

    @staticmethod
    def diff_ratio(surface_a: pygame.Surface, surface_b: pygame.Surface) -> float:
        """
            Share of pixels that differ between two surfaces (1.0 if the sizes differ).
        """
        if surface_a.get_size() != surface_b.get_size():
            return 1.0

        bytes_a = pygame.image.tobytes(surface_a, "RGB")
        bytes_b = pygame.image.tobytes(surface_b, "RGB")
        if bytes_a == bytes_b:
            return 0.0

        total = len(bytes_a) // 3
        changed = 0
        for index in range(0, len(bytes_a), 3):
            if bytes_a[index:index + 3] != bytes_b[index:index + 3]:
                changed += 1
        return changed / total
