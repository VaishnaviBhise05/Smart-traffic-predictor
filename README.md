# Smart Traffic Predictor

![Python](https://img.shields.io/badge/Python-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![SQLite](https://img.shields.io/badge/SQLite-003B57) ![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E)

Live traffic monitoring and congestion forecasting app built with Python, FastAPI, SQLite, scikit-learn and the TomTom Traffic API.

![Smart Traffic Predictor](images/01-full-page.png)

## Features
- Live congestion for four roads, collected every 10 minutes
- 24-hour forecast by weekday or weekend, rain and local events
- Manual readings and CSV upload
- Model retraining from the web page, plus about once a day during live polling

## Screenshots
Forecasts shown here use simulated data.

| Weekday morning | Weekend evening | Rain and event |
|---|---|---|
| ![Weekday](images/02-weekday-morning.png) | ![Weekend](images/03-weekend-evening.png) | ![Rain and event](images/04-rain-and-event.png) |

## Tech stack
| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite |
| Machine learning | scikit-learn (random forest) |
| Live data | TomTom Traffic API, Open-Meteo |

## Architecture
```mermaid
flowchart LR
    T[TomTom Traffic API] --> C[Live collector]
    W[Open-Meteo] --> C
    C --> D[(SQLite)]
    U[Manual and CSV input] --> A[FastAPI backend]
    A --> D
    D --> M[Random forest model]
    M --> A
    C --> A
    A <--> F[Web dashboard]
```

## Data flow
```mermaid
sequenceDiagram
    participant S as Server
    participant E as External APIs
    participant DB as SQLite
    participant B as Browser
    loop Every 10 minutes
        S->>E: Request speed and rain
        E-->>S: Current readings
        S->>DB: Store readings
    end
    loop Every minute
        B->>S: GET /api/live
        S-->>B: Latest congestion
    end
```

## How it works
Congestion is `1 - current speed / free-flow speed` (a closed road counts as 100%). A random forest model forecasts it for each road and hour.

The forecast starts on simulated data. It switches to real data at the first retrain after 4,000 real readings (about a week of nonstop polling). The simulated error figure says nothing about real-road accuracy.

| Colour in forecast chart | Congestion |
|---|---|
| 🟢 Green | Below 40% |
| 🟡 Amber | 40% to 69% |
| 🔴 Red | 70% and above |

## Setup
Requires Python 3.10 or newer and a TomTom API key with the Traffic API enabled.

Edit `points.json` with the name, latitude and longitude of your four roads.

Windows (PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
$env:TOMTOM_KEY="your_key_here"
.\venv\Scripts\python -m uvicorn app:app
```

Mac or Linux:

```bash
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
export TOMTOM_KEY="your_key_here"
./venv/bin/python -m uvicorn app:app
```

Open http://127.0.0.1:8000. Without a key, only the simulated forecast is shown. Never commit your key.

## API
Interactive documentation is at `/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/live` | Latest live readings |
| GET | `/api/forecast` | Hourly forecast (`weekend`, `rain`, `event` = 0 or 1) |
| POST | `/api/observations` | Save one reading |
| POST | `/api/upload` | Upload a CSV file |
| POST | `/api/train` | Retrain the model |

## CSV format
```
road,weekend,hour,rain,event,congestion
0,0,9,0,0,0.72
```
`road` is 0 to 3 (order in `points.json`), `hour` is 0 to 23, `congestion` is 0 to 1, and the other fields are 0 or 1.

## Project structure
```
app.py             Backend API and model
live.py            Live data collection
points.json        Road locations
static/index.html  Web page
requirements.txt   Dependencies
images/            README images
```

## Limitations
- No login, so do not expose it publicly as it is
- Live collection runs only while the server is running; run one server process
- Live readings do not detect local events
- Hours use the server computer's local time
- No map view
