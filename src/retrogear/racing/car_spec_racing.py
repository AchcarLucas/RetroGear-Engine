class CarSpecRacing():
    """
        One selectable car: a name, a body color and factors over the SettingsRacing physics
        (1.0 = the balanced red car, which every AI car also uses).
        - color: suffix of the car sprites (None = the red car)
        - fuel_use: above 1.0 the tank lasts less
    """
    def __init__(self,
                 name: str,
                 color: str = None,
                 top_speed: float = 1.0,
                 acceleration: float = 1.0,
                 grip: float = 1.0,
                 fuel_use: float = 1.0
        ):
        self.name = name
        self.color = color
        self.top_speed = top_speed
        self.acceleration = acceleration
        self.grip = grip
        self.fuel_use = fuel_use

    def __repr__(self):
        return f"CarSpecRacing({self.name}, color={self.color})"
