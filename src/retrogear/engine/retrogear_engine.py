import pygame
import sys

from datetime import datetime

from src.retrogear.interface.engine_interface import IEngine

from src.retrogear.render.racing_render import RacingRender
from src.retrogear.render.car_render import CarRender
from src.retrogear.render.hud_render import HudRender

from src.retrogear.racing.track_racing import TrackRacing
from src.retrogear.racing.track_library_racing import TrackLibraryRacing
from src.retrogear.racing.player_racing import PlayerRacing
from src.retrogear.racing.race_racing import RaceRacing
from src.retrogear.racing.input_racing import InputRacing
from src.retrogear.racing.input_recorder_racing import InputRecorderRacing
from src.retrogear.racing.settings_racing import SettingsRacing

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
    DEBUG_SET_KEYS = ('z', 'camera_z', 'x', 'speed', 'fuel', 'nitro', 'lap')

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

        # input and debug tools
        self.input_racing = InputRacing()
        self.input_recorder = InputRecorderRacing()
        self.capture_requested = False
        self.last_capture_path = None

        # fixed step simulation
        self.step_accumulator = 0.0
        self.step_count = 0

    def setup_race(self):
        '''
            Load the track named in .env TRACK and start a race.
        '''
        self.racing_track: TrackRacing = TrackLibraryRacing.load(env.TRACK)
        self.restart_race()

    def restart_race(self):
        '''
            Fresh player, race and renderers on the same track (same state as a new engine).
        '''
        self.player_racing = PlayerRacing(self.racing_track)
        self.race_racing = RaceRacing(laps=self.racing_track.laps)

        self.racing_render = RacingRender(self.racing_track)
        self.car_render = CarRender(self.player_racing)
        self.hud_render = HudRender(
            racing_track=self.racing_track,
            player_racing=self.player_racing,
            race_racing=self.race_racing,
            input_recorder=self.input_recorder
        )

        self.input_racing.end_step()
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
        if(event.type == pygame.KEYDOWN):
            if(event.key == pygame.K_ESCAPE):
                self.running = False

        if env.DEBUG_MODE and event.type == pygame.KEYDOWN:
            if event.key == SettingsRacing.KEY_RECORD:
                self.toggle_recording()
                return
            if event.key == SettingsRacing.KEY_CAPTURE:
                self.capture_requested = True
                return

        for action, pressed in self.input_racing.event(event):
            self.input_recorder.log_key(action, pressed)

        self.racing_render.event(event)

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

    def step(self, delta_time):
        '''
            One fixed simulation step
        '''
        self.step_count += 1
        self.input_recorder.tick()

        if self.input_racing.consume('restart'):
            self.restart_race()

        race = self.race_racing
        player = self.player_racing
        controls = race.racing

        race.update(delta_time)

        crossings = player.update(
            delta_time,
            steer=self.input_racing.steer if controls else 0,
            accelerate=controls and self.input_racing.accelerate,
            brake=(controls and self.input_racing.brake) or race.state == RaceRacing.STATE_FINISHED,
            nitro=controls and self.input_racing.consume('nitro'),
            active=controls
        )

        for _ in range(crossings):
            race.cross_line()

        if player.fuel <= 0.0 and player.speed < SettingsRacing.OUT_OF_FUEL_SPEED:
            race.run_out_of_fuel()

        self.racing_render.backdrop_render.scroll(
            curve=player.segment.racing_curve_factor,
            distance=player.speed * delta_time
        )
        self.follow_camera()

        self.car_render.update(delta_time)
        self.hud_render.update(delta_time)

        self.input_racing.end_step()

    def follow_camera(self):
        '''
            Camera behind the car: same lane position, CAR_Z_OFFSET slices back
        '''
        player = self.player_racing
        length = self.racing_track.get_max_distance()

        camera_z = (player.z - SettingsRacing.CAR_Z_OFFSET) % length
        camera_offset = -player.x * SettingsRacing.ROAD_HALF_WIDTH_WORLD * player.segment.racing_width_factor

        self.racing_render.follow(camera_z=camera_z, camera_offset=camera_offset)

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
        self.racing_render.render(self.canvas)
        self.car_render.render(self.canvas)
        self.racing_render.render_near_props(self.canvas)
        self.hud_render.render(self.canvas)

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
            self.input_recorder.stop(env.CAPTURE_DIR)
            return

        self.restart_race()
        self.input_recorder.start(self.input_racing.held_actions())

    def debug_state(self) -> dict:
        '''
            Numbers for the capture driver and its input scripts
        '''
        player = self.player_racing
        race = self.race_racing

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
            'hits': player.hits,
            'curve': player.segment.racing_curve_factor,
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

        self.follow_camera()
        return True
