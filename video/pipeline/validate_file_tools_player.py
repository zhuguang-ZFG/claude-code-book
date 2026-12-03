"""Exercise the 03F offline player in a real Chromium browser."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


def validate(output: Path, browser: Path) -> dict:
    page_errors: list[str] = []
    checks: dict[str, bool] = {}
    with sync_playwright() as playwright:
        app = playwright.chromium.launch(executable_path=str(browser), headless=True,
                                         args=["--allow-file-access-from-files", "--autoplay-policy=no-user-gesture-required"])
        page = app.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.goto((output / "index.html").as_uri(), wait_until="load")
        page.wait_for_function("document.querySelector('#lesson')?.readyState >= 1", timeout=30000)
        media = page.locator("#lesson").evaluate("v => ({duration:v.duration,width:v.videoWidth,height:v.videoHeight})")
        checks["local_video_metadata"] = (abs(media["duration"] - 311.47) < .5 and
                                           (media["width"], media["height"]) == (1920, 1080))
        chapters = page.locator("button[data-time]")
        checks["nine_chapter_buttons"] = chapters.count() == 9
        target_time = float(chapters.nth(4).get_attribute("data-time"))
        chapters.nth(4).click()
        page.wait_for_function("([target]) => Math.abs(document.querySelector('#lesson').currentTime - target) < .15",
                               arg=[target_time], timeout=10000)
        checks["chapter_seek"] = abs(page.locator("#lesson").evaluate("v => v.currentTime") - target_time) < .15
        page.locator("#lesson").evaluate("v => {v.muted=true; return v.play()}")
        page.wait_for_function("!document.querySelector('#lesson').paused && document.querySelector('#lesson').currentTime > 0",
                               timeout=10000)
        page.locator("#lesson").evaluate("v => v.pause()")
        checks["play_pause"] = page.locator("#lesson").evaluate("v => v.paused")
        checks["answers_closed_initially"] = page.locator("details[open]").count() == 0
        page.locator("main > details > summary").click()
        checks["four_exercise_results"] = page.locator("tbody tr").count() == 4
        mobile = []
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 850})
            page.wait_for_timeout(100)
            values = page.evaluate("() => ({width:innerWidth, document:document.documentElement.scrollWidth, body:document.body.scrollWidth})")
            mobile.append({"viewport": width, **values,
                           "fits": values["document"] <= width and values["body"] <= width})
        checks["mobile_widths"] = all(row["fits"] for row in mobile)
        checks["no_page_errors"] = not page_errors
        result = {"passed": all(checks.values()), "checks": checks, "media": media,
                  "mobile": mobile, "page_errors": page_errors}
        app.close()
    (output / "browser-validation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    if not result["passed"]:
        raise RuntimeError("03F browser validation failed")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("video/ch03/out/vol01-03f-v1"))
    parser.add_argument("--browser", type=Path,
                        default=Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"))
    args = parser.parse_args()
    validate(args.output.resolve(), args.browser.resolve())


if __name__ == "__main__":
    main()
