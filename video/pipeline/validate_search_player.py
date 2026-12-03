"""Check local episode playback, every chapter, downloads and phone layout."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


def validate(output, browser=None):
    data = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    errors, checks, seeks = [], {}, []
    with sync_playwright() as playwright:
        launch = {"executable_path": str(browser)} if browser else {"channel": "msedge"}
        app = playwright.chromium.launch(headless=True, **launch)
        page = app.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((output / "index.html").as_uri())
        page.wait_for_function("document.querySelector('video').readyState >= 2", timeout=20000)
        video = page.locator("video")
        media = video.evaluate("v => ({duration:v.duration, width:v.videoWidth, height:v.videoHeight})")
        checks["metadata"] = abs(media["duration"] - data["duration"]) < .1 and (media["width"], media["height"]) == (1920, 1080)
        video.evaluate("v => {v.muted=true; return v.play()}")
        page.wait_for_function("document.querySelector('video').currentTime > .5")
        video.evaluate("v => v.pause()")
        checks["play_pause"] = video.evaluate("v => v.paused && !v.error && v.currentTime > .5")
        buttons = page.locator("button[data-time]")
        checks["chapter_count"] = buttons.count() == len(data["scenes"])
        for index, scene in enumerate(data["scenes"]):
            at = scene["start_frame"] / data["fps"]
            button = buttons.nth(index)
            button.click()
            page.wait_for_function("""at => {const v=document.querySelector('video');
                return !v.seeking && v.readyState>=2 && Math.abs(v.currentTime-at)<.06;}""", arg=at)
            seeks.append({"expected": at, "actual": video.evaluate("v=>v.currentTime")})
            checks[f"chapter_{index + 1}"] = button.get_attribute("aria-current") == "true"
        checks["answers_initially_closed"] = not page.locator("details").evaluate("d => d.open")
        checks["linked_downloads"] = all((output / href).is_file() for href in
            page.locator("main a[href]").evaluate_all("links=>links.map(a=>a.getAttribute('href'))"))
        for width in (1440, 390, 320):
            page.set_viewport_size({"width": width, "height": 900})
            page.locator("summary").click()
            checks[f"answers_at_{width}"] = (page.locator("tbody tr").count() == 4
                and page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.locator("summary").click()
        checks["page_errors"] = not errors
        app.close()
    result = {"passed": all(checks.values()), "checks": checks, "media": media, "chapter_seeks": seeks, "errors": errors}
    (output / "browser-validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not result["passed"]:
        raise ValueError(result)
    print(f"Browser passed: {len(seeks)} chapter seeks, playback, local attachments, 320/390px layouts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--browser", type=Path)
    args = parser.parse_args()
    validate(args.output.resolve(), args.browser)
