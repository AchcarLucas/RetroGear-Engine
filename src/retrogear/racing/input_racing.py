import pygame

from src.retrogear.racing.settings_racing import SettingsRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class InputRacing():
    """
        Player actions built from KEYDOWN/KEYUP events only (no polling), so injected
        events behave exactly like the keyboard.
        - held actions: accelerate, brake, left, right
        - edge actions (pressed once): nitro, restart, gears, menu keys, read with consume()
        'key_map' is one of the SettingsRacing.KEY_ACTIONS* maps (action -> keys).
    """
    def __init__(self, key_map: dict = SettingsRacing.KEY_ACTIONS):
        self.key_map = key_map
        self.key_actions = {}
        for action, keys in key_map.items():
            for key in keys:
                self.key_actions[key] = action

        self.held_keys = set()
        self.pressed = set()

    def action_of(self, key: int):
        return self.key_actions.get(key)

    def is_held(self, action: str) -> bool:
        return any(self.key_actions[key] == action for key in self.held_keys)

    def held_actions(self) -> list:
        return sorted({self.key_actions[key] for key in self.held_keys})

    def event(self, event) -> list:
        """
            Apply one pygame event. Returns the action changes as (action, pressed),
            only when an action's state changes (two keys of the same action count once).
        """
        if event.type == pygame.WINDOWFOCUSLOST:
            return self.clear()

        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return []

        action = self.action_of(event.key)
        if action is None:
            return []

        was_held = self.is_held(action)
        if event.type == pygame.KEYDOWN:
            self.held_keys.add(event.key)
        else:
            self.held_keys.discard(event.key)
        is_held = self.is_held(action)

        if was_held == is_held:
            return []

        if is_held:
            self.pressed.add(action)
        return [(action, is_held)]

    def clear(self) -> list:
        """
            Release every key (window focus lost). Returns the released actions.
        """
        released = [(action, False) for action in self.held_actions()]
        self.held_keys.clear()
        return released

    def consume(self, action: str) -> bool:
        """
            True once per press of an edge action.
        """
        if action not in self.pressed:
            return False
        self.pressed.discard(action)
        return True

    def end_step(self):
        """
            Presses not used during a simulation step are dropped.
        """
        self.pressed.clear()

    @property
    def steer(self) -> int:
        return int(self.is_held('right')) - int(self.is_held('left'))

    @property
    def accelerate(self) -> bool:
        return self.is_held('accelerate')

    @property
    def brake(self) -> bool:
        return self.is_held('brake')
