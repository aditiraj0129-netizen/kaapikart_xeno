"""
Automated demo walkthrough with Playwright.

It starts the Streamlit app on its own (with a separate demo database),
then a browser clicks through every page like a person would:
- records a video of the whole run   -> demo_output/video/*.webm
- saves a screenshot of each scene   -> demo_output/screenshots/*.png
- shows an on-screen caption per scene, so the video makes sense without voice
- checks the key numbers on screen (6 usable customers, 754 points, ...)

If any step fails (a page breaks or a number is wrong), it saves a failure
screenshot and writes an INTERNAL alert email for the Xeno team to outbox/.
Client emails are never sent from here.

Run from the project folder (first time: pip install playwright && playwright install chromium):
    python scripts/demo_walkthrough.py            # headless
    python scripts/demo_walkthrough.py --headed   # watch it happen
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from modules.alerting import build_internal_alert, save_to_outbox  # noqa: E402

OUT = ROOT / "demo_output"
SHOTS = OUT / "screenshots"
VIDEO = OUT / "video"
DEMO_DB = OUT / "demo.db"
PORT = 8765
URL = f"http://localhost:{PORT}"
VIEW = {"width": 1440, "height": 900}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def start_app():
    """Start Streamlit in the background and wait until it answers."""
    env = dict(os.environ, KK_DB_PATH=str(DEMO_DB))
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true",
         "--server.port", str(PORT), "--browser.gatherUsageStats", "false"],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(60):
        try:
            if urllib.request.urlopen(f"{URL}/_stcore/health", timeout=1).read() == b"ok":
                return proc
        except OSError:
            time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("Streamlit did not start within 30 seconds")


def caption(page, text):
    """Show a caption bar at the bottom of the screen (visible in the video)."""
    page.evaluate(
        """(t) => {
            let el = document.getElementById('demo-caption');
            if (!el) {
                el = document.createElement('div');
                el.id = 'demo-caption';
                el.style.cssText = 'position:fixed;left:300px;right:0;bottom:0;z-index:2147483647;' +
                  'background:rgba(78,52,46,0.94);color:#fff;font:600 18px/1.4 -apple-system,Segoe UI,sans-serif;' +
                  'padding:14px 28px;text-align:center';
                document.body.appendChild(el);
            }
            el.textContent = t;
        }""",
        text,
    )


def go_to(page, name):
    page.locator('[data-testid="stSidebar"]').get_by_text(name, exact=True).click()
    expect(page.get_by_role("heading", name=name).first).to_be_visible(timeout=15000)
    time.sleep(1.2)


def shot(page, name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{name}.png"), full_page=False)


def pause(seconds=2.5):
    time.sleep(seconds)  # gives viewers time to read


def scroll(page, pixels):
    page.mouse.move(900, 450)
    page.mouse.wheel(0, pixels)
    time.sleep(1)


def see(page, text):
    """Fail the run if expected text is not on screen."""
    expect(page.get_by_text(text).first).to_be_visible(timeout=15000)


# ---------------------------------------------------------------------------
# Scenes (each matches a section of DEMO_SCRIPT.md)
# ---------------------------------------------------------------------------
def scene_overview(page):
    page.goto(URL)
    expect(page.get_by_role("heading", name="Implementation Overview")).to_be_visible(timeout=30000)
    caption(page, "1. Overview: one screen for plan progress, data health and open cases")
    pause(); shot(page, "01_overview_before")
    caption(page, "The app verifies Xeno's own tasks itself, with evidence, instead of manual ticks")
    page.get_by_role("button", name="Run automated verification").first.click()
    see(page, "7 of 8 automatic checks passed")
    pause(); shot(page, "02_overview_verified")
    scroll(page, 500)
    caption(page, "Store testing fails on purpose: bills T107 and T109 are real problems, so go-live is blocked")
    pause(3); shot(page, "03_overview_evidence")


def scene_tracker(page):
    go_to(page, "Go-live Tracker")
    caption(page, "2. Task 1: 4-week plan, owner and dependencies for every task, status saved in SQLite")
    pause(); shot(page, "04_tracker_plan")
    scroll(page, 1400)
    caption(page, "Go-live readiness checklist: each item needs evidence; client approval stays manual")
    pause(); shot(page, "05_tracker_checklist")


def scene_data(page):
    go_to(page, "Customer Data Audit")
    caption(page, "3. Task 2: 10 records in, 6 usable customers out (5 ready + 1 waiting for client)")
    see(page, "= 6")
    pause(); shot(page, "06_data_metrics")
    page.get_by_role("tab", name="Exceptions").click()
    caption(page, "Every issue is logged with a category and action. Nothing is silently deleted or merged")
    pause(3); shot(page, "07_data_exceptions")
    page.get_by_role("tab", name="Cleaned").click()
    caption(page, "Cleaned table: normalised mobiles, merged duplicate, missing values left blank, not invented")
    pause(); shot(page, "08_data_cleaned")


def scene_loyalty(page):
    go_to(page, "Loyalty Calculator")
    caption(page, "4. Task 3a: Ananya's bills from store AND website, matched by normalised mobile")
    see(page, "754 pts")
    pause(); shot(page, "09_loyalty_ananya")
    scroll(page, 400)
    caption(page, "B3 crosses Rs 5,000 at normal points + birthday bonus; B4 at 1.5x; return B6 takes back 144")
    pause(3); shot(page, "10_loyalty_ledger")


def scene_campaign(page):
    go_to(page, "Campaign Builder")
    caption(page, "5. Task 3b: win-back audience. Inactivity period is a setting (60 days by default)")
    pause(); shot(page, "11_campaign_audience")
    scroll(page, 600)
    caption(page, "Every excluded customer has a reason: no consent, test account, identity conflict, recent buyer")
    pause(3); shot(page, "12_campaign_excluded")
    scroll(page, 700)
    caption(page, "WhatsApp preview with a live character count. Preview only, nothing is sent")
    pause(); shot(page, "13_campaign_message")


def scene_health(page):
    go_to(page, "Points Health Monitor")
    caption(page, "6. Prevention: daily checks find bills that will not earn points BEFORE customers complain")
    pause(3); shot(page, "14_health_findings")
    scroll(page, 600)
    caption(page, "Counter lookup explains WHY a balance looks empty, so staff never just say 'zero points'")
    see(page, "No customer profile for this number")
    pause(3); shot(page, "15_health_lookup")
    scroll(page, 700)
    caption(page, "Heads-up for Suresh, drafted from today's findings, before customers reach the counter")
    pause(3); shot(page, "16_health_alert")


def scene_support(page):
    go_to(page, "Support Cases")
    caption(page, "7. Task 4: log Suresh's Adyar complaint with mobile, bill, owner, priority and due date")
    page.get_by_label("Customer mobile").fill("94455 66778")
    page.get_by_label("Transaction / bill ID").fill("T109")
    pause(1.5)
    page.get_by_role("button", name="Create case").click()
    see(page, "created")
    pause(); shot(page, "17_support_case")
    page.get_by_role("tab", name="Out-of-scope requests").click()
    caption(page, "Referral programme: logged separately as NOT in contract. No promise is made")
    page.get_by_role("button", name="Log request").click()
    see(page, "routed to the account team")
    pause(3); shot(page, "18_support_scope")


SCENES = [scene_overview, scene_tracker, scene_data, scene_loyalty,
          scene_campaign, scene_health, scene_support]


def main():
    parser = argparse.ArgumentParser(description="Record the Kaapi Kart demo walkthrough")
    parser.add_argument("--headed", action="store_true", help="Show the browser while it runs")
    args = parser.parse_args()

    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    app = start_app()
    failed_scene = None
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=not args.headed, slow_mo=150)
            context = browser.new_context(viewport=VIEW, record_video_dir=str(VIDEO), record_video_size=VIEW)
            page = context.new_page()
            for scene in SCENES:
                print(f"Running {scene.__name__} ...")
                try:
                    scene(page)
                except Exception as err:
                    failed_scene = (scene.__name__, err)
                    shot(page, f"FAILED_{scene.__name__}")
                    break
            caption(page, "Kaapi Kart Implementation Workbench · Aditi Raj, Vellore Institute of Technology")
            pause(3)
            context.close()   # the video file is written when the context closes
            browser.close()
    finally:
        app.terminate()

    videos = list(VIDEO.glob("*.webm"))
    if videos:
        final = VIDEO / "kaapi_kart_demo.webm"
        videos[0].rename(final)
        print(f"Video: {final.relative_to(ROOT)}")
        # QuickTime on Mac cannot play .webm, so also make an .mp4 if ffmpeg is installed
        if shutil.which("ffmpeg"):
            mp4 = final.with_suffix(".mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(final), "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(mp4)], check=False)
            if mp4.exists():
                print(f"Video (mp4): {mp4.relative_to(ROOT)}")
        else:
            print("Tip: install ffmpeg (brew install ffmpeg) to also get an .mp4 for QuickTime.")
    print(f"Screenshots: {len(list(SHOTS.glob('*.png')))} in {SHOTS.relative_to(ROOT)}")

    if failed_scene:
        name, err = failed_scene
        path = save_to_outbox(build_internal_alert(
            f"Demo walkthrough failed at {name}",
            f"Scene: {name}\nError: {err}\nScreenshot: demo_output/screenshots/FAILED_{name}.png"))
        print(f"FAILED at {name}: {err}\nInternal alert saved: {path.relative_to(ROOT)}")
        return 1
    print("All scenes passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
