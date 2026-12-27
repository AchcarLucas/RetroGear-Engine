import pygame
import sys

from datetime import datetime

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.render.view_render import ViewRender
from src.retrogear.render.menu_render import MenuRender
from src.retrogear.render.sound_render import SoundRender

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.track_library_racing import TrackLibraryRacing
from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.racer_racing import RacerRacing
from src.retrogear.racing.field_racing import FieldRacing
from src.retrogear.racing.driver_racing import DriverRacing
from src.retrogear.racing.flow_racing import FlowRacing
from src.retrogear.racing.input_racing import InputRacing
from src.retrogear.racing.input_recorder_racing import InputRecorderRacing
from src.retrogear.racing.settings_racing import SettingsRacing
from src.retrogear.racing.sound_racing import SoundRacing

from src.retrogear.utils.capture_tools import CaptureTools
from src.retrogear.utils.color_palette import ColorPalette
from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class RetroGearEngine(IEngine):
    # values the debug tools may set (DEBUG_MODE=true only)
    DEBUG_SET_KEYS = (
        'z', 'camera_z', 'x', 'speed', 'fuel', 'nitro', 'lap', 'traffic', 'rival_gap', 'autopilot', 'autopilot_2',
        'screen', 'players', 'car', 'car_2', 'gearbox', 'gearbox_2', 'cup', 'cup_race', 'cup_points'
    )
    # these rebuild the race (a recording starts with them)
    SETUP_KEYS = ('players', 'car', 'car_2', 'gearbox', 'gearbox_2')

    # prefix of the second player's actions in recordings and scripts
    SECOND_PLAYER = 'p2_'

    def __init__(self,
                 caption="Retro Gear - Engine",
                 screen_width=800,
                 screen_height=600,
                 fps=60
        ):
        self.caption = caption

        self.screen_width = screen_width
        self.screen_height = screen_height

        self.fps = fps

        self.running = False

        self.init()
        self.setup_race()

    def init(self):
        '''
            Pygame initialization
        '''
        pygame.init()

        logging.info(f"screen_width: {self.screen_width}")
        logging.info(f"screen_height: {self.screen_height}")

        flags = pygame.DOUBLEBUF | pygame.HWSURFACE

        # configurações da tela
        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height),
            flags
        )

        pygame.display.set_caption(self.caption)

        # configuração do relógio e do fps
        self.clock = pygame.time.Clock()

        # configuração da fonte
        self.font = pygame.font.SysFont(None, 24)

        # internal pixel art canvas, upscaled by an integer factor and centered in the window
        self.canvas = pygame.Surface((env.RENDER_WIDTH, env.RENDER_HEIGHT))
        self.upscale = max(1, min(self.screen_width // env.RENDER_WIDTH, self.screen_height // env.RENDER_HEIGHT))
        self.upscaled = pygame.Surface((env.RENDER_WIDTH * self.upscale, env.RENDER_HEIGHT * self.upscale))
        self.canvas_position = (
            (self.screen_width - self.upscaled.get_width()) // 2,
            (self.screen_height - self.upscaled.get_height()) // 2
        )

        logging.info(f"render: {env.RENDER_WIDTH}x{env.RENDER_HEIGHT} x{self.upscale}")

        # split screen: the player's view on top, the rival's below
        self.view_surfaces = [
            self.canvas.subsurface(pygame.Rect(0, 0, SettingsRacing.VIEW_WIDTH, SettingsRacing.VIEW_HEIGHT)),
            self.canvas.subsurface(pygame.Rect(0, SettingsRacing.VIEW_HEIGHT, SettingsRacing.VIEW_WIDTH, SettingsRacing.VIEW_HEIGHT)),
        ]

        # input and debug tools
        self.inputs = [InputRacing()]
        self.input_racing = self.inputs[0]
        self.menu_input = InputRacing(SettingsRacing.KEY_ACTIONS_MENU)
        self.input_recorder = InputRecorderRacing()
        self.capture_requested = False
        self.last_capture_path = None

        # fixed step simulation
        self.step_accumulator = 0.0
        self.step_count = 0

    def setup_race(self):
        '''
            Load the track named in .env TRACK and prepare a race; the menus open over it.
        '''
        self.flow = FlowRacing(track=env.TRACK, direct=env.START_SCREEN == 'race')
        self.menu_render = MenuRender(self.flow)
        self.sound_racing = SoundRacing(self.flow)
        self.sound_render = SoundRender(self.flow, self.sound_racing)

        self.loaded_track = None
        self.start_race()

    def start_race(self):
        '''
            Race with the choices of the menus (in a cup, its next track).
        '''
        if self.loaded_track != self.flow.track:
            self.racing_track: TrackRacing = TrackLibraryRacing.load(self.flow.track)
            self.loaded_track = self.flow.track

        self.setup_inputs()
        self.restart_race()

    def setup_inputs(self):
        '''
            One key map per human; alone, the player has both the arrows and WASD.
        '''
        if len(self.inputs) == self.flow.players:
            return
        if self.flow.players == 1:
            self.inputs = [InputRacing()]
        else:
            self.inputs = [InputRacing(SettingsRacing.KEY_ACTIONS_P1), InputRacing(SettingsRacing.KEY_ACTIONS_P2)]
        self.input_racing = self.inputs[0]

    def make_human(self, index: int) -> RacerRacing:
        spec = SettingsRacing.CARS[self.flow.cars[index]]
        return RacerRacing(
            car=PlayerRacing(self.racing_track, spec=spec, manual=self.flow.manuals[index], guided=True),
            race=RaceRacing(laps=self.racing_track.laps),
            color=spec.color
        )

    def restart_race(self):
        '''
            Fresh player, field, race and views on the same track (same state as a new engine).
        '''
        self.humans = [self.make_human(index) for index in range(self.flow.players)]

        # player 1, under the names the debug tools use
        self.player_racer = self.humans[0]
        self.player_racing = self.player_racer.car
        self.race_racing = self.player_racer.race

        cup = self.flow.championship
        self.field_racing = FieldRacing(
            self.racing_track,
            self.humans,
            drivers=cup.grid_drivers() if cup is not None else None
        )
        self.menu_render.field_racing = self.field_racing
        self.sound_racing.start(self.racing_track, self.field_racing)

        self.player_view = ViewRender(
            racing_track=self.racing_track,
            racer=self.player_racer,
            field_racing=self.field_racing,
            input_recorder=self.input_recorder
        )
        self.rival_view = ViewRender(
            racing_track=self.racing_track,
            racer=self.field_racing.rival,
            field_racing=self.field_racing
        )
        self.views = [self.player_view, self.rival_view]

        # race seconds driven since the ending began
        self.ending_race_time = 0.0

        # the player's view, under the names the debug tools use
        self.racing_render = self.player_view.racing_render
        self.car_render = self.player_view.car_render
        self.hud_render = self.player_view.hud_render

        # debug only: AI drivers at the humans' wheels
        self.autopilots = [None] * len(self.humans)

        # they drive the humans' cars on after the finish, while the camera stays at the line
        self.cooldown_drivers = [DriverRacing(seed=index * 1000, speed_cap=1.0) for index in range(len(self.humans))]

        for human_input in self.inputs:
            human_input.end_step()
        self.follow_camera()

        logging.info("race ready")

    def run(self):
        '''
            Main Loop
        '''
        self.running = True

        while self.running:
            delta_time = self.clock.tick(self.fps) / 1000.0  # Convert to seconds
            self.screen.fill((0, 0, 0))

            fps_text = self.font.render(f"FPS: {int(self.clock.get_fps())}", True, (255, 255, 255))
            self.screen.blit(fps_text, (10, 10))

            for event in pygame.event.get():
                self.event(event)

            self.update(delta_time)
            self.render()

            pygame.display.flip()
            pygame.display.update()

        pygame.quit()
        sys.exit()

    def event(self, event):
        '''
            Event management method
        '''
        if(event.type == pygame.QUIT):
            self.running = False

        if event.type == pygame.KEYDOWN and event.key == SettingsRacing.KEY_MUTE:
            self.flow.muted = not self.flow.muted
            return

        if env.DEBUG_MODE and event.type == pygame.KEYDOWN:
            if event.key == SettingsRacing.KEY_RECORD:
                if self.flow.running:
                    self.toggle_recording()
                return
            if event.key == SettingsRacing.KEY_CAPTURE:
                self.capture_requested = True
                return

        self.menu_input.event(event)
        self.race_keys(event)

        for view in self.views:
            view.event(event)

    def race_keys(self, event):
        '''
            Keys of the humans. Held keys are followed on every screen, so a key let go during
            a pause is known; one-press actions count (and are recorded) only while racing.
        '''
        for index, human_input in enumerate(self.inputs):
            prefix = self.SECOND_PLAYER if index == 1 else ''
            for action, pressed in human_input.event(event):
                edge = pressed and action in SettingsRacing.EDGE_ACTIONS
                if edge and (not self.flow.running or (action == 'restart' and not self.flow.direct)):
                    human_input.consume(action)
                    continue
                self.input_recorder.log_key(f"{prefix}{action}", pressed)

    def update(self, delta_time):
        '''
            Logic management method: runs whole fixed steps for the elapsed time
        '''
        self.step_accumulator += delta_time

        steps = 0
        while self.step_accumulator >= SettingsRacing.FIXED_STEP and steps < SettingsRacing.MAX_STEPS_PER_FRAME:
            self.step(SettingsRacing.FIXED_STEP)
            self.step_accumulator -= SettingsRacing.FIXED_STEP
            steps += 1

        # too far behind (window dragged, breakpoint): drop the backlog
        if steps == SettingsRacing.MAX_STEPS_PER_FRAME:
            self.step_accumulator = 0.0

        self.sound_render.update(delta_time)

    def step(self, delta_time):
        '''
            One fixed simulation step
        '''
        self.step_count += 1

        if not self.flow.running:
            self.step_menu(delta_time)
        elif self.menu_input.consume('menu_back'):
            self.flow.pause()
            self.sound_racing.update_menu()
        elif not self.flow.direct and self.race_over() and self.menu_input.consume('menu_confirm'):
            self.stop_recording()
            self.flow.go(FlowRacing.SCREEN_ENDING)
            self.field_racing.start_ending()
            self.ending_race_time = 0.0
        else:
            self.step_race(delta_time)

        self.menu_input.end_step()

    def step_menu(self, delta_time):
        '''
            Menus, pause and results: the race is not stepped
        '''
        command = self.flow.update(self.menu_input)
        self.menu_render.update(delta_time)

        if command == FlowRacing.QUIT:
            self.running = False
        elif command is not None:
            self.stop_recording()
            self.start_race()
        elif not self.flow.in_race:
            self.stop_recording()

        if self.flow.ending:
            self.step_ending(delta_time)
        self.sound_racing.update_menu()

    def step_ending(self, delta_time):
        '''
            The race fades to black; then the other cars finish it out of sight, many steps at a
            time, and the results open once every car has its place
        '''
        if self.flow.fading:
            self.flow.ending_time += delta_time
            return

        for _ in range(SettingsRacing.ENDING_SPEED):
            if self.field_racing.all_ended:
                break
            if self.ending_race_time >= SettingsRacing.ENDING_LIMIT:
                self.field_racing.finish_remaining()
                break
            self.step_cars(delta_time)
            self.ending_race_time += delta_time

        if self.field_racing.all_ended:
            if self.flow.championship is not None:
                self.flow.championship.score(self.field_racing)
            self.flow.go(FlowRacing.SCREEN_RESULTS)

    def race_over(self) -> bool:
        '''
            Every human has finished or run dry
        '''
        return all(human.race.ended for human in self.humans)

    def step_race(self, delta_time):
        '''
            The humans, then the field, then the views
        '''
        self.input_recorder.tick()

        if self.flow.direct and self.input_racing.consume('restart'):
            self.restart_race()

        self.step_cars(delta_time)

        for view in self.views:
            view.update(delta_time)

        self.sound_racing.update(delta_time)

        for human_input in self.inputs:
            human_input.end_step()

    def step_cars(self, delta_time):
        '''
            One race step of every car: the humans, then the field
        '''
        for index in range(len(self.humans)):
            self.step_human(index, delta_time)

        self.field_racing.update(delta_time)

    def step_human(self, index: int, delta_time: float):
        race = self.humans[index].race
        car = self.humans[index].car
        controls = race.racing

        race.update(delta_time)

        inputs = {}
        if controls:
            inputs = self.human_inputs(index, delta_time)
        elif race.state == RaceRacing.STATE_FINISHED:
            inputs = self.cooldown_drivers[index].inputs(self.humans[index], self.field_racing, delta_time)

        crossings = car.update(
            delta_time,
            steer=inputs.get('steer', 0),
            accelerate=inputs.get('accelerate', False),
            brake=inputs.get('brake', False),
            nitro=inputs.get('nitro', False),
            active=controls,
            gear_up=inputs.get('gear_up', False),
            gear_down=inputs.get('gear_down', False)
        )

        for _ in range(crossings):
            race.cross_line()

        if car.fuel <= 0.0 and not car.pit.active and car.speed < SettingsRacing.OUT_OF_FUEL_SPEED:
            race.run_out_of_fuel()

    def human_inputs(self, index: int, delta_time: float) -> dict:
        '''
            Inputs of one human from the keys, or from its autopilot (debug).
        '''
        if self.autopilots[index] is not None:
            return self.autopilots[index].inputs(self.humans[index], self.field_racing, delta_time)

        human_input = self.inputs[index]
        return {
            'steer': human_input.steer,
            'accelerate': human_input.accelerate,
            'brake': human_input.brake,
            'nitro': human_input.consume('nitro'),
            'gear_up': human_input.consume('gear_up'),
            'gear_down': human_input.consume('gear_down')
        }

    def follow_camera(self):
        '''
            Each view's camera behind its car
        '''
        for view in self.views:
            view.follow()

    def render(self):
        '''
            Rendering management method
        '''
        self.render_canvas()

        if self.capture_requested:
            self.capture_requested = False
            self.save_capture()

        self.screen.fill(ColorPalette.WINDOW_BARS)

        pygame.transform.scale(self.canvas, self.upscaled.get_size(), self.upscaled)
        self.screen.blit(self.upscaled, self.canvas_position)

        fps_text = self.font.render(f"FPS: {int(self.clock.get_fps())}", True, (255, 255, 255))
        self.screen.blit(fps_text, (10, 10))

        pygame.display.flip()

    def render_canvas(self):
        '''
            Draw the game at the internal resolution
        '''
        if not self.flow.in_race and not self.flow.fading:
            self.menu_render.render(self.canvas)
            return

        # a lone player's results cover both halves, so the banners give way to them
        covered = len(self.humans) == 1 and self.hud_render.results_ready()
        for view in self.views:
            view.hud_render.show_banner = not covered

        for view, surface in zip(self.views, self.view_surfaces):
            view.render(surface)

        divider_y = SettingsRacing.VIEW_HEIGHT - 1
        pygame.draw.line(self.canvas, ColorPalette.SPLIT_LINE, (0, divider_y), (self.canvas.get_width() - 1, divider_y))

        if covered:
            self.hud_render.render_results(self.canvas)
        elif len(self.humans) > 1 and self.race_over():
            self.hud_render.render_prompt(self.canvas)

        if self.flow.paused or self.flow.fading:
            self.menu_render.render(self.canvas)

    # -------------------------
    # debug tools (DEBUG_MODE=true)
    # -------------------------

    def save_capture(self):
        '''
            F12: save the internal canvas as PNG in CAPTURE_DIR
        '''
        label = self.input_recorder.log_capture()
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        path = CaptureTools.save_surface(self.canvas, env.CAPTURE_DIR, f"capture_{stamp}_{label}.png")
        if path is not None:
            self.last_capture_path = path
            logging.info(f"capture saved: {path}")

    def toggle_recording(self):
        '''
            F11: start recording (restarts the race) or stop and save the input script
        '''
        if self.input_recorder.active:
            self.stop_recording()
            return

        self.restart_race()

        held = self.input_racing.held_actions()
        if len(self.inputs) > 1:
            held += [f"{self.SECOND_PLAYER}{action}" for action in self.inputs[1].held_actions()]
        self.input_recorder.start(held, setup=self.setup_lines())

    def stop_recording(self):
        if self.input_recorder.active:
            self.input_recorder.stop(env.CAPTURE_DIR)

    def setup_values(self) -> dict:
        '''
            The menu choices as numbers (cars from 1, gearbox 0 automatic / 1 manual)
        '''
        flow = self.flow
        return {
            'players': flow.players,
            'car': flow.cars[0] + 1,
            'car_2': flow.cars[1] + 1,
            'gearbox': int(flow.manuals[0]),
            'gearbox_2': int(flow.manuals[1]),
        }

    def cup_values(self) -> dict:
        '''
            The cup being played (from 1, 0 without one), its race (from 1), and player 1's points
            and place in it
        '''
        championship = self.flow.championship
        if championship is None:
            return {'cup': 0, 'cup_race': 0, 'points': 0, 'cup_place': 0}
        entry = championship.humans[0]
        return {
            'cup': championship.number + 1,
            'cup_race': min(championship.race + 1, championship.races),
            'points': championship.total(entry),
            'cup_place': championship.place_of(entry),
        }

    def set_cup(self, name: str, value: int):
        '''
            Debug: open a cup on its tracks (cup=n), jump to one of its races with the earlier ones
            won (cup_race=n), or change player 1's points so far (cup_points=n).
        '''
        flow = self.flow
        flow.direct = False
        if name == 'cup':
            flow.load_cups()
            flow.cup = MathTools.clamp_range(value, 1, len(flow.cups)) - 1
            flow.start_cup()
            flow.go(FlowRacing.SCREEN_CUP_TRACKS)
            return
        if flow.championship is None:
            flow.go(FlowRacing.SCREEN_CUP_TRACKS)
        if name == 'cup_race':
            flow.championship.fill_results(value - 1)
        else:
            flow.championship.set_total(value)

    def setup_lines(self) -> list:
        '''
            Script lines that rebuild this race; the second player's only with two players
        '''
        lines = [f"# track: {self.flow.track}"]
        for name, value in self.setup_values().items():
            if self.flow.players > 1 or not name.endswith('_2'):
                lines.append(f"set {name}={value}")
        return lines

    def key_for(self, action: str) -> int:
        '''
            First key of an action name (menu_*, p2_* or a race action) with the current key maps
        '''
        if action.startswith(self.SECOND_PLAYER):
            keys = SettingsRacing.KEY_ACTIONS_P2[action[len(self.SECOND_PLAYER):]]
        elif action in SettingsRacing.KEY_ACTIONS_MENU:
            keys = SettingsRacing.KEY_ACTIONS_MENU[action]
        else:
            keys = self.input_racing.key_map[action]
        return keys[0]

    def debug_state(self) -> dict:
        '''
            Numbers for the capture driver and its input scripts
        '''
        player = self.player_racing
        race = self.race_racing
        field = self.field_racing
        rival = field.rival

        return {
            'step': self.step_count,
            'state': race.state,
            'lap': race.lap,
            'time': round(race.total_time, 3),
            'lap_time': round(race.lap_time, 3),
            'z': round(player.z, 3),
            'camera_z': round(self.racing_render.camera_z, 3),
            'x': round(player.x, 3),
            'speed': round(player.speed, 3),
            'speed_kmh': player.speed_kmh,
            'gear': player.gear,
            'fuel': round(player.fuel, 4),
            'nitro': player.nitro_left,
            'nitro_active': int(player.nitro_active),
            'offroad': int(player.offroad),
            'skidding': int(player.skidding),
            'hits': player.hits,
            'curve': player.segment.racing_curve_factor,
            'position': field.position_of(self.player_racer),
            'bumps': player.bumps,
            'traffic': len(field.bots()),
            'rival_gap': round(field.progress(rival) - field.progress(self.player_racer), 3),
            'rival_position': field.position_of(rival),
            'rival_z': round(rival.car.z, 3),
            'rival_x': round(rival.car.x, 3),
            'rival_speed': round(rival.car.speed, 3),
            'rival_lap': rival.race.lap,
            'rival_hits': rival.car.hits,
            'rival_state': rival.race.state,
            'rival_fuel': round(rival.car.fuel, 4),
            'rival_nitro': rival.car.nitro_left,
            'rival_gear': rival.car.gear,
            'rival_in_pit': rival.car.pit.state,
            'rival_pit_stops': rival.car.pit.stops,
            'rpm': round(player.rpm_ratio, 3),
            'in_pit': player.pit.state,
            'pit_stops': player.pit.stops,
            'pit_cars': sum(1 for racer in field.racers if racer.car.pit.stops > 0),
            'most_stops': max(racer.car.pit.stops for racer in field.racers),
            'dry_cars': sum(1 for racer in field.racers if racer.race.state == RaceRacing.STATE_OUT_OF_FUEL),
            'finished_cars': len(field.finish_order),
            'screen': self.flow.screen,
            'paused': int(self.flow.paused),
            'cursor': self.flow.cursor,
            'music': self.sound_racing.music_number,
            'sound_events': self.sound_racing.event_count,
            'muted': int(self.flow.muted),
            'music_volume': self.flow.volumes[0],
            'effects_volume': self.flow.volumes[1],
            **self.cup_values(),
            **self.setup_values(),
        }

    def debug_set(self, name: str, value: float) -> bool:
        '''
            Teleport or prepare a state (whitelisted values only)
        '''
        if not env.DEBUG_MODE or name not in self.DEBUG_SET_KEYS:
            return False

        player = self.player_racing
        race = self.race_racing
        length = self.racing_track.get_max_distance()

        if name == 'z':
            player.z = value % length
            race.line_started = True
        elif name == 'camera_z':
            player.z = (value + SettingsRacing.CAR_Z_OFFSET) % length
            race.line_started = True
        elif name == 'x':
            player.x = MathTools.clamp_range(value, -SettingsRacing.X_LIMIT, SettingsRacing.X_LIMIT)
            player.offroad = abs(player.x) > SettingsRacing.OFFROAD_LIMIT
        elif name == 'speed':
            player.speed = max(0.0, value)
        elif name == 'fuel':
            player.fuel = MathTools.clamp_range(value, 0.0, 1.0)
        elif name == 'nitro':
            player.nitro_left = max(0, int(value))
        elif name == 'lap':
            race.lap = MathTools.clamp_range(int(value), 1, race.laps)
            race.line_started = True
        elif name == 'traffic':
            self.field_racing.keep_bots(int(value))
        elif name == 'rival_gap':
            self.field_racing.place_rival(value)
        elif name == 'autopilot':
            self.set_autopilot(0, value)
        elif name == 'autopilot_2':
            self.set_autopilot(1, value)
        elif name == 'screen':
            self.flow.direct = False
            self.flow.go(MathTools.clamp_range(int(value), FlowRacing.SCREEN_TITLE, FlowRacing.SCREEN_OPTIONS))
        elif name in ('cup', 'cup_race', 'cup_points'):
            self.set_cup(name, int(value))
        elif name in self.SETUP_KEYS:
            self.set_choice(name, int(value))

        if self.autopilots[0] is not None and name in ('z', 'camera_z', 'x'):
            self.autopilots[0].target_x = None

        # a teleport shows its race position at once, not one step later
        self.field_racing.update_standings()
        self.follow_camera()
        return True

    def set_choice(self, name: str, value: int):
        '''
            Debug: change a menu choice and rebuild the race with it.
        '''
        flow = self.flow
        index = 1 if name.endswith('_2') else 0
        if name == 'players':
            flow.players = MathTools.clamp_range(value, 1, 2)
        elif name.startswith('car'):
            flow.cars[index] = MathTools.clamp_range(value, 1, len(SettingsRacing.CARS)) - 1
        else:
            flow.manuals[index] = value > 0
        self.start_race()

    def set_autopilot(self, index: int, speed_cap: float):
        '''
            Debug: an AI driver at a human's wheel with this speed cap (0 = keys again).
            It fires its nitros like the rival but never blocks or catches up.
        '''
        if index >= len(self.humans):
            return
        if speed_cap <= 0.0:
            self.autopilots[index] = None
            return

        self.autopilots[index] = DriverRacing(seed=index * 1000, speed_cap=speed_cap, rival=True)
        logging.info(f"autopilot on, speed cap {speed_cap:.2f}")
