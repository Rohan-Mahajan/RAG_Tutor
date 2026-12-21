"""OCR for scanned pages (spec Phase 1, step 3).

Order:
1. Rasterize one page with PyMuPDF (200-300 DPI, grayscale) and free it.
2. Run Tesseract. For table-like pages also try --psm 6 and keep the best.
3. Measure quality: word count and mean confidence (image_to_data).
4. If quality is poor (mean confidence < 60 or too few words), send the page
   image to Gemini vision with GEMINI_MODEL_FAST. Only when GEMINI_API_KEY is set.
5. Store the source as native, ocr_tesseract or ocr_gemini.
6. Cache by (file hash, page, options) so a retry never pays twice.

Tesseract is free and has no quota, so it is always tried first.
The page image is held for one page only (worker RAM limit is 512 MB).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

SOURCE_NATIVE = "native"
SOURCE_TESSERACT = "ocr_tesseract"
SOURCE_GEMINI = "ocr_gemini"

DEFAULT_DPI = 200
MIN_OCR_WORDS = 5
DEFAULT_MIN_CONFIDENCE = 60.0
OCR_CACHE_SUBDIR = Path(".cache") / "ocr"

_GEMINI_PROMPT = (
    "Transcribe all text on this scanned book page exactly as printed. "
    "Keep table rows on one line, with columns separated by ' | '. "
    "Do not add notes, comments or markdown fences. Return plain text only."
)


@dataclass
class OcrResult:
    text: str
    source: str
    words: int
    mean_confidence: float | None
    psm: int | None
    dpi: int
    seconds: float
    cached: bool
    gemini_calls: int
    poor: bool
    note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def worker_root() -> Path:
    return Path(__file__).resolve().parents[2]


def cache_dir() -> Path:
    configured = os.environ.get("OCR_CACHE_DIR", "").strip()
    path = Path(configured) if configured else worker_root() / OCR_CACHE_SUBDIR
    path.mkdir(parents=True, exist_ok=True)
    return path


def ocr_dpi() -> int:
    raw = os.environ.get("OCR_DPI", "").strip()
    try:
        value = int(raw) if raw else DEFAULT_DPI
    except ValueError:
        value = DEFAULT_DPI
    return min(300, max(150, value))


def min_confidence() -> float:
    raw = os.environ.get("OCR_MIN_CONFIDENCE", "").strip()
    try:
        return float(raw) if raw else DEFAULT_MIN_CONFIDENCE
    except ValueError:
        return DEFAULT_MIN_CONFIDENCE


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def configure_tesseract() -> str:
    """Point pytesseract at TESSERACT_CMD when it is set. Return the command."""
    import pytesseract

    configured = os.environ.get("TESSERACT_CMD", "").strip()
    if configured:
        pytesseract.pytesseract.tesseract_cmd = configured
        return configured
    return pytesseract.pytesseract.tesseract_cmd


def tesseract_available() -> bool:
    command = configure_tesseract()
    return shutil.which(command) is not None or Path(command).is_file()


def rasterize_page(page, dpi: int) -> tuple[bytes, object]:
    """Render one page to PNG bytes and a PIL image. Holds one page only."""
    import pymupdf
    from PIL import Image

    pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
    png = pixmap.tobytes("png")
    del pixmap
    image = Image.open(io.BytesIO(png))
    image.load()
    return png, image


def _run_tesseract_image(image: object, lang: str, psm: int) -> tuple[str, int, float]:
    import pytesseract
    from pytesseract import Output

    config = f"--psm {psm}"
    text = pytesseract.image_to_string(image, lang=lang, config=config)
    data = pytesseract.image_to_data(image, lang=lang, config=config, output_type=Output.DICT)
    confidences: list[float] = []
    words = 0
    for word, conf in zip(data.get("text", []), data.get("conf", []), strict=False):
        if not str(word).strip():
            continue
        try:
            value = float(conf)
        except (TypeError, ValueError):
            continue
        if value < 0:
            continue
        words += 1
        confidences.append(value)
    mean_conf = round(sum(confidences) / len(confidences), 1) if confidences else 0.0
    return text.strip(), words, mean_conf


def _cache_path(file_hash: str, page_no: int, key: str) -> Path:
    folder = cache_dir() / file_hash[:2]
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{file_hash}-p{page_no}-{key}.json"


def _cache_read(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _cache_write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _tesseract_cached(
    file_hash: str,
    page_no: int,
    image: object,
    psm: int,
    lang: str,
    dpi: int,
    use_cache: bool,
) -> dict:
    key = f"tess-dpi{dpi}-psm{psm}-{lang}"
    path = _cache_path(file_hash, page_no, key)
    if use_cache:
        cached = _cache_read(path)
        if cached is not None:
            return {**cached, "seconds": 0.0, "cached": True}

    started = time.perf_counter()
    text, words, mean_conf = _run_tesseract_image(image, lang, psm)
    seconds = round(time.perf_counter() - started, 2)
    data = {
        "engine": "tesseract",
        "text": text,
        "words": words,
        "mean_confidence": mean_conf,
        "psm": psm,
        "dpi": dpi,
        "seconds": seconds,
        "cached": False,
    }
    if use_cache:
        _cache_write(path, data)
    return data


def _run_gemini_vision(png: bytes, api_key: str) -> str:
    from google import genai
    from google.genai import types

    model = os.environ.get("GEMINI_MODEL_FAST", "").strip() or "gemini-3.5-flash-lite"
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=png, mime_type="image/png"),
            _GEMINI_PROMPT,
        ],
    )
    return (response.text or "").strip()


def _gemini_cached(
    file_hash: str, page_no: int, png: bytes, api_key: str, use_cache: bool
) -> tuple[dict, int]:
    """Return the cached (or fresh) Gemini result and the number of API calls."""
    path = _cache_path(file_hash, page_no, "gemini")
    if use_cache:
        cached = _cache_read(path)
        if cached is not None:
            return {**cached, "seconds": 0.0, "cached": True}, 0

    started = time.perf_counter()
    text = _run_gemini_vision(png, api_key)
    seconds = round(time.perf_counter() - started, 2)
    data = {"engine": "gemini", "text": text, "seconds": seconds, "cached": False}
    if use_cache:
        _cache_write(path, data)
    return data, 1


def gemini_vision_page(
    page,
    page_no: int,
    file_hash: str,
    *,
    dpi: int | None = None,
    use_cache: bool = True,
) -> OcrResult:
    """Transcribe one page with Gemini vision (table-heavy page route).

    Used when the text path fails on a table-heavy page. Raises when
    GEMINI_API_KEY is not set.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")
    dpi = dpi or ocr_dpi()
    started = time.perf_counter()
    png, _image = rasterize_page(page, dpi)
    gem, calls = _gemini_cached(file_hash, page_no, png, api_key, use_cache)
    text = gem["text"]
    return OcrResult(
        text=text,
        source=SOURCE_GEMINI,
        words=len(text.split()),
        mean_confidence=None,
        psm=None,
        dpi=dpi,
        seconds=round(time.perf_counter() - started, 2),
        cached=bool(gem.get("cached")),
        gemini_calls=calls,
        poor=not text,
        note="table-heavy page: used Gemini vision",
    )


def is_poor_quality(words: int, mean_conf: float | None) -> bool:
    """Poor OCR: too few words or mean confidence below the threshold."""
    if words < MIN_OCR_WORDS:
        return True
    if mean_conf is None:
        return False
    return mean_conf < min_confidence()


def ocr_page(
    page,
    page_no: int,
    file_hash: str,
    *,
    dpi: int | None = None,
    table_like: bool = False,
    use_gemini: bool = True,
    use_cache: bool = True,
    lang: str = "eng",
) -> OcrResult:
    """OCR one scanned page with Tesseract first, Gemini vision as fallback."""
    dpi = dpi or ocr_dpi()
    started = time.perf_counter()
    png, image = rasterize_page(page, dpi)
    have_tesseract = tesseract_available()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    can_gemini = use_gemini and bool(gemini_key)

    if not have_tesseract and not can_gemini:
        raise RuntimeError(
            "Tesseract is not installed and GEMINI_API_KEY is not set. "
            "Set TESSERACT_CMD, or install tesseract-ocr, or add the key."
        )

    gemini_calls = 0
    note = ""

    if have_tesseract:
        from app.ingest.tables import looks_table_like

        results = [_tesseract_cached(file_hash, page_no, image, 3, lang, dpi, use_cache)]
        best = results[0]
        # Table-like pages also try --psm 6 (single column of rows).
        if table_like or looks_table_like(best["text"]):
            results.append(_tesseract_cached(file_hash, page_no, image, 6, lang, dpi, use_cache))
            best = max(results, key=lambda r: r["words"] * r["mean_confidence"])

        if not is_poor_quality(best["words"], best["mean_confidence"]):
            return OcrResult(
                text=best["text"],
                source=SOURCE_TESSERACT,
                words=best["words"],
                mean_confidence=best["mean_confidence"],
                psm=best["psm"],
                dpi=dpi,
                seconds=round(time.perf_counter() - started, 2),
                cached=best["cached"],
                gemini_calls=0,
                poor=False,
            )

        if can_gemini:
            gem, calls = _gemini_cached(file_hash, page_no, png, gemini_key, use_cache)
            gemini_calls += calls
            if gem["text"]:
                return OcrResult(
                    text=gem["text"],
                    source=SOURCE_GEMINI,
                    words=len(gem["text"].split()),
                    mean_confidence=None,
                    psm=None,
                    dpi=dpi,
                    seconds=round(time.perf_counter() - started, 2),
                    cached=bool(gem.get("cached")),
                    gemini_calls=gemini_calls,
                    poor=False,
                    note=f"Tesseract poor (conf {best['mean_confidence']}), used Gemini",
                )
            note = "Tesseract poor and Gemini returned empty text; kept Tesseract"
        else:
            note = "Tesseract poor; Gemini fallback skipped (no GEMINI_API_KEY or disabled)"

        return OcrResult(
            text=best["text"],
            source=SOURCE_TESSERACT,
            words=best["words"],
            mean_confidence=best["mean_confidence"],
            psm=best["psm"],
            dpi=dpi,
            seconds=round(time.perf_counter() - started, 2),
            cached=best["cached"],
            gemini_calls=gemini_calls,
            poor=True,
            note=note,
        )

    # No Tesseract: go straight to Gemini vision.
    gem, calls = _gemini_cached(file_hash, page_no, png, gemini_key, use_cache)
    return OcrResult(
        text=gem["text"],
        source=SOURCE_GEMINI,
        words=len(gem["text"].split()),
        mean_confidence=None,
        psm=None,
        dpi=dpi,
        seconds=round(time.perf_counter() - started, 2),
        cached=bool(gem.get("cached")),
        gemini_calls=calls,
        poor=not gem["text"],
        note="Tesseract not installed, used Gemini first",
    )
