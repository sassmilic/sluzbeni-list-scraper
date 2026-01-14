import argparse
import os
from pathlib import Path
from typing import Iterable, Optional

import pytesseract
from PIL import Image


DEFAULT_IMAGES_DIR = Path("sluzbenilist_images")
DEFAULT_OUTPUT_DIR = Path("sluzbenilist_text")


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def iter_images(images_dir: Path) -> Iterable[Path]:
    """Yield image files in a stable (alphabetical) order."""
    return sorted(
        p
        for p in images_dir.glob("*")
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff"}
    )


def ocr_image(
    image_path: Path,
    lang: str,
    psm: int,
    oem: int,
) -> Optional[str]:
    """
    Run OCR on a single image and return extracted text, or None on failure.
    """
    try:
        with Image.open(image_path) as img:
            # Convert to grayscale to help OCR and ensure consistent mode.
            gray = img.convert("L")
            config = f"--psm {psm} --oem {oem}"
            return pytesseract.image_to_string(gray, lang=lang, config=config)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[!] Failed OCR on {image_path.name}: {exc}")
        return None


def save_text(text_path: Path, content: str) -> None:
    text_path.write_text(content, encoding="utf-8")


def process_all(
    images_dir: Path,
    output_dir: Path,
    lang: str,
    psm: int,
    oem: int,
    overwrite: bool,
) -> None:
    ensure_dir(output_dir)

    images = list(iter_images(images_dir))
    if not images:
        print(f"[!] No images found in {images_dir}")
        return

    print(f"Found {len(images)} images in {images_dir}")
    for idx, image_path in enumerate(images, start=1):
        page_name = image_path.stem
        text_path = output_dir / f"{page_name}.txt"

        if text_path.exists() and not overwrite:
            print(f"[{idx}/{len(images)}] Skipping existing {text_path.name}")
            continue

        print(f"[{idx}/{len(images)}] OCR {image_path.name} ...", end="", flush=True)
        text = ocr_image(image_path, lang=lang, psm=psm, oem=oem)
        if text is None:
            print(" failed")
            continue

        save_text(text_path, text)
        print(f" saved -> {text_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OCR sluzbenilist scanned pages to text files.")
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=DEFAULT_IMAGES_DIR,
        help="Directory containing downloaded images.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory to store extracted text files.",
    )
    parser.add_argument(
        "--lang",
        default="srp_latn+srp+hrv+eng",
        help="Tesseract language codes (combined with '+').",
    )
    parser.add_argument(
        "--psm",
        type=int,
        default=6,
        help="Tesseract Page Segmentation Mode (PSM). 6 is good for blocks of text.",
    )
    parser.add_argument(
        "--oem",
        type=int,
        default=3,
        help="Tesseract OCR Engine Mode (OEM). 3 lets Tesseract decide.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        default=False,
        help="Overwrite existing text files instead of skipping.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    process_all(
        images_dir=args.images_dir,
        output_dir=args.output_dir,
        lang=args.lang,
        psm=args.psm,
        oem=args.oem,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()

