# SmartPark Pro — Demo Video

**`SmartPark_Pro_Demo.mp4`** is a 67-second recorded browser walkthrough of the working application (1440×810, 30 fps, H.264).

## What the video shows

1. Secure login page, show/hide password, and invalid-credential error
2. Attendant dashboard with live SQLite statistics and charts
3. Vehicle entry — plate validation and automatic free-slot allocation
4. Visual parking map — colour-coded bays, filtering and slot-details modal
5. Duplicate active vehicle rejection
6. Vehicle exit — duration and fee calculation with printable receipt (₹20)
7. Parking history — search filter and transaction record
8. Manager login, read-only dashboard, and blocked access to `/entry`

Step captions and a cursor are overlaid so the recording works as a self-guided demo.

## Watch / download

- GitHub: https://github.com/6382763323/smartpark-pro/blob/main/video/SmartPark_Pro_Demo.mp4
- Direct download: https://github.com/6382763323/smartpark-pro/raw/main/video/SmartPark_Pro_Demo.mp4

## Re-record the video

The app must be running, then:

```powershell
pip install playwright imageio-ffmpeg
python -m playwright install chromium
python video/record_demo.py
```

By default it records `http://127.0.0.1:5001`. Override with:

```powershell
$env:SMARTPARK_URL = "http://127.0.0.1:5000"
python video/record_demo.py
```

To record against a clean, isolated database (recommended so nothing else changes the demo state):

```powershell
$env:SMARTPARK_DB = "$env:TEMP\smartpark_demo_video.db"
Remove-Item -LiteralPath $env:SMARTPARK_DB -Force -ErrorAction SilentlyContinue
python app.py --port 5002
# in a second terminal:
$env:SMARTPARK_URL = "http://127.0.0.1:5002"
python video/record_demo.py
```
