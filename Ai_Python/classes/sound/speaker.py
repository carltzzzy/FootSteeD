import numpy as np
import sounddevice as sd
from classes.sound.music import Music, SAMPLE_RATE
from classes.sound.sound_effect import SoundEffect

class Speaker:
    """The mouth: plays the music and the other sounds together."""

    MUSIC_VOLUME = 0.6  # from 0 (silent) to 1 (loud)

    def __init__(self):
        self.music = Music().make_loop()
        self.music_position = 0  # which part of the song is next
        self.volume_now = 0.0  # the music fades in and out
        self.music_wanted = True  # off on the camera screen
        self.music_muted = False  # you press the Music button
        self.effects = []  # the short sounds playing now
        self.stream = None
        try:
            self.stream = sd.OutputStream(samplerate=SAMPLE_RATE, channels=1,
                                          dtype="float32", callback=self.fill_sound)
            self.stream.start()
        except sd.PortAudioError:
            print("No speaker found, so there is no sound.")

    def fill_sound(self, output, frame_count, time_info, status):
        """The computer runs this when it needs the next bit of sound."""
        mixed = self.next_music(frame_count)
        for effect in list(self.effects):  # a copy, so we can remove while looping
            effect.add_to(mixed)
            if effect.is_finished():
                self.effects.remove(effect)
        output[:, 0] = np.clip(mixed, -1, 1)  # never louder than the maximum

    def next_music(self, frame_count):
        target_volume = self.MUSIC_VOLUME
        if self.music_muted or not self.music_wanted:
            target_volume = 0.0
        biggest_change = frame_count / SAMPLE_RATE  # a full fade takes one second
        change = target_volume - self.volume_now
        change = max(-biggest_change, min(biggest_change, change))
        new_volume = self.volume_now + change
        places = self.music_position + np.arange(frame_count)
        places = places % len(self.music)  # start over after the end
        volumes = np.linspace(self.volume_now, new_volume, frame_count)
        self.volume_now = new_volume
        self.music_position = (self.music_position + frame_count) % len(self.music)
        return self.music[places] * volumes

    def toggle_music(self):
        self.music_muted = not self.music_muted

    def make_tone(self, pitch, seconds):
        times = np.arange(int(SAMPLE_RATE * seconds)) / SAMPLE_RATE
        time_left = seconds - times
        fade = np.minimum(times, time_left) / 0.01
        fade = np.minimum(1, fade)  # soft start and end, so no popping noise
        return 0.3 * np.sin(2 * np.pi * pitch * times) * fade

    def play_tick(self):
        self.play(self.make_tone(600, 0.03))

    def play_click(self):
        self.play(self.make_tone(880, 0.08))

    def play_beeps(self):
        beep = self.make_tone(1200, 0.09)
        silence = np.zeros(int(SAMPLE_RATE * 0.07))
        self.play(np.concatenate([beep, silence, beep]))

    def play_alarm(self):
        high = self.make_tone(900, 0.15)
        low = self.make_tone(600, 0.15)
        self.play(np.concatenate([high, low, high, low]))

    def play_whoosh(self):
        """A wind sound: random noise that gets sharper, then softer."""
        length = int(SAMPLE_RATE * 0.7)
        noise = np.random.uniform(-1, 1, length)
        loudness = np.sin(np.linspace(0, np.pi, length))  # rises, then falls
        whoosh = np.zeros(length)
        smooth_value = 0.0
        for index in range(length):
            sharpness = 0.01 + 0.25 * loudness[index]
            difference = noise[index] - smooth_value
            smooth_value += sharpness * difference
            whoosh[index] = smooth_value * loudness[index]
        self.play(whoosh)

    def play(self, sound):
        if self.stream is not None:
            self.effects.append(SoundEffect(sound))

    def close(self):
        if self.stream is not None:
            self.stream.close()