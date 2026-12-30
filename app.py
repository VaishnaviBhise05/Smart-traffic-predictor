import csv, io, math, random, sqlite3
from contextlib import closing
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
import live

HERE = Path(__file__).parent
DB = HERE / "traffic.db"
ROADS = [p["name"] for p in live.POINTS]
FIELDS = ["road", "weekend", "hour", "rain", "event", "congestion"]
model, info = None, {}

def db():
    return sqlite3.connect(DB)

def insert(rows):
    with closing(db()) as c, c:
        c.executemany("INSERT INTO obs VALUES (?,?,?,?,?,?,?)", rows)

def simulate(n=12000):
    rnd = random.Random(7)
    bump = lambda h, m, s: math.exp(-(h - m) ** 2 / (2 * s * s))
    for _ in range(n):
        r, d, h = rnd.randrange(4), rnd.randrange(2), rnd.randrange(24)
        w, e = int(rnd.random() < .3), int(rnd.random() < .2)
        p = (.15 + .45*bump(h,12,3) + .5*bump(h,19,2.5)) if d else (.12 + .7*bump(h,9,1.5) + .75*bump(h,18,1.8))
        y = p * [1, 1.15, .9, .7][r] + .12*w + .2*e*bump(h,18,4) + rnd.uniform(-.08, .08)
        yield (r, d, h, w, e, max(0, min(1, y)), "simulated")

def train():
    """Train on real rows once there are 500, otherwise on simulated rows."""
    global model, info
    with closing(db()) as c:
        real = c.execute("SELECT COUNT(*) FROM obs WHERE source='real'").fetchone()[0]
        source = "real" if real >= 4000 else "simulated"
        rows = c.execute(f"SELECT {','.join(FIELDS)} FROM obs WHERE source=?", (source,)).fetchall()
    X, y = [r[:5] for r in rows], [r[5] for r in rows]
    a, b, ya, yb = train_test_split(X, y, test_size=.2, random_state=1)
    model = RandomForestRegressor(n_estimators=60, min_samples_leaf=4, random_state=1).fit(a, ya)
    info = {"source": source, "rows": len(rows), "real_rows": real,
            "error_points": round(100 * mean_absolute_error(yb, model.predict(b)), 1)}

with closing(db()) as c, c:
    c.execute("CREATE TABLE IF NOT EXISTS obs (road INT, weekend INT, hour INT, rain INT, event INT, congestion REAL, source TEXT)")
    empty = not c.execute("SELECT 1 FROM obs LIMIT 1").fetchone()
if empty:
    insert(list(simulate()))
train()

app = FastAPI(title="Smart Traffic Predictor")
live.start(insert, train)

@app.get("/api/live")
def current():
    return live.state

class Observation(BaseModel):
    road: int = Field(ge=0, le=3)
    weekend: int = Field(ge=0, le=1)
    hour: int = Field(ge=0, le=23)
    rain: int = Field(ge=0, le=1)
    event: int = Field(ge=0, le=1)
    congestion: float = Field(ge=0, le=1)

@app.get("/")
def home():
    return FileResponse(HERE / "static" / "index.html")

@app.get("/api/forecast")
def forecast(weekend: int = 0, rain: int = 0, event: int = 0):
    X = [[r, weekend, h, rain, event] for r in range(4) for h in range(24)]
    p = [round(float(v), 3) for v in model.predict(X)]
    return {"roads": [{"name": n, "hours": p[i*24:i*24+24]} for i, n in enumerate(ROADS)], "model": info}

@app.post("/api/observations")
def add(o: Observation):
    insert([(*[getattr(o, f) for f in FIELDS], "real")])
    return {"saved": True}

@app.post("/api/upload")
def upload(file: UploadFile):
    try:
        text = file.file.read().decode("utf-8-sig")
        rows = [Observation(**r) for r in csv.DictReader(io.StringIO(text))]
    except Exception as ex:
        raise HTTPException(400, f"Could not read CSV: {ex}")
    insert([(*[getattr(o, f) for f in FIELDS], "real") for o in rows])
    return {"saved": len(rows)}

@app.post("/api/train")
def retrain():
    train()
    return info
