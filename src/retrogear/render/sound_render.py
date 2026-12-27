import pygame

from src.retrogear.racing.flow_racing import FlowRacing
from src.retrogear.racing.settings_racing import SettingsRacing
from src.retrogear.racing.sound_racing import SoundRacing

from src.retrogear.utils.math_tools import MathTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

# getting sound manager
sounds = locator.get_locator('sounds')

class SoundRender():
    """
        Plays what SoundRacing asks for, once per frame: one fixed channel for each long sound, a pool
        for the short ones, and the song on the music stream. Every volume moves in a short slope, so
        nothing clicks. Without an audio device it does nothing.
    """
    # long sounds, each one always on its own channel (the last two are the engines)
    LOOPS = ('ambience', 'squeal_0', 'squeal_1', 'grass_0', 'grass_1', 'nitro_0', 'nitro_1', 'pit_0', 'pit_1')
    ENGINES = 2
    # channels shared by the short sounds
    POOL = 14

    def __init__(self, flow: FlowRacing, sound_racing: SoundRacing):
        self.flow = flow
        self.sound_racing = sound_racing

        # volume of every long sound now, and what its channel plays
        self.volumes = {}
        self.playing = {}

        self.song: str = None
        self.song_volume: float = 0.0
        self.song_paused: bool = False
        # seconds the music still gives way to a GO or a jingle
        self.dip_time: float = 0.0

        self.setup_channels()

    def setup_channels(self):
        if not sounds.ready:
            logging.info("no audio device: the game runs silent")
            return
        reserved = len(self.LOOPS) + self.ENGINES + 1
        pygame.mixer.set_num_channels(reserved + self.POOL)
        # the pool never takes these
        pygame.mixer.set_reserved(reserved)
        pygame.mixer.stop()
        pygame.mixer.music.stop()

        self.channels = {key: pygame.mixer.Channel(index) for index, key in enumerate(self.LOOPS)}
        self.engine_channels = [pygame.mixer.Channel(len(self.LOOPS) + index) for index in range(self.ENGINES)]
        self.jingle_channel = pygame.mixer.Channel(reserved - 1)

    @property
    def music_volume(self) -> float:
        return 0.0 if self.flow.muted else self.flow.volumes[0] / FlowRacing.VOLUME_MAX

    @property
    def effects_volume(self) -> float:
        return 0.0 if self.flow.muted else self.flow.volumes[1] / FlowRacing.VOLUME_MAX

    def update(self, delta_time: float):
        if not sounds.ready:
            self.sound_racing.events.clear()
            self.sound_racing.jingle = None
            return
        self.play_events()
        self.play_jingle()
        self.update_loops(delta_time)
        self.update_engines(delta_time)
        self.update_music(delta_time)

    # -------------------------
    # short sounds
    # -------------------------

    @staticmethod
    def level_of(name: str) -> float:
        """
            Place of a sound in the mix.
        """
        return SettingsRacing.SOUND_LEVELS.get(name, 1.0)

    def play_events(self):
        while len(self.sound_racing.events) > 0:
            name, pan = self.sound_racing.events.popleft()
            # moving the MUSIC bar is heard at the volume of the music
            volume = self.music_volume if name == FlowRacing.CUE_MUSIC else self.effects_volume
            sound = sounds.get(SettingsRacing.SOUND_ALIASES.get(name, name))
            channel = pygame.mixer.find_channel()
            if sound is None or channel is None or volume <= 0.0:
                continue
            left, right = sounds.pan_gains(pan)
            volume *= self.level_of(name)
            channel.play(sound)
            channel.set_volume(volume * left, volume * right)
            if name == 'go':
                self.dip_time = sound.get_length()

    def play_jingle(self):
        name = self.sound_racing.jingle
        self.sound_racing.jingle = None
        sound = sounds.get(name) if name is not None else None
        if sound is not None:
            self.jingle_channel.play(sound)
        if self.jingle_channel.get_busy():
            self.jingle_channel.set_volume(self.music_volume)

    # -------------------------
    # long sounds
    # -------------------------

    def slope(self, key, target: float, delta_time: float) -> float:
        """
            Moves a volume toward its target; the fade to black takes them all down with it.
        """
        time = SettingsRacing.ENDING_FADE if self.flow.ending else SettingsRacing.SOUND_SLOPE
        step = delta_time / time
        volume = self.volumes.get(key, 0.0)
        volume += MathTools.clamp_range(target - volume, -step, step)
        self.volumes[key] = volume
        return volume

    def update_loops(self, delta_time: float):
        for key, channel in self.channels.items():
            name, target, pan = self.sound_racing.loops.get(key, (None, 0.0, 0.0))
            sound = sounds.get(name) if name is not None else None
            if sound is None:
                target = 0.0
            elif self.playing.get(key) != name:
                channel.play(sound, loops=-1)
                channel.set_volume(0.0)
                self.playing[key] = name
                self.volumes[key] = 0.0

            volume = self.slope(key, target, delta_time)
            playing = self.playing.get(key)
            if playing is None:
                continue
            if volume <= 0.0 and target <= 0.0:
                channel.stop()
                self.playing[key] = None
                continue
            left, right = sounds.pan_gains(pan)
            volume *= self.effects_volume * self.level_of(playing)
            channel.set_volume(volume * left, volume * right)

    def update_engines(self, delta_time: float):
        """
            An engine is a chain of short loops, one per rpm step. The loop of this moment always waits
            behind the one that plays, so the tone follows the rpm with no gap.
        """
        engines = self.sound_racing.engines
        for index, channel in enumerate(self.engine_channels):
            engine = engines[index] if index < len(engines) else None
            volume = self.slope(('engine', index), engine.volume if engine is not None else 0.0, delta_time)
            if volume <= 0.0:
                channel.stop()
                continue
            channel.set_volume(volume * self.effects_volume * self.level_of('engine'))
            if engine is None:
                # fading out: the last tone goes on
                if channel.get_sound() is not None:
                    channel.queue(channel.get_sound())
                continue

            loops = self.engine_loops(engine)
            if len(loops) == 0:
                continue
            if not channel.get_busy():
                channel.play(loops[engine.step])
                channel.set_volume(volume * self.effects_volume * self.level_of('engine'))
            channel.queue(loops[engine.step])

    @staticmethod
    def engine_loops(engine) -> list:
        """
            The engine of that color, or the red one.
        """
        name = f'engine_{engine.color}'
        if not sounds.has_effect(name):
            name = 'engine_red'
        return sounds.get_loops(name, SettingsRacing.ENGINE_STEPS, engine.pan)

    # -------------------------
    # music
    # -------------------------

    def update_music(self, delta_time: float):
        """
            One song at a time: the old one fades before the new one starts from its beginning, and a
            new one waits for the jingle to end.
        """
        wanted = self.sound_racing.music
        if wanted is not None and not sounds.has_music(wanted):
            wanted = None

        self.dip_time = max(0.0, self.dip_time - delta_time)
        held = self.sound_racing.held
        jingle = self.jingle_channel.get_busy()

        target = 1.0 if wanted == self.song and self.song is not None and not held else 0.0
        time = SettingsRacing.SOUND_SLOPE if held or self.song_paused else SettingsRacing.MUSIC_FADE
        if self.flow.ending:
            time = SettingsRacing.ENDING_FADE
        if target > 0.0 and (self.dip_time > 0.0 or jingle):
            target = SettingsRacing.MUSIC_DIP
        step = delta_time / time
        self.song_volume += MathTools.clamp_range(target - self.song_volume, -step, step)

        if self.song is not None and held and self.song_volume <= 0.0 and not self.song_paused:
            pygame.mixer.music.pause()
            self.song_paused = True
        elif self.song_paused and not held:
            pygame.mixer.music.unpause()
            self.song_paused = False

        if wanted != self.song and (self.song is None or self.song_volume <= 0.0):
            self.change_song(None if jingle else wanted)
        pygame.mixer.music.set_volume(self.song_volume * self.music_volume)

    def change_song(self, name: str):
        """
            Songs loop: their files end exactly where they begin.
        """
        if name == self.song:
            return
        pygame.mixer.music.stop()
        self.song = name
        self.song_paused = False
        if name is None:
            return
        pygame.mixer.music.load(str(sounds.music[name]))
        pygame.mixer.music.set_volume(0.0)
        pygame.mixer.music.play(loops=-1)
        self.song_volume = SettingsRacing.MUSIC_DIP if self.dip_time > 0.0 else 1.0
