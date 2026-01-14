import base64
import os
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.sluzbenilist.me/propisi/4D8EBE72-B633-4752-A52E-BECE3045BFFD"
OUTPUT_DIR = "sluzbenilist_images"
TOTAL_PAGES = 678


def ensure_output_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def fetch_page_html(page_number: int) -> str:
    url = f"{BASE_URL}?page={page_number}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.text


def extract_main_image_data(html: str) -> Optional[tuple[str, bytes]]:
    """
    Extract the main scanned document image from a single page.

    The site embeds the image as a data URL, e.g.:
    <img src="data:image/jpeg;base64,.....">

    Returns:
        (extension, binary_data) or None if not found.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Heuristic: first <img> whose src starts with "data:image/"
    img_tag = soup.find("img", src=lambda s: isinstance(s, str) and s.startswith("data:image/"))
    if not img_tag:
        return None

    src = img_tag["src"]
    if not src.startswith("data:image/"):
        return None

    # data URL format: data:image/jpeg;base64,XXXX
    header, _, b64_data = src.partition(",")
    if not b64_data:
        return None

    # Determine extension from MIME type
    mime = header.split(";")[0]  # e.g. "data:image/jpeg"
    mime_main = mime.split(":")[1] if ":" in mime else "image/jpeg"
    ext = {
        "image/jpeg": "jpg",
        "image/jpg": "jpg",
        "image/png": "png",
        "image/gif": "gif",
        "image/webp": "webp",
    }.get(mime_main, "bin")

    try:
        image_bytes = base64.b64decode(b64_data)
    except Exception:
        return None

    return ext, image_bytes


def save_image(page_number: int, ext: str, image_bytes: bytes, output_dir: str) -> str:
    filename = f"sluzbenilist_page_{page_number:04d}.{ext}"
    filepath = os.path.join(output_dir, filename)
    with open(filepath, "wb") as f:
        f.write(image_bytes)
    return filepath


def scrape_all_pages(
    start_page: int = 1,
    end_page: int = TOTAL_PAGES,
    delay_seconds: float = 0.5,
) -> None:
    ensure_output_dir(OUTPUT_DIR)

    for page in range(start_page, end_page + 1):
        try:
            print(f"Fetching page {page}/{end_page}...")
            html = fetch_page_html(page)
            result = extract_main_image_data(html)

            if not result:
                print(f"  [!] No embedded main image found on page {page}")
                continue

            ext, image_bytes = result
            path = save_image(page, ext, image_bytes, OUTPUT_DIR)
            print(f"  Saved image to: {path}")
        except requests.HTTPError as e:
            print(f"  [HTTP error] Page {page}: {e}")
        except requests.RequestException as e:
            print(f"  [Request exception] Page {page}: {e}")
        except Exception as e:
            print(f"  [Unexpected error] Page {page}: {e}")

        # Be polite to the server
        if delay_seconds > 0 and page < end_page:
            time.sleep(delay_seconds)


if __name__ == "__main__":
    # Scrape all 678 pages by default
    scrape_all_pages()

