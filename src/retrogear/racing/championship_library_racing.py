from src.retrogear.racing.track_library_racing import TrackLibraryRacing

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class ChampionshipLibraryRacing():
    """
        Reads and checks tracks/championships.json, the cups of the menu. Like a track, a file
        with problems is refused with the list of all of them.
    """
    VERSION = 1

    # races of a cup (fewest, most), and the longest name the screens have room for
    MIN_RACES = 1
    MAX_RACES = 4
    MAX_NAME = 13

    FILE_KEYS = ('version', 'championships', 'note')
    CUP_KEYS = ('id', 'name', 'tracks', 'note')

    @staticmethod
    def load() -> list:
        """
            The cups in order, as dicts: id, name and tracks (one TrackLibraryRacing.track_info each).
        """
        path = TrackLibraryRacing.TRACKS_DIR / TrackLibraryRacing.CHAMPIONSHIPS_FILE
        data = TrackLibraryRacing.read_json(path)

        known = TrackLibraryRacing.list_tracks()
        TrackLibraryRacing.reject(path, ChampionshipLibraryRacing.validate(data, known))

        cups = []
        problems = []
        for cup in data['championships']:
            infos = [TrackLibraryRacing.track_info(track) for track in cup['tracks']]
            for track, info in zip(cup['tracks'], infos):
                if info is None:
                    problems.append(f"{cup['id']}: track '{track}' has problems of its own")
            cups.append({'id': cup['id'], 'name': cup['name'], 'tracks': infos})
        TrackLibraryRacing.reject(path, problems)
        return cups

    @staticmethod
    def validate(data, known: list) -> list:
        """
            Every problem of the file, as text.
        """
        if not isinstance(data, dict):
            return ["the file must hold one object { ... }"]

        TrackLibraryRacing.ignore_unknown(data, ChampionshipLibraryRacing.FILE_KEYS, "championships")
        problems = []
        if data.get('version') != ChampionshipLibraryRacing.VERSION:
            problems.append(f"'version' must be {ChampionshipLibraryRacing.VERSION}")

        cups = data.get('championships')
        if not isinstance(cups, list) or len(cups) == 0:
            return problems + ["'championships' must be a list with at least one cup"]

        ids = []
        for number, cup in enumerate(cups, start=1):
            problems.extend(ChampionshipLibraryRacing.validate_cup(cup, number, known))
            if isinstance(cup, dict):
                ids.append(cup.get('id'))
        for name in sorted({str(name) for name in ids if ids.count(name) > 1}):
            problems.append(f"the id '{name}' is used by more than one cup")
        return problems

    @staticmethod
    def validate_cup(cup, number: int, known: list) -> list:
        where = f"cup {number}"
        if not isinstance(cup, dict):
            return [f"{where} must be an object {{ ... }}"]

        TrackLibraryRacing.ignore_unknown(cup, ChampionshipLibraryRacing.CUP_KEYS, where)
        problems = []
        for key in ('id', 'name'):
            if not isinstance(cup.get(key), str) or len(cup[key]) == 0:
                problems.append(f"{where}: '{key}' must be text")
        if isinstance(cup.get('name'), str) and len(cup['name']) > ChampionshipLibraryRacing.MAX_NAME:
            problems.append(f"{where}: 'name' has more than {ChampionshipLibraryRacing.MAX_NAME} characters")

        tracks = cup.get('tracks')
        fewest, most = ChampionshipLibraryRacing.MIN_RACES, ChampionshipLibraryRacing.MAX_RACES
        if not isinstance(tracks, list) or not fewest <= len(tracks) <= most:
            return problems + [f"{where}: 'tracks' must be a list of {fewest} to {most} track ids"]
        for track in tracks:
            if track not in known:
                problems.append(f"{where}: there is no track '{track}' in tracks/")
        return problems
