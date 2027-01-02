# Smart Traffic Predictor

![Python](https://img.shields.io/badge/Python-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![SQLite](https://img.shields.io/badge/SQLite-003B57) ![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E)

Live traffic monitoring and congestion forecasting app built with Python, FastAPI, SQLite, scikit-learn and the TomTom Traffic API.

![Smart Traffic Predictor](app-full.png)

## Features
- Live congestion for four roads, collected every 10 minutes
- 24-hour forecast by weekday or weekend, rain and local events
- Manual readings and CSV upload
- Model retraining from the web page, plus about once a day while live polling runs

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

## Congestion levels
| Colour in forecast chart | Congestion |
|---|---|
| 🟢 Green | Below 40% |
| 🟡 Amber | 40% to 69% |
| 🔴 Red | 70% and above |

## How it works
1. The server reads road speeds from TomTom and rain from Open-Meteo.
2. Congestion is calculated as `1 - current speed / free-flow speed` (a closed road counts as 100%).
3. Readings are stored in SQLite.
4. A random forest model forecasts congestion for each road and hour.

**Note:** the forecast starts on simulated data. It switches to real data at the first retrain after 4,000 real readings (about a week of nonstop polling). The error shown on the page is measured on the same kind of data the model was trained on, so the simulated figure says nothing about real-road accuracy.

## Requirements
- Python 3.10 or newer
- A TomTom API key with the Traffic API enabled

## Setup
### 1. Install
Windows (PowerShell):

    python -m venv venv
    .\venv\Scripts\python -m pip install -r requirements.txt

Mac or Linux:

    python3 -m venv venv
    ./venv/bin/python -m pip install -r requirements.txt

### 2. Choose your roads
Edit `points.json` with the name, latitude and longitude of four roads.

### 3. Set the key and run
Windows (PowerShell):

    $env:TOMTOM_KEY="your_key_here"
    .\venv\Scripts\python -m uvicorn app:app

Mac or Linux:

    export TOMTOM_KEY="your_key_here"
    ./venv/bin/python -m uvicorn app:app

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

    road,weekend,hour,rain,event,congestion
    0,0,9,0,0,0.72

`road` is 0 to 3 (order in `points.json`), `hour` is 0 to 23, `congestion` is 0 to 1, and the other fields are 0 or 1.

## Project structure

    app.py             Backend API and model
    live.py            Live data collection
    points.json        Road locations
    static/index.html  Web page
    requirements.txt   Dependencies

## Limitations
- No login, so do not expose it publicly as it is
- Live collection runs only while the server is running; run one server process
- Live readings do not detect local events
- Hours use the server computer's local time
- No map view
