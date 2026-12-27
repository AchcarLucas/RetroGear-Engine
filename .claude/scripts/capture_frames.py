"""
    Headless capture driver for RetroGear-Engine.

    Runs the real engine without a window (SDL dummy driver), injects keyboard
    events from an input script, steps the simulation at a fixed 1/60 s and saves
    size-capped contact sheets of the internal 256x224 canvas, plus one line of
    engine.debug_state() per capture.

    Usage (from anywhere, with the project venv):
        python3 .claude/scripts/capture_frames.py <script.txt> --out <folder>
        python3 .claude/scripts/capture_frames.py .claude/scripts/capture_scripts --out <folder>
        python3 .claude/scripts/capture_frames.py --inline "hold accelerate; wait 3; capture a" --out <folder>
        python3 .claude/scripts/capture_frames.py <record_file.txt> --out <folder>     (replay an F11 recording)
        python3 .claude/scripts/capture_frames.py --track <id | file.json> --tour --out <folder>

    Options:
        --track <track>    track to run: an id from tracks/ or a path to a .json file (default green_hills)
        --tour             capture the start of every segment of the track (script 'tour', labels seg01, seg02...)
        --keep-frames      also save every capture as its own PNG (frames/<script>/)
        --baseline <dir>   compare with an earlier --out folder (share of changed pixels)
        --sound            also save what the game would play as <script>.wav: runs in real time, one script
                           at a time
        --verbose          show the engine's info log (also lists unknown keys ignored in a track file)

    It does not read .env: it sets its own window, render size, track and DEBUG_MODE=true.
    --out must be outside the repository.

    Input script: one command per line, '#' starts a comment, time is simulated.
        hold <action> / release <action>       key down / key up
        tap <action> [frames]                  press, wait (default 3 frames), release
        wait <seconds> / wait_frames <n>       advance the simulation
        wait_until <var><op><number> [timeout=<s>]   advance until true (default timeout 30 s)
        set <var>=<number>                     teleport/prepare (z, camera_z, x, speed, fuel, nitro, lap),
                                               or the field: traffic=<n> keeps n of the 18 bots (0: only the rival),
                                               rival_gap=<slices> puts the rival ahead (negative: behind) in the
                                               player's lane at its speed, autopilot=<cap> lets an AI driver take
                                               the player's car (0: keys again), autopilot_2 the second player's,
                                               or the race choices, which rebuild the race: players=1|2,
                                               car / car_2=<1..4>, gearbox / gearbox_2=0|1 (1: manual),
                                               or a cup: cup=<1..n> opens its tracks, cup_race=<1..4> puts it
                                               before that race (the earlier ones won by the player),
                                               cup_points=<n> changes player 1's points so far,
                                               or screen=<0..11> (title, players, car, cup, race, results, ending,
                                               cup tracks, standings, winner, all cups, options)
        capture <label> [crop=x,y,w,h] [zoom=N]
        expect <var><op><number>
    Actions: accelerate, brake, left, right, nitro, restart, gear_down, gear_up, the second player's
    p2_<action>, menu_up / down / left / right / confirm / back, plus record (F11) and snapshot (F12).
    The race opens directly (START_SCREEN=race): ENTER restarts it, until 'set screen=' opens the menus.
    Operators: >= <= == != > <. Variables: the keys of engine.debug_state().

    Exit code: 0 = ok, 1 = a failed expect or a timeout, 2 = script error, track error or refused --out.
"""
import argparse
import json
import os
import re
import sys
import time
import wave

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

WINDOW_SIZE = (768, 672)
RENDER_SIZE = (256, 224)
FPS = 60

SIM_LIMIT_SECONDS = 600
DEFAULT_TIMEOUT = 30.0
DEFAULT_TAP_FRAMES = 3
MAX_CAPTURES_PER_SHEET = 8

DEBUG_ACTIONS = ('record', 'snapshot')

DEFAULT_TRACK = "green_hills"
# --tour waits out the countdown and the GO sign before its first capture
TOUR_WAIT = 4.5

EXPRESSION = re.compile(r"^([a-z_][a-z0-9_]*)\s*(>=|<=|==|!=|>|<)\s*(-?\d+(?:\.\d+)?)$")
ASSIGNMENT = re.compile(r"^([a-z_][a-z0-9_]*)\s*=\s*(-?\d+(?:\.\d+)?)$")
LABEL = re.compile(r"^[A-Za-z0-9_\-]+$")

OPERATORS = {
    '>=': lambda a, b: a >= b,
    '<=': lambda a, b: a <= b,
    '==': lambda a, b: a == b,
    '!=': lambda a, b: a != b,
    '>': lambda a, b: a > b,
    '<': lambda a, b: a < b,
}


class ScriptError(Exception):
    def __init__(self, line_number, message):
        super().__init__(f"line {line_number}: {message}")


class ScriptFailed(Exception):
    pass


def parse_args():
    parser = argparse.ArgumentParser(description="RetroGear headless capture driver")
    parser.add_argument("inputs", nargs="*", help="input script files or folders of *.txt scripts")
    parser.add_argument("--inline", help="script text with ';' between commands")
    parser.add_argument("--out", required=True, help="output folder (outside the repository)")
    parser.add_argument("--track", default=DEFAULT_TRACK, help="track id from tracks/ or path to a .json file")
    parser.add_argument("--tour", action="store_true", help="capture the start of every segment of the track")
    parser.add_argument("--keep-frames", action="store_true", help="also save each capture as a PNG")
    parser.add_argument("--baseline", help="earlier --out folder to compare with")
    parser.add_argument("--sound", action="store_true", help="save the sound of one script (real time)")
    parser.add_argument("--verbose", action="store_true", help="show the engine's info log")
    return parser.parse_args()


def is_inside_repo(path) -> bool:
    resolved = Path(path).resolve()
    return resolved == REPO_ROOT or REPO_ROOT in resolved.parents


def collect_scripts(args) -> list:
    """
        (name, text) for every script, in order.
    """
    scripts = []
    if args.tour:
        # the text is built from the track once the engine has loaded it
        scripts.append(("tour", None))
    if args.inline:
        scripts.append(("inline", args.inline.replace(";", "\n")))

    for item in args.inputs:
        path = Path(item)
        if path.is_dir():
            for file in sorted(path.glob("*.txt")):
                scripts.append((file.stem, file.read_text()))
        elif path.is_file():
            scripts.append((path.stem, path.read_text()))
        else:
            print(f"ERROR: not found: {item}")
            sys.exit(2)

    return scripts


def setup_environment(out_dir: Path, verbose: bool, track: str, sound_file: Path = None):
    """
        Environment for EnvManager and SDL, set before anything from src is imported.
    """
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    if sound_file is not None:
        # SDL writes the samples to a file, at the pace of a real device
        os.environ["SDL_AUDIODRIVER"] = "disk"
        os.environ["SDL_DISKAUDIOFILE"] = str(sound_file)
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

    logging_config = out_dir / "logging_capture.json"
    logging_config.write_text(json.dumps({
        "logger": {
            "level": "info" if verbose else "warning",
            "format": "<level>{level}</level>: {message}"
        }
    }))

    os.environ.update({
        "CAPTION": "RetroGear - capture",
        "DEBUG_MODE": "true",
        "LOGGEING_CONFIG_JSON": str(logging_config),
        "SCREEN_WIDTH": str(WINDOW_SIZE[0]),
        "SCREEN_HEIGHT": str(WINDOW_SIZE[1]),
        "RENDER_WIDTH": str(RENDER_SIZE[0]),
        "RENDER_HEIGHT": str(RENDER_SIZE[1]),
        "FPS": str(FPS),
        "CAPTURE_DIR": str(out_dir / "captures"),
        "TRACK": track,
        "START_SCREEN": "race",
    })


def boot():
    """
        Same registration order as src/main.py, then the engine module.
    """
    sys.path.insert(0, str(REPO_ROOT))

    from src.manager.locator_manager import LocatorManager
    from src.manager.logging_manager import LoggingManager
    from src.manager.env_manager import EnvManager

    env = EnvManager()
    logging = LoggingManager().make_logger(env.LOGGEING_CONFIG_JSON)

    locator = LocatorManager()
    locator.add_locator('env', env)
    locator.add_locator('logging', logging)

    from src.manager.asset_manager import AssetManager
    locator.add_locator('assets', AssetManager())

    from src.manager.sound_manager import SoundManager
    locator.add_locator('sounds', SoundManager())

    from src.retrogear.engine.retrogear_engine import RetroGearEngine
    return env, RetroGearEngine


def script_actions(settings, engine_class) -> list:
    """
        Every action a script may press: both players' keys, the menus' and the debug ones.
    """
    second_player = [f"{engine_class.SECOND_PLAYER}{action}" for action in settings.KEY_ACTIONS_P2]
    return [*settings.KEY_ACTIONS, *settings.KEY_ACTIONS_MENU, *DEBUG_ACTIONS, *second_player]


# -------------------------
# parsing
# -------------------------

def parse_expression(text: str, line_number: int, variables) -> tuple:
    match = EXPRESSION.match(text.strip())
    if match is None:
        raise ScriptError(line_number, f"bad condition '{text}' (expected <var><op><number>)")
    name, operator, value = match.groups()
    if name not in variables:
        raise ScriptError(line_number, f"unknown variable '{name}' (known: {', '.join(sorted(variables))})")
    return name, operator, float(value)


def parse_script(text: str, actions, variables, settable) -> list:
    """
        List of (line number, command, arguments). Raises ScriptError.
    """
    commands = []
    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue

        tokens = line.split()
        command, rest = tokens[0], tokens[1:]

        if command in ('hold', 'release', 'tap'):
            if len(rest) == 0 or rest[0] not in actions:
                raise ScriptError(line_number, f"unknown action in '{line}' (known: {', '.join(actions)})")
            frames = DEFAULT_TAP_FRAMES
            if command == 'tap' and len(rest) > 1:
                if not rest[1].isdigit():
                    raise ScriptError(line_number, f"bad frame count in '{line}'")
                frames = int(rest[1])
            commands.append((line_number, command, {'action': rest[0], 'frames': frames}))

        elif command == 'wait':
            if len(rest) != 1 or not re.match(r"^\d+(\.\d+)?$", rest[0]):
                raise ScriptError(line_number, f"bad wait '{line}' (expected seconds)")
            commands.append((line_number, 'wait_frames', {'frames': int(round(float(rest[0]) * FPS))}))

        elif command == 'wait_frames':
            if len(rest) != 1 or not rest[0].isdigit():
                raise ScriptError(line_number, f"bad wait_frames '{line}'")
            commands.append((line_number, 'wait_frames', {'frames': int(rest[0])}))

        elif command == 'wait_until':
            timeout = DEFAULT_TIMEOUT
            condition = []
            for token in rest:
                if token.startswith("timeout="):
                    value = token.split("=", 1)[1]
                    if not re.match(r"^\d+(\.\d+)?$", value):
                        raise ScriptError(line_number, f"bad timeout in '{line}'")
                    timeout = float(value)
                else:
                    condition.append(token)
            expression = parse_expression(" ".join(condition), line_number, variables)
            commands.append((line_number, 'wait_until', {'expression': expression, 'timeout': timeout}))

        elif command == 'expect':
            expression = parse_expression(" ".join(rest), line_number, variables)
            commands.append((line_number, 'expect', {'expression': expression}))

        elif command == 'set':
            match = ASSIGNMENT.match(" ".join(rest))
            if match is None:
                raise ScriptError(line_number, f"bad set '{line}' (expected <var>=<number>)")
            name, value = match.groups()
            if name not in settable:
                raise ScriptError(line_number, f"'{name}' cannot be set (settable: {', '.join(settable)})")
            commands.append((line_number, 'set', {'name': name, 'value': float(value)}))

        elif command == 'capture':
            if len(rest) == 0 or not LABEL.match(rest[0]):
                raise ScriptError(line_number, f"capture needs a label of letters, digits, '_' or '-': '{line}'")
            crop = None
            zoom = 1
            for token in rest[1:]:
                if token.startswith("crop="):
                    parts = token.split("=", 1)[1].split(",")
                    if len(parts) != 4 or not all(part.isdigit() for part in parts):
                        raise ScriptError(line_number, f"bad crop in '{line}' (expected crop=x,y,w,h)")
                    crop = tuple(int(part) for part in parts)
                elif token.startswith("zoom="):
                    value = token.split("=", 1)[1]
                    if not value.isdigit() or int(value) < 1:
                        raise ScriptError(line_number, f"bad zoom in '{line}'")
                    zoom = int(value)
                else:
                    raise ScriptError(line_number, f"unknown capture option '{token}'")
            commands.append((line_number, 'capture', {'label': rest[0], 'crop': crop, 'zoom': zoom}))

        else:
            raise ScriptError(line_number, f"unknown command '{command}'")

    return commands


def broken_json_file(track: str, track_library) -> str:
    """
        Which file failed to parse: the prop catalog or the track itself.
    """
    paths = (track_library.TRACKS_DIR / track_library.CATALOG_FILE, track_library.track_path(track))
    for path in paths:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            return str(path)
    return track


def tour_script(engine, track_library) -> str:
    """
        Script for --tour: wait out the countdown, then one capture at the start of each segment.
    """
    lines = [f"wait {TOUR_WAIT}"]
    for number, (start, _) in enumerate(track_library.segment_starts(engine.racing_track), start=1):
        lines.append(f"set camera_z={start}")
        lines.append(f"capture seg{number:02d}")
    return "\n".join(lines)


# -------------------------
# running
# -------------------------

class ScriptRunner():
    def __init__(self, name, engine, pygame, settings, capture_tools, real_time=False):
        self.name = name
        self.engine = engine
        self.pygame = pygame
        self.settings = settings
        self.capture_tools = capture_tools

        self.frames = []
        self.state_lines = []
        self.held = []
        self.steps = 0
        self.failed = False
        # with sound: the real moment of step 0
        self.real_time = real_time
        self.started = None

    def state_text(self, state=None) -> str:
        state = state or self.engine.debug_state()
        names = ('countdown', 'racing', 'finished', 'out_of_fuel')
        text = " ".join(f"{key}={value}" for key, value in state.items())
        return f"{text} ({names[state['state']]})"

    def advance(self, frames: int):
        limit = SIM_LIMIT_SECONDS * FPS
        for _ in range(frames):
            if self.steps >= limit:
                raise ScriptFailed(f"simulation limit of {SIM_LIMIT_SECONDS}s reached")
            self.engine.step(self.settings.FIXED_STEP)
            self.steps += 1
            if self.real_time:
                self.play_sound()

    def play_sound(self):
        """
            The sound of this step, then a wait until its real moment.
        """
        self.engine.sound_render.update(self.settings.FIXED_STEP)
        if self.started is None:
            self.started = time.monotonic() - self.steps / FPS
        time.sleep(max(0.0, self.started + self.steps / FPS - time.monotonic()))

    def key_of(self, action: str) -> int:
        if action == 'record':
            return self.settings.KEY_RECORD
        if action == 'snapshot':
            return self.settings.KEY_CAPTURE
        return self.engine.key_for(action)

    def post_key(self, action: str, down: bool):
        pygame = self.pygame
        event_type = pygame.KEYDOWN if down else pygame.KEYUP
        was_recording = self.engine.input_recorder.active

        self.engine.event(pygame.event.Event(event_type, key=self.key_of(action), mod=0, unicode="", scancode=0))

        if down and action == 'snapshot':
            # the game saves F12 captures when it renders
            self.engine.render()
            print(f"  [{self.name}] F12 saved: {self.engine.last_capture_path}")

        if down and action == 'record':
            if was_recording and not self.engine.input_recorder.active:
                print(f"  [{self.name}] recording saved: {self.engine.input_recorder.last_path}")
                print(f"  [{self.name}] state at stop: {self.state_text()}")
            elif not was_recording:
                print(f"  [{self.name}] recording started (race restarted)")

        if action in DEBUG_ACTIONS:
            return
        if down and action not in self.held:
            self.held.append(action)
        if not down and action in self.held:
            self.held.remove(action)

    def check(self, expression) -> tuple:
        name, operator, value = expression
        current = self.engine.debug_state()[name]
        return OPERATORS[operator](current, value), current

    def run_command(self, line_number, command, arguments):
        if command == 'hold':
            self.post_key(arguments['action'], True)
        elif command == 'release':
            self.post_key(arguments['action'], False)
        elif command == 'tap':
            self.post_key(arguments['action'], True)
            self.advance(arguments['frames'])
            self.post_key(arguments['action'], False)
        elif command == 'wait_frames':
            self.advance(arguments['frames'])
        elif command == 'wait_until':
            self.wait_until(line_number, arguments)
        elif command == 'set':
            if not self.engine.debug_set(arguments['name'], arguments['value']):
                raise ScriptFailed(f"line {line_number}: set {arguments['name']} refused (DEBUG_MODE off?)")
        elif command == 'expect':
            name, operator, value = arguments['expression']
            ok, current = self.check(arguments['expression'])
            verdict = "PASS" if ok else "FAIL"
            print(f"  [{self.name}] line {line_number}: expect {name}{operator}{value:g} -> {verdict} ({name}={current})")
            if not ok:
                self.failed = True
        elif command == 'capture':
            self.capture(arguments)

    def wait_until(self, line_number, arguments):
        name, operator, value = arguments['expression']
        frames = int(round(arguments['timeout'] * FPS))
        for _ in range(frames + 1):
            ok, current = self.check(arguments['expression'])
            if ok:
                return
            self.advance(1)
        raise ScriptFailed(
            f"line {line_number}: wait_until {name}{operator}{value:g} timed out after {arguments['timeout']:g}s "
            f"({name}={current})"
        )

    def capture(self, arguments):
        self.engine.render_canvas()
        frame = self.engine.canvas.copy()
        zoomed = arguments['crop'] is not None or arguments['zoom'] > 1
        if zoomed:
            rect = arguments['crop'] or (0, 0, frame.get_width(), frame.get_height())
            frame = self.capture_tools.crop_zoom(frame, self.pygame.Rect(rect), arguments['zoom'])

        label = arguments['label']
        line = f"{len(self.frames) + 1:02d} {label}: {self.state_text()}"
        self.frames.append((label, frame, zoomed))
        self.state_lines.append(line)
        print(f"  [{self.name}] capture {line}")

    def run(self, commands) -> int:
        code = 0
        try:
            for line_number, command, arguments in commands:
                self.run_command(line_number, command, arguments)
        except ScriptFailed as failure:
            print(f"  [{self.name}] FAIL: {failure}")
            print(f"  [{self.name}] last state: {self.state_text()}")
            code = 1

        # keys still held are released
        if len(self.held) > 0:
            print(f"  [{self.name}] released at the end: {', '.join(self.held)}")
        for action in list(self.held):
            self.post_key(action, False)
        still_held = [action for human_input in self.engine.inputs for action in human_input.held_actions()]
        if len(still_held) > 0:
            print(f"  [{self.name}] WARNING: still held: {still_held}")

        if self.failed:
            code = 1
        return code


def save_outputs(runner, out_dir: Path, keep_frames: bool, capture_tools) -> list:
    """
        Contact sheets (full frames and zoomed crops apart), state lines, optional frames.
    """
    written = []
    groups = (
        ("sheet", [(label, frame) for label, frame, zoomed in runner.frames if not zoomed]),
        ("zoom", [(label, frame) for label, frame, zoomed in runner.frames if zoomed]),
    )

    for kind, frames in groups:
        if len(frames) == 0:
            continue
        sheets = []
        for start in range(0, len(frames), MAX_CAPTURES_PER_SHEET):
            sheets.extend(capture_tools.contact_sheets(frames[start:start + MAX_CAPTURES_PER_SHEET]))
        for index, sheet in enumerate(sheets, start=1):
            path = capture_tools.save_surface(sheet, out_dir, f"{runner.name}_{kind}_{index}.png")
            if path is not None:
                written.append(Path(path))
                print(f"  [{runner.name}] {Path(path).name} {sheet.get_width()}x{sheet.get_height()}")

    (out_dir / f"{runner.name}_state.txt").write_text("\n".join(runner.state_lines) + "\n")

    if keep_frames:
        frames_dir = out_dir / "frames" / runner.name
        for index, (label, frame, _) in enumerate(runner.frames, start=1):
            capture_tools.save_surface(frame, frames_dir, f"{index:02d}_{label}.png")

    return written


def save_sound(raw_file: Path, path: Path, sound_manager):
    """
        The raw samples of SDL's disk driver as a .wav.
    """
    with wave.open(str(path), 'wb') as file:
        file.setnchannels(sound_manager.CHANNELS)
        file.setsampwidth(abs(sound_manager.SAMPLE_BITS) // 8)
        file.setframerate(sound_manager.RATE)
        file.writeframes(raw_file.read_bytes())
    raw_file.unlink()
    print(f"  sound: {path}")


def compare_baseline(runner, written, out_dir: Path, baseline: Path, pygame, capture_tools):
    frames_dir = out_dir / "frames" / runner.name
    base_frames_dir = baseline / "frames" / runner.name

    if frames_dir.is_dir() and base_frames_dir.is_dir():
        for path in sorted(frames_dir.glob("*.png")):
            base_path = base_frames_dir / path.name
            if not base_path.is_file():
                print(f"  [{runner.name}] baseline {path.name}: new")
                continue
            ratio = capture_tools.diff_ratio(pygame.image.load(str(path)), pygame.image.load(str(base_path)))
            print(f"  [{runner.name}] baseline {path.name}: {ratio * 100:.2f}% changed")
        return

    for path in written:
        base_path = baseline / path.name
        if not base_path.is_file():
            print(f"  [{runner.name}] baseline {path.name}: new")
            continue
        ratio = capture_tools.diff_ratio(pygame.image.load(str(path)), pygame.image.load(str(base_path)))
        print(f"  [{runner.name}] baseline {path.name}: {ratio * 100:.2f}% changed")


def main():
    args = parse_args()

    out_dir = Path(args.out).resolve()
    if is_inside_repo(out_dir):
        print(f"ERROR: --out must be outside the repository: {out_dir}")
        return 2

    scripts = collect_scripts(args)
    if len(scripts) == 0:
        print("ERROR: no script given (files, a folder or --inline)")
        return 2

    if args.sound and len(scripts) != 1:
        print("ERROR: --sound takes one script at a time")
        return 2

    out_dir.mkdir(parents=True, exist_ok=True)
    sound_file = out_dir / "sound.raw" if args.sound else None
    setup_environment(out_dir, args.verbose, args.track, sound_file)
    env, RetroGearEngine = boot()

    import pygame
    from src.retrogear.racing.settings_racing import SettingsRacing
    from src.retrogear.racing.track_library_racing import TrackLibraryRacing
    from src.retrogear.utils.capture_tools import CaptureTools
    from src.manager.sound_manager import SoundManager

    actions = script_actions(SettingsRacing, RetroGearEngine)
    exit_code = 0

    if args.track != DEFAULT_TRACK:
        print(f"track: {args.track}")

    for name, text in scripts:
        print(f"== {name}")
        try:
            engine = RetroGearEngine(env.CAPTION, env.SCREEN_WIDTH, env.SCREEN_HEIGHT, env.FPS)
        except json.JSONDecodeError as error:
            print(f"TRACK ERROR: broken JSON in {broken_json_file(args.track, TrackLibraryRacing)}: {error}")
            return 2
        except ValueError as error:
            # a track file with problems: the message names the file and each problem
            print(f"TRACK ERROR: {error}")
            return 2
        variables = engine.debug_state().keys()

        if text is None:
            text = tour_script(engine, TrackLibraryRacing)

        try:
            commands = parse_script(text, actions, variables, RetroGearEngine.DEBUG_SET_KEYS)
        except ScriptError as error:
            print(f"  [{name}] SCRIPT ERROR: {error}")
            exit_code = max(exit_code, 2)
            continue

        runner = ScriptRunner(name, engine, pygame, SettingsRacing, CaptureTools, real_time=args.sound)
        code = runner.run(commands)
        written = save_outputs(runner, out_dir, args.keep_frames, CaptureTools)

        if args.baseline:
            compare_baseline(runner, written, out_dir, Path(args.baseline).resolve(), pygame, CaptureTools)

        print(f"  [{name}] final: {runner.state_text()}")
        print(f"  [{name}] {'OK' if code == 0 else 'FAILED'} ({runner.steps} steps, {runner.steps / FPS:.2f}s simulated)")
        exit_code = max(exit_code, code)

        if args.sound:
            pygame.mixer.quit()
            save_sound(sound_file, out_dir / f"{name}.wav", SoundManager)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
