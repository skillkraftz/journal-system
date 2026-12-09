"""The `previews` command: regenerate everything in `previews/`.

One PNG per page type at final size (`page-<type>.png`), a contact sheet and
the cover spread of every recipe (`<book>-contact-sheet.png`,
`<book>-cover.png`) and the two calibration sheets. Run it in every change
that touches a design, so the previews are never stale.
"""
import datetime as dt
import shutil
import tempfile
from pathlib import Path

from . import book as books
from . import calendars
from . import recipe as recipes
from .calibration import write_calibration
from .config import RECIPE_DIR, Settings
from .draw import Draw
from .page import PageBox, PageContext
from .pagetypes import PAGE_TYPES, draw_page_number, get_page_type
from .preview import save_pages

SAMPLE_YEAR, SAMPLE_MONTH = 2026, 10
SAMPLE_DAY = dt.date(2026, 10, 26)           # a Monday
SAMPLE_WEEK_SUNDAY = dt.date(2026, 6, 28)    # a week that spans two months
# page types that sit inside a book (and so carry a page number and header)
INTERIOR = {"lined", "dots", "week", "daily", "week_reflection", "month_review",
            "questions", "idea"}
SAMPLE_NUMBER = 13                           # odd: a right-hand page
DPI = 200
OWNED = ("page-*.png", "*-contact-sheet.png", "*-cover.png", "calibration-*.png")


def _sample_book(s: Settings) -> tuple:
    """The monthly journal's pages, for the page type that indexes a book."""
    return recipes.build_book(recipes.load_recipe("monthly"), s, SAMPLE_YEAR, SAMPLE_MONTH).pages


def _sample_context(name: str, s: Settings) -> PageContext:
    date = SAMPLE_WEEK_SUNDAY if name in ("week", "week_reflection") else SAMPLE_DAY
    week = calendars.week_number(SAMPLE_WEEK_SUNDAY) if name in ("week", "week_reflection") else None
    params = {"label": "NOTES"} if name == "lined" else {}
    return PageContext(SAMPLE_NUMBER, s.book_pages, s, params, date,
                       SAMPLE_YEAR, SAMPLE_MONTH, week, _sample_book(s) if name == "page_index" else ())


def render_page_type(name: str, s: Settings, tmp: Path, out: Path) -> Path:
    """One page type at final size, as a right-hand page."""
    ctx, box = _sample_context(name, s), PageBox(s, True)
    pdf = tmp / f"{name}.pdf"
    d = Draw(pdf, s.page_w, s.page_h, s)
    get_page_type(name)(d, box, ctx)
    if name in INTERIOR:
        draw_page_number(d, box, ctx)
    d.next_page()
    d.save()
    [png] = save_pages(pdf, tmp, name, dpi=DPI)
    shutil.move(png, out)
    return out


def write_previews(out_dir: Path, s: Settings, recipe_dir: Path = RECIPE_DIR) -> list[Path]:
    """Render fresh previews into a temp folder, then swap them in: only this
    command's own files (OWNED) are replaced, and a failed render changes
    nothing. Returns what was written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        stage = Path(t) / "stage"
        stage.mkdir()
        _render_all(stage, s, recipe_dir, Path(t))
        for pattern in OWNED:
            for old in out_dir.glob(pattern):
                old.unlink()
        written = []
        for png in sorted(stage.glob("*.png")):
            shutil.move(png, out_dir / png.name)
            written.append(out_dir / png.name)
    return written


def _render_all(out_dir: Path, s: Settings, recipe_dir: Path, tmp: Path) -> None:
    for name in sorted(PAGE_TYPES):
        if name != "blank":
            render_page_type(name, s, tmp, out_dir / f"page-{name}.png")
    for name, r in recipes.list_recipes(recipe_dir).items():
        book = recipes.build_book(r, s, SAMPLE_YEAR if "year" in r.needs else None,
                                  SAMPLE_MONTH if "month" in r.needs else None)
        folder = tmp / name
        books.build_book(book, folder, s)
        for src, dst in (("preview.png", "contact-sheet"), ("cover.png", "cover")):
            shutil.copy(folder / src, out_dir / f"{name}-{dst}.png")
    first, second = write_calibration(tmp / "calibration", s)
    for pdf, side in ((first, "front"), (second, "back")):
        [png] = save_pages(pdf, tmp, f"calibration-{side}", dpi=DPI)
        shutil.move(png, out_dir / f"calibration-{side}.png")
