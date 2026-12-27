"""
    Checks the layout of a track without driving it, and draws its map for the user to approve.

    Usage (from anywhere, with the project venv):
        python3 .claude/skills/new-track/scripts/check_track.py <id | file.json> [...] [--map <folder>] [--gas <folder>]

    Options:
        --map <folder>     save <track>_map.png there: the outline, the start (yellow), the direction of the
                           lap, crests (blue), the pit (green) and crossings (red). Outside the repository
        --gas <folder>     save <track>_gas.txt there, a script for capture_frames.py: a whole race with the gas
                           held down and the 3 nitros, alone on the road and put back in the middle of it in
                           the curves. It measures the fuel of a person, who never lifts like the AI does.
                           Only for tracks without a pit. Outside the repository
        --clearance <px>   closest two stretches may come on the minimap (default 2)

    The file goes through the loader of the game, so every mistake it lists is listed here too. The outline
    is the one of the HUD minimap (HudRender.build_minimap_points), not a copy of its math.

    PROBLEM lines must be fixed. NOTE lines are the habits of the existing tracks: fix them or say why not.
    The times are at top speed and the fuel is with the gas held down; driving the track gives the real ones.

    Exit code: 0 = ok, 1 = a problem, 2 = a track the game refuses, or bad arguments.
"""
import argparse
import math
import sys
import tempfile

from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / ".claude" / "scripts"))

import capture_frames as driver

# longest name used so far; the cards of the cup screens were laid out for it
MAX_NAME = 13
# slices between two points of the outline that is checked, as the minimap samples it
SAMPLE = 5
# two points are parts of the road that come close, and not one curve, when the straight line between
# them is at most this share of the way along the lap
CLOSE_SHARE = 0.4
# share of a tank for a whole race without a pit
FUEL_RANGE = (0.45, 0.85)
# slices between two times the car is put back in the middle of a curve, and the fuel left to ask for
GAS_EVERY = 15
GAS_FUEL_LEFT = 0.1
# free slices from the end of the pit to the line
PIT_TO_LINE = 90
MAP_SIZE = 480
MAP_MARGIN = 40


def parse_args():
    parser = argparse.ArgumentParser(description="Check the layout of a track")
    parser.add_argument("tracks", nargs="+", help="track ids or paths to .json files")
    parser.add_argument("--map", help="folder for the map pictures (outside the repository)")
    parser.add_argument("--gas", help="folder for the full-throttle scripts (outside the repository)")
    parser.add_argument("--clearance", type=float, default=2.0)
    return parser.parse_args()


def crosses(a, b, c, d) -> bool:
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


def find_crossings(points: list) -> list:
    """
        Pairs of indexes of 'points' (a closed line) whose stretches cross.
    """
    count = len(points)
    found = []
    for i in range(count):
        for j in range(i + 2, count):
            if i == 0 and j == count - 1:
                continue
            if crosses(points[i], points[i + 1], points[j], points[(j + 1) % count]):
                found.append((i, j))
    return found


def find_clearance(points: list) -> tuple:
    """
        (distance, i, j) of the closest two parts of the road, or None when no two come close.
    """
    count = len(points)
    steps = [math.dist(points[i], points[(i + 1) % count]) for i in range(count)]
    lap = sum(steps)
    best = None
    for i in range(count):
        along = 0.0
        for j in range(i + 1, count):
            along += steps[j - 1]
            distance = math.dist(points[i], points[j])
            if distance <= CLOSE_SHARE * min(along, lap - along) and (best is None or distance < best[0]):
                best = (distance, i, j)
    return best


def draw_map(pygame, points: list, slices: list, crossings: list, pit, path: Path):
    """
        The outline at a readable size.
    """
    left, top = min(p[0] for p in points), min(p[1] for p in points)
    width, height = max(p[0] for p in points) - left, max(p[1] for p in points) - top
    scale = (MAP_SIZE - 2 * MAP_MARGIN) / max(width, height, 1e-6)
    size = (int(width * scale) + 2 * MAP_MARGIN, int(height * scale) + 2 * MAP_MARGIN)
    line = [(MAP_MARGIN + (x - left) * scale, MAP_MARGIN + (y - top) * scale) for x, y in points]

    surface = pygame.Surface(size)
    surface.fill((24, 28, 36))
    pygame.draw.lines(surface, (235, 235, 235), True, line, 5)
    for index, point in enumerate(line):
        z = index * SAMPLE
        in_pit = pit is not None and pit['at'] <= z < pit['at'] + pit['length']
        if in_pit or slices[z].racing_elevation_factor != 0:
            pygame.draw.circle(surface, (70, 210, 90) if in_pit else (90, 160, 255), point, 4)
    for i, _ in crossings:
        pygame.draw.circle(surface, (240, 50, 50), line[i], 10, 3)

    # the start, and an arrow a little ahead of it
    pygame.draw.circle(surface, (255, 210, 40), line[0], 8)
    ahead = min(12, len(line) - 2)
    (x, y), (next_x, next_y) = line[ahead], line[ahead + 1]
    angle = math.atan2(next_y - y, next_x - x)
    arrow = [(x + 13 * math.cos(angle + turn), y + 13 * math.sin(angle + turn)) for turn in (0.0, 2.5, -2.5)]
    pygame.draw.polygon(surface, (255, 210, 40), arrow)

    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(surface, str(path))


def write_gas_script(data: dict, laps: int, nitros: int, path: Path):
    """
        A race with the gas held down. The grid is behind the line, so it waits for the line first.
    """
    places = []
    start = 0
    for segment in data['segments']:
        if segment.get('curve', 0) != 0:
            places.extend(range(start + GAS_EVERY, start + segment['length'], GAS_EVERY))
        start += segment['length']

    lines = ["# a race with the gas held down and every nitro, alone and kept on the road",
             "set traffic=0", "set rival_gap=-1000", "wait_until state==1 timeout=5", "hold accelerate",
             "tap nitro", "wait_until z<100 timeout=20"]
    for lap in range(1, laps + 1):
        for z in places:
            lines += [f"wait_until z>={z} timeout=60", "set x=0"]
        if lap < laps:
            lines.append(f"wait_until lap=={lap + 1} timeout=60")
            if lap < nitros:
                lines.append("tap nitro")
    lines += ["wait_until state==2 timeout=60", f"expect fuel>{GAS_FUEL_LEFT}", "capture finish"]

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def check(name: str, args, game) -> bool:
    """
        Prints the report of one track. False when it has a problem.
    """
    settings = game.settings
    track = game.library.load(name)
    data = game.library.read_json(game.library.track_path(name))
    slices = track.get_list_racing_subsegments()
    segments = data['segments']
    problems, notes = [], []

    lap = len(slices)
    lap_time = lap / settings.MAX_SPEED
    race_time = lap_time * track.laps
    tanks = race_time * track.fuel_use * (settings.FUEL_IDLE_RATE + settings.FUEL_THROTTLE_RATE)
    pit = data.get('pit')
    print(f"== {track.name}: {lap} slices, {lap_time:.0f} s a lap, {track.laps} laps, {race_time:.0f} s a race, "
          f"{game.library.count_curves(segments)} curves, {tanks:.2f} tanks a race, pit: "
          f"{pit.get('side', 'right') if pit else 'no'}")

    # outline
    crossings = []
    if any(segment.racing_curve_factor != 0 for segment in slices):
        view = SimpleNamespace(racing_track=track, MINIMAP_AREA=game.hud.MINIMAP_AREA)
        points = game.hud.build_minimap_points(view)[::SAMPLE]
        crossings = find_crossings(points)
        closest = find_clearance(points)
        gap = "no two stretches come close"
        if closest is not None:
            gap = f"closest stretches {closest[0]:.1f} px (slices {closest[1] * SAMPLE} and {closest[2] * SAMPLE})"
        print(f"   outline: {len(crossings)} crossings, {gap}")
        for i, j in crossings:
            problems.append(f"the outline crosses itself: slice {i * SAMPLE} over slice {j * SAMPLE}")
        if len(crossings) == 0 and closest is not None and closest[0] < args.clearance:
            problems.append("two stretches almost touch on the minimap")
        if args.map:
            path = Path(args.map).resolve() / f"{Path(name).stem}_map.png"
            draw_map(game.pygame, points, slices, crossings, pit, path)
            print(f"   map: {path}")
    else:
        problems.append("no curves: the minimap stays empty")

    if args.gas and pit is None:
        path = Path(args.gas).resolve() / f"{Path(name).stem}_gas.txt"
        write_gas_script(data, track.laps, settings.NITRO_COUNT, path)
        print(f"   gas script: {path}")

    # hills
    climb = sum(segment['length'] * segment.get('hill', 0) for segment in segments)
    if abs(climb) > 0.5:
        notes.append(f"the hills do not cancel out over the lap (sum of length x hill = {climb:.1f})")
    for number, segment in enumerate(segments, start=1):
        if segment.get('hill', 0) != 0 and segment.get('curve', 0) != 0:
            notes.append(f"segment {number} has a hill on a curve")

    # fuel and pit
    if pit is None and tanks > 1.0:
        problems.append(f"no pit, and the race takes {tanks:.2f} tanks: nobody can finish")
    elif pit is None and not FUEL_RANGE[0] <= tanks <= FUEL_RANGE[1]:
        notes.append(f"without a pit the tracks use {FUEL_RANGE[0]:.0%} to {FUEL_RANGE[1]:.0%} of a tank a race")
    elif pit is not None:
        if tanks <= 1.0:
            notes.append("the pit is never needed: one tank lasts the race")
        if tanks >= 2.0:
            notes.append("one stop is not enough")
        if pit['at'] + pit['length'] > lap - PIT_TO_LINE:
            notes.append(f"the pit ends less than {PIT_TO_LINE} slices before the line")
        turn = sum(segment['length'] * segment.get('curve', 0) for segment in segments)
        if (turn > 0) != (pit.get('side', 'right') == 'right'):
            notes.append("the pit is on the outer side of the lap, where the curve signs stand")

    # names
    if len(track.name) > MAX_NAME:
        problems.append(f"the name has {len(track.name)} characters, more than {MAX_NAME}")
    if data.get('id') != Path(name).stem:
        notes.append(f"'id' ({data.get('id')}) is not the file name")
    if 'music' not in data:
        notes.append("no 'music' key: it plays the song of Green Hills")

    for text in problems:
        print(f"   PROBLEM: {text}")
    for text in notes:
        print(f"   NOTE: {text}")
    return len(problems) == 0


def main() -> int:
    args = parse_args()
    for option in ('map', 'gas'):
        folder = getattr(args, option)
        if folder and driver.is_inside_repo(folder):
            print(f"ERROR: --{option} must be outside the repository: {folder}")
            return 2

    names = [str(Path(name).resolve()) if name.endswith(".json") else name for name in args.tracks]
    with tempfile.TemporaryDirectory() as folder:
        driver.setup_environment(Path(folder), False, driver.DEFAULT_TRACK)
        driver.boot()

    import pygame
    # images only load with a display; this one is SDL's dummy
    pygame.display.set_mode(driver.WINDOW_SIZE)

    from src.retrogear.racing.settings_racing import SettingsRacing
    from src.retrogear.racing.track_library_racing import TrackLibraryRacing
    from src.retrogear.render.hud_render import HudRender

    game = SimpleNamespace(pygame=pygame, settings=SettingsRacing, library=TrackLibraryRacing, hud=HudRender)

    code = 0
    for name in names:
        try:
            if not check(name, args, game):
                code = max(code, 1)
        except ValueError as error:
            print(f"TRACK ERROR: {error}")
            code = 2
    return code


if __name__ == "__main__":
    sys.exit(main())
