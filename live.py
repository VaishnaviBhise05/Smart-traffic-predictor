"""Polls TomTom (traffic) and Open-Meteo (rain). 4 roads every 10 min is about 17,300 calls in 30 days."""
import json, os, threading, time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

POINTS = json.loads((Path(__file__).parent / "points.json").read_text())
KEY = os.getenv("TOMTOM_KEY")
state = {"roads": [], "updated": None, "error": None}

def get(url, **params):
    with urlopen(f"{url}?{urlencode(params)}", timeout=15) as r:
        return json.load(r)

def poll():
    now, roads, rows = datetime.now(), [], []
    for i, p in enumerate(POINTS):
        d = get("https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json",
                key=KEY, point=f"{p['lat']},{p['lon']}", unit="kmph")["flowSegmentData"]
        level = 1.0 if d.get("roadClosure") else max(0.0, min(1.0, 1 - d["currentSpeed"] / d["freeFlowSpeed"]))
        w = get("https://api.open-meteo.com/v1/forecast", latitude=p["lat"], longitude=p["lon"], current="precipitation")
        rain = int(w["current"]["precipitation"] > 0)
        roads.append({"name": p["name"], "speed": d["currentSpeed"], "free": d["freeFlowSpeed"], "level": level, "rain": rain})
        rows.append((i, int(now.weekday() >= 5), now.hour, rain, 0, level, "real"))
    state.update(roads=roads, updated=now.isoformat(timespec="seconds"), error=None)
    return rows

def start(save, retrain):
    if not KEY or any(p["lat"] is None for p in POINTS):
        state["error"] = "Set TOMTOM_KEY and fill in points.json, then restart."
        return
    def loop():
        n = 0
        while True:
            try:
                save(poll())
                n += 1
                if n % 144 == 0:  # about once a day
                    retrain()
            except Exception as ex:  # keep polling after a network or API error
                state["error"] = f"Live update failed: {type(ex).__name__} {getattr(ex, 'code', '')}"
            time.sleep(600)
    threading.Thread(target=loop, daemon=True).start()
