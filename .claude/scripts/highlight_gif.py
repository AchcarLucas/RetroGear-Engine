"""
    Finds the best moments of a race and saves them as GIF (or MP4), without a window.

    The race is simulated twice, and replays exactly: the first pass only scores
    every step (overtakes, traffic ahead, nitro, rival close, curves, speed), the
    second one renders just the best windows and pipes them to ffmpeg.

    Usage (with the project venv; needs ffmpeg in the PATH):
        python3 .claude/scripts/highlight_gif.py                          AI at the player's wheel
        python3 .claude/scripts/highlight_gif.py <record_file.txt>        your own race, recorded with F11

    Options:
        --moments <n>      how many separate moments to save, best first (default 1)
        --seconds <s>      length of each one (default 8)
        --start <s>        skip the search: take this moment, in simulated seconds
        --format <f>       gif, mp4 (60 fps, to edit or convert elsewhere) or both (default gif)
        --sound            put the sound of the game in the mp4 (plays each moment once more, in real time)
        --fps <n>          GIF frame rate: 10, 20 or 30 (default 20)
        --scale <n>        integer upscale of the 256x224 canvas (default 2)
        --track <track>    track id or .json file (default green_hills)
        --out <folder>     outside the repository (default: retrogear_captures in the system temp folder)

    Exit code: 0 = ok, 1 = the race failed or ffmpeg failed, 2 = bad arguments, script or track.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import threading

from pathlib import Path

import capture_frames as driver

FPS = driver.FPS

AUTOPILOT_SCRIPT = "set autopilot=1\nwait_until state>=2 timeout=590"

STATE_RACING = 1

# points per event
OVERTAKE_POINTS = 3.0
LOST_PLACE_POINTS = -1.0
HIT_POINTS = -4.0
# an event counts only this far from both ends of the window, so it is never cut
EVENT_MARGIN = 1.0

# points per second
NITRO_POINTS = 1.5
CAR_AHEAD_POINTS = 0.5
MAX_CARS_AHEAD = 4
RIVAL_NEAR_POINTS = 0.7
CURVE_POINTS = 0.5
SPEED_POINTS = 1.0
OFFROAD_POINTS = -3.0


class RenderDone(Exception):
    pass


class HighlightRunner(driver.ScriptRunner):
    """
        ScriptRunner that calls on_step(engine, step) after every simulation step.
    """
    def __init__(self, *args, on_step):
        super().__init__(*args)
        self.on_step = on_step

    def advance(self, frames: int):
        for _ in range(frames):
            super().advance(1)
            self.on_step(self.engine, self.steps)

    def capture(self, arguments):
        # captures of a recording are not needed here
        pass


class MomentScorer():
    """
        Scores every step: 'events' (overtakes, hits) and 'mood' (what is on screen).
    """
    def __init__(self, settings):
        self.settings = settings
        self.events = [0.0]
        self.mood = [0.0]
        self.racing = [False]
        self.states = [None]

    def on_step(self, engine, step):
        state = engine.debug_state()
        previous = self.states[-1]
        racing = state['state'] == STATE_RACING

        events = 0.0
        mood = 0.0
        if racing and previous is not None:
            gained = previous['position'] - state['position']
            events += gained * OVERTAKE_POINTS if gained > 0 else -gained * LOST_PLACE_POINTS
            events += max(0, state['hits'] - previous['hits']) * HIT_POINTS
            mood = self.mood_of(engine, state) / FPS

        self.events.append(events)
        self.mood.append(mood)
        self.racing.append(racing)
        self.states.append(state)

    def mood_of(self, engine, state) -> float:
        field = engine.field_racing
        player = engine.player_racer
        reach = self.settings.TRAFFIC_LOOKAHEAD
        progress = field.progress(player)
        ahead = sum(1 for racer in field.racers if racer is not player and 0.0 < field.progress(racer) - progress < reach)

        points = SPEED_POINTS * state['speed'] / self.settings.MAX_SPEED
        points += CAR_AHEAD_POINTS * min(MAX_CARS_AHEAD, ahead)
        points += NITRO_POINTS * state['nitro_active']
        points += RIVAL_NEAR_POINTS * (abs(state['rival_gap']) < reach)
        points += CURVE_POINTS * min(1.0, abs(state['curve']))
        points += OFFROAD_POINTS * state['offroad']
        return points

    def best_windows(self, length: int, count: int) -> list:
        """
            (score, first step) of the best windows that do not overlap, best first.
        """
        events = self.running_sum(self.events)
        mood = self.running_sum(self.mood)
        racing = self.running_sum(self.racing)
        margin = min(int(EVENT_MARGIN * FPS), length // 4)

        windows = []
        for start in range(1, len(self.states) - length + 1):
            end = start + length
            if racing[end] - racing[start] < length:
                continue
            score = mood[end] - mood[start] + events[end - margin] - events[start + margin]
            windows.append((score, start))

        chosen = []
        for score, start in sorted(windows, key=lambda window: (-window[0], window[1])):
            if all(abs(start - other) >= length for _, other in chosen):
                chosen.append((score, start))
                if len(chosen) == count:
                    break
        return chosen

    @staticmethod
    def running_sum(values) -> list:
        total = [0.0]
        for value in values:
            total.append(total[-1] + value)
        return total

    def describe(self, start: int, length: int) -> str:
        first, last = self.states[start], self.states[start + length - 1]
        nitro = any(state['nitro_active'] for state in self.states[start:start + length])
        return (
            f"{start / FPS:.1f}s to {(start + length) / FPS:.1f}s, lap {first['lap']}, "
            f"position {first['position']} -> {last['position']}, nitro {'yes' if nitro else 'no'}"
        )


def parse_args():
    parser = argparse.ArgumentParser(description="RetroGear highlight GIF maker")
    parser.add_argument("recording", nargs="?", help="F11 recording or input script (default: the AI drives)")
    parser.add_argument("--moments", type=int, default=1)
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--start", type=float)
    parser.add_argument("--format", choices=("gif", "mp4", "both"), default="gif")
    parser.add_argument("--sound", action="store_true")
    parser.add_argument("--fps", type=int, choices=(10, 20, 30), default=20)
    parser.add_argument("--scale", type=int, default=2)
    parser.add_argument("--track", default=driver.DEFAULT_TRACK)
    parser.add_argument("--out", default=str(Path(tempfile.gettempdir()) / "retrogear_captures"))
    args = parser.parse_args()

    if args.moments < 1 or args.seconds < 1 or args.scale < 1 or (args.start is not None and args.start < 0):
        parser.error("--moments, --seconds and --scale must be at least 1, and --start 0 or more")
    if args.sound and args.format == "gif":
        parser.error("--sound needs --format mp4 or both")
    if args.recording and not Path(args.recording).is_file():
        parser.error(f"not found: {args.recording}")
    if driver.is_inside_repo(args.out):
        parser.error("--out must be outside the repository")
    if shutil.which("ffmpeg") is None:
        parser.error("ffmpeg not found in the PATH")
    return args


def encode(frames: list, size: tuple, kind: str, args, path: Path, sound: tuple = None) -> bool:
    """
        Raw RGB frames (60 fps) to one file, with the sound (samples, rate, channels) in an mp4.
        Uses pipes on both ends: a snap ffmpeg cannot open /tmp.
    """
    upscale = f"scale=iw*{args.scale}:ih*{args.scale}:flags=neighbor"
    if kind == "gif":
        frames = frames[::FPS // args.fps]
        rate = args.fps
        # flat pixel art: one palette for the clip, no dithering
        output = [
            "-filter_complex", f"{upscale},split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
            "-loop", "0", "-f", "gif"
        ]
    else:
        rate = FPS
        output = [
            "-vf", upscale, "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p",
            "-movflags", "frag_keyframe+empty_moov", "-f", "mp4"
        ]

    # the sound goes through a second pipe, fed while ffmpeg reads the frames
    sound_input, pipes, feeder = [], (), None
    if sound is not None and kind == "mp4":
        samples, sound_rate, channels = sound
        reader, writer = os.pipe()
        pipes = (reader,)
        sound_input = ["-f", "s16le", "-ar", str(sound_rate), "-ac", str(channels), "-i", f"pipe:{reader}"]
        # the recording runs a hair slower than the game: stretched to the length of the video
        tempo = len(samples) / (sound_rate * channels * 2) / (len(frames) / FPS)
        output = [*output[:2], "-af", f"atempo={tempo:.5f}", "-c:a", "aac", "-b:a", "192k", *output[2:]]
        feeder = threading.Thread(target=feed, args=(writer, samples), daemon=True)
        feeder.start()

    command = [
        "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{size[0]}x{size[1]}", "-r", str(rate), "-i", "pipe:0", *sound_input, *output, "pipe:1"
    ]
    result = subprocess.run(command, input=b"".join(frames), capture_output=True, pass_fds=pipes)
    if feeder is not None:
        os.close(pipes[0])
        feeder.join()
    if result.returncode != 0 or len(result.stdout) == 0:
        print(f"ERROR: ffmpeg failed: {result.stderr.decode(errors='replace').strip()}")
        return False

    path.write_bytes(result.stdout)
    print(f"  saved {path} ({len(result.stdout) / 1e6:.1f} MB)")
    return True


def feed(writer: int, samples: bytes):
    with open(writer, "wb") as pipe:
        try:
            pipe.write(samples)
        except BrokenPipeError:
            # ffmpeg stopped early: its own error is shown
            pass


def main():
    args = parse_args()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    sound_file = out_dir / "sound.raw" if args.sound else None
    driver.setup_environment(out_dir, False, args.track, sound_file)
    env, RetroGearEngine = driver.boot()

    import pygame
    from src.retrogear.racing.settings_racing import SettingsRacing
    from src.retrogear.utils.capture_tools import CaptureTools
    from src.manager.sound_manager import SoundManager

    name = Path(args.recording).stem if args.recording else "autopilot"
    text = Path(args.recording).read_text() if args.recording else AUTOPILOT_SCRIPT

    def play(on_step) -> int:
        engine = RetroGearEngine(env.CAPTION, env.SCREEN_WIDTH, env.SCREEN_HEIGHT, env.FPS)
        actions = driver.script_actions(SettingsRacing, RetroGearEngine)
        commands = driver.parse_script(text, actions, engine.debug_state().keys(), RetroGearEngine.DEBUG_SET_KEYS)
        runner = HighlightRunner(name, engine, pygame, SettingsRacing, CaptureTools, on_step=on_step)
        runners[:] = [runner]
        return runner.run(commands)

    # the runner of this pass
    runners = []

    # first pass: score the race
    scorer = MomentScorer(SettingsRacing)
    try:
        code = play(scorer.on_step)
    except (driver.ScriptError, ValueError) as error:
        print(f"ERROR: {error}")
        return 2
    if code != 0:
        print("WARNING: the script reported a failure, using the race up to there")

    length = int(round(args.seconds * FPS))
    if args.start is not None:
        start = max(1, int(round(args.start * FPS)))
        windows = [(0.0, start)] if start + length <= len(scorer.states) else []
    else:
        windows = scorer.best_windows(length, args.moments)
    if len(windows) == 0:
        print(f"ERROR: no {args.seconds:g}s moment found in {len(scorer.states) / FPS:.1f}s of race")
        return 1

    # second pass: render only the chosen windows
    clips = {start: [] for _, start in windows}
    last_step = max(clips) + length - 1

    def on_step(engine, step):
        for start, frames in clips.items():
            if start <= step < start + length:
                engine.render_canvas()
                frames.append(pygame.image.tobytes(engine.canvas, "RGB"))
        if step >= last_step:
            raise RenderDone()

    try:
        play(on_step)
    except RenderDone:
        pass

    def record(start: int) -> tuple:
        """
            Plays the race again: fast up to the moment, then in real time with its sound.
        """
        places = []

        def on_step(engine, step):
            if step == start - 1:
                engine.sound_racing.events.clear()
                places.append(sound_file.stat().st_size)
                runners[0].real_time = True
            if step == start + length - 1:
                raise RenderDone()

        try:
            play(on_step)
        except RenderDone:
            pass
        pygame.mixer.quit()
        frame_bytes = SoundManager.CHANNELS * abs(SoundManager.SAMPLE_BITS) // 8
        first = places[0] // frame_bytes * frame_bytes
        samples = sound_file.read_bytes()[first:]
        sound_file.unlink()
        return samples, SoundManager.RATE, SoundManager.CHANNELS

    ok = True
    kinds = ("gif", "mp4") if args.format == "both" else (args.format,)
    for number, (score, start) in enumerate(windows, start=1):
        print(f"moment {number}: {scorer.describe(start, length)}, score {score:.1f}")
        sound = record(start) if args.sound else None
        for kind in kinds:
            path = out_dir / f"highlight_{name}_{number}.{kind}"
            ok = encode(clips[start], driver.RENDER_SIZE, kind, args, path, sound) and ok

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
