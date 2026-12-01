"""Record the console demo shown at the top of the README (needs Playwright, a Chromium and ffmpeg).

    python scripts/readme_demo.py            # writes images/demo-light.gif and images/demo-dark.gif

A real console in demo mode on a throwaway database, driven by a headless browser with a visible
pointer: an order held for approval, a refused order and the plan that gets it through, and the
causal graph. Nothing is mocked; the video is converted to a palette-optimised GIF with ffmpeg.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from console_screenshots import ALICE, BOB, CAROL, OUT, scenario  # noqa: E402

from nano_onto.console import make_console  # noqa: E402

W, H = 1280, 760

# a pointer and a click ripple, because a recorded headless browser has no cursor of its own
POINTER = """
window.addEventListener('DOMContentLoaded', () => {
  const p = document.createElement('div');
  p.id = '__pointer';
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24">' +
    '<path d="M4 2l16 9-7 1.6L9.6 20z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  Object.assign(p.style, {position: 'fixed', left: '-40px', top: '-40px', zIndex: 99999, pointerEvents: 'none',
                          transition: 'transform 60ms linear'});
  document.body.appendChild(p);
  document.addEventListener('mousemove', e => { p.style.left = e.clientX - 3 + 'px'; p.style.top = e.clientY - 2 + 'px'; }, true);
  document.addEventListener('mousedown', e => {
    p.style.transform = 'scale(0.85)';
    const r = document.createElement('div');
    Object.assign(r.style, {position: 'fixed', left: e.clientX - 18 + 'px', top: e.clientY - 18 + 'px',
      width: '36px', height: '36px',
      borderRadius: '50%', background: 'rgba(42,111,204,0.35)', zIndex: 99998, pointerEvents: 'none',
      transition: 'transform 450ms ease-out, opacity 450ms ease-out'});
    document.body.appendChild(r);
    requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; });
    setTimeout(() => r.remove(), 500);
  }, true);
  document.addEventListener('mouseup', () => { p.style.transform = ''; }, true);
});
"""


class Driver:
    def __init__(self, page: Page):
        self.page = page
        self.x, self.y = W * 0.6, H * 0.5

    def move(self, locator, dx: float = 0.5, dy: float = 0.5) -> None:
        locator.scroll_into_view_if_needed()
        box = locator.bounding_box()
        x, y = box["x"] + box["width"] * dx, box["y"] + box["height"] * dy
        steps = max(12, int(((x - self.x) ** 2 + (y - self.y) ** 2) ** 0.5 / 14))
        self.page.mouse.move(x, y, steps=steps)
        self.x, self.y = x, y

    def click(self, locator) -> None:
        self.move(locator)
        self.page.wait_for_timeout(120)
        self.page.mouse.down()
        self.page.wait_for_timeout(90)
        self.page.mouse.up()

    def type(self, locator, value: str) -> None:
        self.click(locator)
        locator.fill("")
        locator.press_sequentially(value, delay=70)

    def scroll_to(self, locator, block: str = "center") -> None:
        locator.evaluate(f"el => el.scrollIntoView({{behavior: 'smooth', block: '{block}'}})")
        self.page.wait_for_timeout(900)

    def pause(self, ms: int) -> None:
        self.page.wait_for_timeout(ms)


def record(base: str, theme: str, folder: Path) -> Path:
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(folder),
                                      record_video_size={"width": W, "height": H})
        context.add_init_script(POINTER)
        page = context.new_page()
        d = Driver(page)
        page.goto(f"{base}/?user=alice&theme={theme}#/actions/submit_purchase_order")
        page.wait_for_load_state("networkidle")
        d.pause(700)
        fields = page.locator(".field")

        # 1. an 86,000 order: held for two approvals, nothing created
        d.type(fields.nth(0).locator("input"), "Servers")
        d.type(fields.nth(1).locator("input"), "86000")
        d.click(fields.nth(2).locator("select"))
        fields.nth(2).locator("select").select_option("S-002")
        d.pause(300)
        d.click(page.get_by_role("button", name="Run", exact=True))
        result = page.locator(".card.pad").filter(has=page.locator(".trace")).first
        result.wait_for()
        d.scroll_to(result, "start")
        d.move(result.locator(".pill").first)
        d.pause(2200)

        # 2. a blacklisted supplier: denied -> Find a way
        page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        d.pause(800)
        d.type(fields.nth(0).locator("input"), "Chips")
        d.type(fields.nth(1).locator("input"), "4800")
        d.click(fields.nth(2).locator("select"))
        fields.nth(2).locator("select").select_option("S-003")
        d.pause(300)
        d.click(page.get_by_role("button", name="Run", exact=True))
        way = page.get_by_role("button", name="Find a way")
        way.wait_for()
        d.scroll_to(way)
        d.pause(1200)
        d.click(way)
        plan = page.locator(".steps-plan")
        plan.wait_for()
        d.scroll_to(plan)
        d.move(plan, 0.35, 0.3)
        d.pause(2600)

        # 3. the causal graph: follow what a blacklisting can affect
        page.goto(f"{base}/?user=carol&theme={theme}#/causal")
        page.wait_for_load_state("networkidle")
        d.pause(900)
        for label in ("Blacklist a supplier", "Supplier.blacklisted", "Open exposure"):
            node = page.get_by_text(label, exact=True).first
            if node.count():
                d.move(node)
                d.pause(1300)
        d.pause(800)
        video = page.video.path()
        context.close()
        browser.close()
    return Path(video)


def to_gif(video: Path, out: Path, width: int = 900, fps: int = 8) -> None:
    filters = f"fps={fps},scale={width}:-1:flags=lanczos"
    palette = video.with_suffix(".png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                    "-vf", f"{filters},palettegen=max_colors=128:stats_mode=diff", str(palette)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(palette), "-lavfi",
                    f"{filters} [x]; [x][1:v] paletteuse=dither=none:diff_mode=rectangle", str(out)],
                   check=True)


def main() -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed to turn the recording into a GIF")
    themes = sys.argv[1:] or ["light", "dark"]
    for theme in themes:
        server = make_console(scenario(), demo_users=[ALICE, BOB, CAROL], port=0, auditors=("cfo",))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with tempfile.TemporaryDirectory() as tmp:
            video = record(f"http://127.0.0.1:{server.server_address[1]}", theme, Path(tmp))
            out = OUT / f"demo-{theme}.gif"
            to_gif(video, out)
            print(f"wrote {out.name} ({out.stat().st_size / 1e6:.1f} MB)")
        server.shutdown()


if __name__ == "__main__":
    main()
