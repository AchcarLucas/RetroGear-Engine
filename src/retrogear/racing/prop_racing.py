from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class PropRacing():
    """
        One roadside object placed on the track.
        - z: subsegment index (world distance)
        - x: lane position (-1 left road edge, +1 right road edge)
        - half_width_world: half of the hit width, in world units
        - kind: 'sprite' (one image) or 'gantry' (left half plus its mirror, spanning the road)
    """
    KIND_SPRITE = 'sprite'
    KIND_GANTRY = 'gantry'

    def __init__(self,
                 sprite: str,
                 z: int,
                 x: float,
                 scale: float = 1.0,
                 solid: bool = False,
                 half_width_world: float = 0.0,
                 flip: bool = False,
                 kind: str = KIND_SPRITE
        ):
        self.sprite = sprite
        self.z = z
        self.x = x
        self.scale = scale
        self.solid = solid
        self.half_width_world = half_width_world
        self.flip = flip
        self.kind = kind

    def __repr__(self):
        return f"PropRacing({self.sprite}, z={self.z}, x={self.x:.2f}, solid={self.solid})"
