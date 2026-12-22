import difflib, random, re, threading
from datetime import datetime
from pathlib import Path
import pygame
import radio

MUSIC_DIR = Path.home() / "Music"   # change if your songs are elsewhere
pygame.mixer.init()
timers = []
WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
         "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "fifteen": 15, "twenty": 20, "thirty": 30}
UNITS = {"second": 1, "minute": 60, "hour": 3600}

def play(query, speak):
    songs = {p.stem.lower(): p for p in MUSIC_DIR.rglob("*")
             if p.suffix.lower() in (".mp3", ".wav", ".ogg", ".flac")}
    if not songs:
        return speak("I couldn't find any music.")
    if query in ("music", "some music", "something"):
        name = random.choice(list(songs))
    else:
        hits = [s for s in songs if query in s] or difflib.get_close_matches(query, songs, 1, 0.4)
        if not hits:
            return speak("I couldn't find that song.")
        name = hits[0]
    speak(f"Playing {name}")
    pygame.mixer.music.load(songs[name])
    pygame.mixer.music.play()

def handle(text, speak):
    t = text.lower().strip(" ,.!?")

    if "timer" in t:
        if "cancel" in t or "stop" in t:
            for timer in timers:
                timer.cancel()
            timers.clear()
            speak("Timers cancelled.")
            return True
        parts = re.findall(r"\b(\d+|" + "|".join(WORDS) + r")[\s-]+(second|minute|hour)", t)
        if not parts:
            speak("Please say how long.")
            return True
        seconds = sum((int(n) if n.isdigit() else WORDS[n]) * UNITS[u] for n, u in parts)
        timer = threading.Timer(seconds, speak, ["Your timer is done."])
        timer.daemon = True
        timer.start()
        timers.append(timer)
        speak("Timer set for " + " and ".join(f"{n} {u}" for n, u in parts))
    elif m := re.fullmatch(r"start (?:(?:the )?radio (?:station )?(.+)|(?:a |some |the )?(.+) (?:radio|station))", t):
        pygame.mixer.music.stop()
        radio.play(m.group(1) or m.group(2), speak)
    elif t == "next station":
        radio.next_station(speak)
    elif t in ("stop radio", "stop the radio"):
        radio.stop()
    elif t.startswith("start "):
        play(t.removeprefix("play "), speak)
    elif t in ("stop", "stop music", "stop the music"):
        pygame.mixer.music.stop()
        radio.stop()
    elif t in ("pause", "pause the music"):
        pygame.mixer.music.pause()
    elif t in ("resume", "resume the music"):
        pygame.mixer.music.unpause()
    elif t in ("volume up", "volume down"):
        step = 0.2 if t.endswith("up") else -0.2
        pygame.mixer.music.set_volume(pygame.mixer.music.get_volume() + step)
    elif "what time" in t:
        speak(datetime.now().strftime("It's %I:%M %p."))
    elif "what day" in t or "the date" in t:
        speak(datetime.now().strftime("It's %A, %B %d."))
    else:
        return False
    return True