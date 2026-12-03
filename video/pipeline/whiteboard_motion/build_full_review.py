"""Build an offline review page without fetching JSON over file://."""

import html

from full_scenes import OUT, SCENES
from render import ROOT


def main():
    template = (ROOT / "motion-pilot/full-review.template.html").read_text(encoding="utf-8")
    chapters = []
    for scene in SCENES:
        second = round(scene["start"])
        stamp = f"{second // 60:02d}:{second % 60:02d}"
        chapters.append(f'<option value="{scene["start"]}">{stamp} · {html.escape(scene["title"])}</option>')
    sheets = [f'<img loading="lazy" src="{path.name}" alt="关键帧联系表 {i + 1}">'
              for i, path in enumerate(sorted(OUT.glob("contact-*.jpg")))]
    output = template.replace("<!--CHAPTERS-->", "\n".join(chapters)).replace("<!--SHEETS-->", "\n".join(sheets))
    (OUT / "index.html").write_text(output, encoding="utf-8")
    print(f"REVIEW={OUT / 'index.html'}")


if __name__ == "__main__":
    main()
