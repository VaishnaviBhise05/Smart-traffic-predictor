# Smart Traffic Predictor
## Live traffic setup
1. Get a free API key at developer.tomtom.com.
2. Put the latitude and longitude of your four roads in points.json.
3. Set the key: `export TOMTOM_KEY=yourkey` (Windows PowerShell: `$env:TOMTOM_KEY="yourkey"`).

Keep one server process running; it reads traffic every 10 minutes.

## Run (Python 3.10+)

    pip install -r requirements.txt
    uvicorn app:app

Open http://127.0.0.1:8000 (API docs at /docs).

CSV header: road,weekend,hour,rain,event,congestion
road 0-3, weekend/rain/event 0 or 1, hour 0-23, congestion 0-1.

The starting data is simulated. The model switches to real data after 4000 real
readings (about a week of polling) at the next retrain. There is no login, so do not expose it publicly as is.
