import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import vlc

SERVERS = ["de1", "de2", "at1"]   # mirrors; tries each until one answers
player = vlc.MediaPlayer()
results, index = [], 0

def search(**query):
    query.update(limit=5, hidebroken="true", order="clickcount", reverse="true")
    for server in SERVERS:
        url = f"https://{server}.api.radio-browser.info/json/stations/search?{urlencode(query)}"
        try:
            request = Request(url, headers={"User-Agent": "PiAssistant/0.1"})
            with urlopen(request, timeout=5) as response:
                return json.load(response)
        except (OSError, ValueError):
            continue
    raise ConnectionError

def start(speak):
    station = results[index]
    speak(f"Playing {station['name']}")
    player.set_mrl(station["url_resolved"] or station["url"])
    player.play()

def play(term, speak):
    global results, index
    player.stop()
    try:
        found = search(tag=term) or search(name=term)
    except ConnectionError:
        return speak("I can't reach the radio directory.")
    if not found:
        return speak("I couldn't find a station.")
    results, index = found, 0
    start(speak)

def next_station(speak):
    global index
    if not results:
        return speak("No station is playing.")
    player.stop()
    index = (index + 1) % len(results)
    start(speak)

def stop():
    player.stop()