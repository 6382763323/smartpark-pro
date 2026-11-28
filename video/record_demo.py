"""
record_demo.py
--------------
Records a real browser walkthrough of the running SmartPark Pro app and
exports it as an MP4 with step captions and a visible cursor.

Prerequisites:
    pip install playwright imageio-ffmpeg
    python -m playwright install chromium
    python app.py --port 5001        # app must be running

Run:
    python video/record_demo.py

Output:
    video/SmartPark_Pro_Demo.mp4
"""

import os
import shutil
import subprocess

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
RAW_DIR = os.path.join(HERE, "_raw")
OUTPUT = os.path.join(HERE, "SmartPark_Pro_Demo.mp4")
BASE_URL = os.environ.get("SMARTPARK_URL", "http://127.0.0.1:5001")
PLATE = "MH12AB1234"

# Injected on every page load: a step caption bar, a watermark and a fake cursor
# so the recording reads like a real guided screen capture.
INIT_JS = r"""
(() => {
  const css = `
    #demoCaption{position:fixed;top:0;left:0;right:0;height:46px;display:flex;align-items:center;
      gap:11px;padding:0 24px;background:linear-gradient(90deg,#0b1224 0%,#123a35 100%);
      color:#fff;font:600 15px 'Segoe UI',sans-serif;z-index:99999;
      box-shadow:0 2px 14px rgba(0,0,0,.35)}
    #demoCaption .dot{width:9px;height:9px;border-radius:50%;background:#10b981;
      box-shadow:0 0 0 4px rgba(16,185,129,.18);flex:none}
    #demoWatermark{position:fixed;right:16px;bottom:14px;padding:7px 13px;border-radius:20px;
      background:rgba(11,18,36,.9);color:#10b981;font:600 11px 'Segoe UI',sans-serif;
      letter-spacing:.6px;z-index:99999;pointer-events:none}
    #demoCursor{position:fixed;left:0;top:0;width:0;height:0;z-index:100000;pointer-events:none;
      border-left:15px solid #10b981;border-top:10px solid transparent;
      border-bottom:10px solid transparent;transform:translate(-100px,-100px);
      filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))}
  `;
  function inject() {
    if (document.getElementById('demoCaption')) return;
    const style = document.createElement('style');
    style.textContent = css;
    document.head.appendChild(style);
    const cap = document.createElement('div');
    cap.id = 'demoCaption';
    cap.innerHTML = '<span class="dot"></span><span id="demoCaptionText">SmartPark Pro — Live Demo</span>';
    document.body.appendChild(cap);
    const mark = document.createElement('div');
    mark.id = 'demoWatermark';
    mark.textContent = 'SMARTPARK PRO  •  LIVE DEMO';
    document.body.appendChild(mark);
    const cursor = document.createElement('div');
    cursor.id = 'demoCursor';
    document.body.appendChild(cursor);
    document.addEventListener('mousemove', (e) => {
      cursor.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px)';
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', inject);
  } else {
    inject();
  }
})();
"""


def caption(page, text, hold=1200):
    """Update the on-screen caption and hold the frame for readability."""
    page.evaluate(
        "t => { const e = document.getElementById('demoCaptionText'); if (e) e.textContent = t; }",
        text,
    )
    page.wait_for_timeout(hold)


def point(page, selector, steps=12):
    """Move the visible cursor smoothly to an element before clicking."""
    try:
        box = page.locator(selector).first.bounding_box(timeout=3000)
    except Exception:
        return
    if box:
        page.mouse.move(
            box["x"] + box["width"] / 2,
            box["y"] + box["height"] / 2,
            steps=steps,
        )
        page.wait_for_timeout(220)


def load(page, path):
    page.goto(BASE_URL + path, wait_until="networkidle")
    page.wait_for_timeout(350)


def record():
    os.makedirs(RAW_DIR, exist_ok=True)
    for name in os.listdir(RAW_DIR):
        os.remove(os.path.join(RAW_DIR, name))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 810},
            device_scale_factor=1,
            record_video_dir=RAW_DIR,
            record_video_size={"width": 1440, "height": 810},
        )
        context.add_init_script(INIT_JS)
        page = context.new_page()
        video = page.video

        # -----------------------------------------------------------------
        # 1. Login and security
        # -----------------------------------------------------------------
        load(page, "/login")
        caption(page, "SmartPark Pro — Smart Parking Management System", 1800)
        caption(page, "Step 1  ·  Secure role-based login", 1200)

        point(page, "#passwordToggle")
        page.click("#passwordToggle")
        page.wait_for_timeout(650)
        page.click("#passwordToggle")

        page.fill("#username", "attendant")
        page.fill("#password", "wrongpass")
        point(page, "button.btn-login")
        page.click("button.btn-login")
        page.wait_for_load_state("networkidle")
        caption(page, "Invalid credentials show a clear error message", 1800)

        point(page, 'button.demo-chip[data-username="attendant"]')
        page.click('button.demo-chip[data-username="attendant"]')
        page.wait_for_timeout(500)
        point(page, "button.btn-login")
        page.click("button.btn-login")
        page.wait_for_load_state("networkidle")

        # -----------------------------------------------------------------
        # 2. Attendant dashboard
        # -----------------------------------------------------------------
        caption(page, "Step 2  ·  Attendant dashboard — live SQLite statistics", 2400)
        page.mouse.wheel(0, 520)
        page.wait_for_timeout(1000)
        caption(page, "Occupancy charts and live activity feed", 1400)
        page.mouse.wheel(0, -520)
        page.wait_for_timeout(500)

        # -----------------------------------------------------------------
        # 3. Vehicle entry
        # -----------------------------------------------------------------
        point(page, "a:has-text('Quick Vehicle Entry')")
        page.click("a:has-text('Quick Vehicle Entry')")
        page.wait_for_load_state("networkidle")
        caption(page, "Step 3  ·  Vehicle entry with automatic slot allocation", 1600)

        point(page, "#vehicleNumber")
        page.fill("#vehicleNumber", "mh12ab1234")
        page.wait_for_timeout(350)
        point(page, "input[name='vehicle_type'][value='Car']")
        page.check("input[name='vehicle_type'][value='Car']")
        point(page, "#entryForm button[type='submit']")
        page.click("#entryForm button[type='submit']")
        page.wait_for_load_state("networkidle")
        caption(page, "Car registered — the first free car bay is allocated automatically", 2300)

        # -----------------------------------------------------------------
        # 4. Visual parking map
        # -----------------------------------------------------------------
        point(page, "a.nav-link:has-text('Parking Slots')")
        page.click("a.nav-link:has-text('Parking Slots')")
        page.wait_for_load_state("networkidle")
        caption(page, "Step 4  ·  Visual parking map — green free, red occupied", 2300)

        point(page, "button[data-filter='Occupied']")
        page.click("button[data-filter='Occupied']")
        page.wait_for_timeout(900)
        caption(page, "Filtering shows only occupied bays", 1500)

        point(page, "button.slot-card.occupied[data-slot='C01']")
        page.click("button.slot-card.occupied[data-slot='C01']")
        page.wait_for_timeout(900)
        caption(page, "Slot details show the live vehicle number", 1800)
        page.click("#slotModal .btn-close")
        page.wait_for_timeout(700)

        # -----------------------------------------------------------------
        # 5. Duplicate protection
        # -----------------------------------------------------------------
        point(page, "a.nav-link:has-text('Vehicle Entry')")
        page.click("a.nav-link:has-text('Vehicle Entry')")
        page.wait_for_load_state("networkidle")
        page.fill("#vehicleNumber", PLATE)
        page.check("input[name='vehicle_type'][value='Car']")
        point(page, "#entryForm button[type='submit']")
        page.click("#entryForm button[type='submit']")
        page.wait_for_load_state("networkidle")
        caption(page, "Duplicate active vehicles are rejected", 2000)

        # -----------------------------------------------------------------
        # 6. Exit, billing and receipt
        # -----------------------------------------------------------------
        point(page, "a.nav-link:has-text('Vehicle Exit')")
        page.click("a.nav-link:has-text('Vehicle Exit')")
        page.wait_for_load_state("networkidle")
        caption(page, "Step 5  ·  Exit calculates duration and parking fee", 1700)

        point(page, "#exitVehicle")
        page.fill("#exitVehicle", PLATE)
        page.wait_for_timeout(450)
        point(page, "#exitForm button[type='submit']")
        page.click("#exitForm button[type='submit']")
        page.wait_for_load_state("networkidle")
        caption(page, "Printable receipt generated — Rs. 20 for the first hour", 2600)
        page.mouse.wheel(0, 380)
        page.wait_for_timeout(900)

        # -----------------------------------------------------------------
        # 7. History
        # -----------------------------------------------------------------
        point(page, "a.nav-link:has-text('Parking History')")
        page.click("a.nav-link:has-text('Parking History')")
        page.wait_for_load_state("networkidle")
        caption(page, "Step 6  ·  Parking history with search and filters", 1800)

        point(page, "#vehicle")
        page.fill("#vehicle", PLATE)
        point(page, "button.btn-sm-filter[type='submit']")
        page.click("button.btn-sm-filter[type='submit']")
        page.wait_for_load_state("networkidle")
        caption(page, "Filtered transaction with fee and receipt link", 2100)

        # -----------------------------------------------------------------
        # 8. Manager role
        # -----------------------------------------------------------------
        point(page, "a.logout-link")
        page.click("a.logout-link")
        page.wait_for_load_state("networkidle")
        point(page, 'button.demo-chip[data-username="manager"]')
        page.click('button.demo-chip[data-username="manager"]')
        page.wait_for_timeout(450)
        point(page, "button.btn-login")
        page.click("button.btn-login")
        page.wait_for_load_state("networkidle")
        caption(page, "Step 7  ·  Manager console — read-only analytics", 2500)

        load(page, "/entry")
        caption(page, "Managers are blocked from entry and exit routes", 2200)

        load(page, "/manager/dashboard")
        caption(page, "SmartPark Pro  ·  Thank you", 2200)

        context.close()
        webm = video.path()

    # ---------------------------------------------------------------------
    # Convert Playwright's WebM to a widely compatible MP4 (H.264).
    # ---------------------------------------------------------------------
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", webm,
            "-vf", "scale=1440:810,fps=30",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            OUTPUT,
        ],
        check=True,
    )
    shutil.rmtree(RAW_DIR, ignore_errors=True)
    print(f"Video created: {OUTPUT}")
    print(f"Size: {os.path.getsize(OUTPUT) / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    record()
