"""Reading-edition optimizations must preserve informative artwork and pixels."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_epub import OPF, XHTML, _optimize_png, main


def drawing(label: str = "Shared diagram", attributes: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 80"
        width="120" height="80" {attributes}><title>{label}</title>
        <rect width="120" height="80" fill="currentColor"/></svg>'''


class EpubOptimization(unittest.TestCase):
    def test_only_known_ornaments_removed_and_exact_drawings_reused(self):
        ornaments = "".join(
            f'<span class="{name}" aria-hidden="true">{drawing("Ornament")}</span>'
            for name in ("ch-emblem", "kp-art", "pd-ghost"))
        ornaments += "".join(
            drawing("Ornament", f'class="{name}" aria-hidden="true"')
            for name in ("ch-trace", "ch-rut", "hr-knot", "ink-mark", "pd-route"))
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            source, output = folder / "fixture.html", folder / "fixture.epub"
            source.write_text(f'''<!doctype html><html lang="en"><head>
                <meta charset="utf-8"><title>Reader fixture</title></head><body><main>
                <section id="cover"><h1>Cover</h1><div class="cover-art" aria-hidden="true">
                {drawing("Cover art")}</div></section>
                <article id="chapter"><h1>Chapter</h1>{ornaments}
                <div class="keeper"><p>Keep the closing lesson.</p></div>
                <figure aria-hidden="true">{drawing("Informative plate", 'class="ch-trace" aria-hidden="true"')}
                <figcaption>Preserve the captioned plate.</figcaption></figure>
                <figure>{drawing()}<figcaption>First use</figcaption></figure>
                <figure>{drawing()}<figcaption>Second use</figcaption></figure>
                <figure style="color:rgb(180,71,47)">{drawing()}</figure>
                <figure>{drawing(attributes='style="width:240px"')}</figure>
                <div class="pd-art" aria-hidden="true">{drawing("Part artwork")}</div>
                <div class="ch-emblem">{drawing("Not marked decorative")}</div>
                </article></main></body></html>''', encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                result = main(["--html", str(source), "--output", str(output), "--lang", "en"])
            self.assertEqual(result, 0)
            # stdout remains one machine-readable report; live progress is stderr.
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["removed_decorative_svg"], 8)
            self.assertEqual(report["rasterized_svg"], 8)
            self.assertEqual(report["rendered_svg"], 7)
            self.assertEqual(report["reused_svg"], 1)
            self.assertTrue(report["cover_image"])
            for stage in ("load", "prepare", "rasterize", "serialize", "package", "complete"):
                self.assertRegex(stderr.getvalue(), rf"EPUB \[\d+\.\d+s\] {stage}:")
            self.assertIn("8/8 SVGs; 1 reused", stderr.getvalue())
            with zipfile.ZipFile(output) as archive:
                chapter = ET.fromstring(archive.read("EPUB/chapter.xhtml"))
                content = "".join(chapter.itertext())
                self.assertIn("Keep the closing lesson.", content)
                self.assertIn("Preserve the captioned plate.", content)
                images = chapter.findall(f".//{{{XHTML}}}img")
                self.assertEqual(len(images), 7)
                self.assertNotIn("Ornament", [image.get("alt") for image in images])
                self.assertEqual(images[1].get("src"), images[2].get("src"))
                self.assertNotEqual(images[1].get("src"), images[3].get("src"))
                self.assertNotEqual(images[1].get("src"), images[4].get("src"))
                for index, expected_size, expected_color in (
                    (1, (180, 120), (0, 0, 0)),
                    (3, (180, 120), (180, 71, 47)),
                    (4, (360, 240), (0, 0, 0)),
                ):
                    image = Image.open(io.BytesIO(archive.read("EPUB/" + images[index].get("src")))).convert("RGB")
                    self.assertEqual(image.size, expected_size)
                    self.assertEqual(image.getpixel((10, 10)), expected_color)
                cover = ET.fromstring(archive.read("EPUB/cover.xhtml"))
                self.assertEqual(cover.find(f".//{{{XHTML}}}img").get("alt"), "Cover art")
                package = ET.fromstring(archive.read("EPUB/package.opf"))
                cover_item = package.find(f".//{{{OPF}}}item[@properties='cover-image']")
                self.assertIsNotNone(cover_item)
                self.assertIn("EPUB/" + cover_item.get("href"), archive.namelist())

    def test_png_recompression_preserves_every_pixel_and_size(self):
        image = Image.new("RGBA", (180, 120), (180, 71, 47, 128))
        image.putpixel((12, 34), (1, 2, 3, 4))
        original = io.BytesIO()
        image.save(original, format="PNG", compress_level=0)
        optimized = _optimize_png(original.getvalue())
        self.assertLess(len(optimized), len(original.getvalue()))
        restored = Image.open(io.BytesIO(optimized))
        self.assertEqual(restored.size, image.size)
        self.assertEqual(restored.mode, image.mode)
        self.assertEqual(restored.tobytes(), image.tobytes())


if __name__ == "__main__":
    unittest.main()
