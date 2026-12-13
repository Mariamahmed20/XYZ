import re
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "BLIND-SPOT-research-prototype/1.0 (evidence review required)"}

def fetch_page(url: str) -> dict:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Only valid http/https URLs are allowed")
    response = requests.get(url, headers=HEADERS, timeout=18)
    response.raise_for_status()
    if "text/html" not in response.headers.get("content-type", ""):
        raise ValueError("This first version supports HTML pages only; PDFs need a separate parser")
    soup = BeautifulSoup(response.text, "html.parser")
    for node in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        node.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else parsed.netloc
    text = "\n".join(p.get_text(" ", strip=True) for p in soup.find_all(["p", "li"]) if p.get_text(strip=True))
    text = re.sub(r"\n{2,}", "\n", text)
    # Extraction is deliberately a suggestion, never a verified fact.
    numbers = re.findall(r"(?<!\w)\d[\d,]*(?:\.\d+)?\s*(?:million|مليون)?", text, flags=re.I)
    return {"title": title[:240], "text": text[:25000], "number_candidates": numbers[:30], "publisher": parsed.netloc}
