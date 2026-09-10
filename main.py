import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://www.gobilda.com"

# Top-level categories to start crawling
START_URLS = [
    "https://www.gobilda.com/motion/",
    "https://www.gobilda.com/structure/",
    "https://www.gobilda.com/electronics/",
    "https://www.gobilda.com/hardware/",
]

# Base folder to save files
BASE_FOLDER = "models"

# Keep track of visited URLs to avoid loops
visited = set()

def sanitize_filename(name):
    # Replace characters invalid in filenames
    return name.replace("/", "-").replace("\\", "-").replace(":", "").replace("*", "")\
               .replace("?", "").replace('"', "").replace("<", "").replace(">", "").replace("|", "").strip()

def crawl_page(url):
    if url in visited:
        return
    visited.add(url)

    print(f"Crawling: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        print(f"Failed to fetch {url}")
        return

    soup = BeautifulSoup(resp.text, "html.parser")

    # Find all product links (catalog pages)
    product_links = soup.select("li.product a")
    if product_links:
        for a in product_links:
            link = urljoin(BASE_URL, a.get("href"))
            crawl_page(link)
        return  # no STEP file on catalog pages

    # We are on a product page
    step_file = soup.select_one("a.ext-zip")
    if not step_file:
        return
    step_url = urljoin(BASE_URL, step_file.get("href"))

    # Get product name
    name_tag = soup.select_one("h1.productView-title")
    if not name_tag:
        return
    name = sanitize_filename(name_tag.text)

    # Extract breadcrumb categories from product page
    crumbs = soup.select("nav.breadcrumbs li.breadcrumb a")
    folders = [sanitize_filename(c.text) for c in crumbs if c.text.strip()]
    # Remove "Home" from breadcrumbs
    if folders and folders[0].lower() == "home":
        folders = folders[1:]
    # If no breadcrumbs found, fallback
    if not folders:
        folders = ["Uncategorized"]

    folder_path = os.path.join(BASE_FOLDER, *folders)
    os.makedirs(folder_path, exist_ok=True)

    filename = f"{name}.step"
    filepath = os.path.join(folder_path, filename)

    # Download the STEP file
    try:
        r = requests.get(step_url, stream=True)
        r.raise_for_status()
        with open(filepath, "wb") as f:
            for chunk in r.iter_content(1024):
                f.write(chunk)
        print(f"Downloaded: {filepath}")
    except Exception as e:
        print(f"Failed to download {step_url}: {e}")

if __name__ == "__main__":
    for start_url in START_URLS:
        crawl_page(start_url)
