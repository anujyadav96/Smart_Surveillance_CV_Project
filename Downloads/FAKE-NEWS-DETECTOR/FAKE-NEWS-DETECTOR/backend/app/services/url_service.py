"""Fetch a news page safely (SSRF-protected) and extract readable text."""
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 3
TIMEOUT = 8
HEADERS = {"User-Agent": "FakeNewsDetectorBot/1.0 (+student project)", "Accept": "text/html,application/xhtml+xml"}


class UrlError(ValueError):
    pass


def _is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    return not (addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_multicast
                or addr.is_reserved or addr.is_unspecified)


def validate_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise UrlError("Only http and https URLs are allowed.")
    if not parsed.hostname:
        raise UrlError("The URL has no host name.")
    if parsed.username or parsed.password:
        raise UrlError("URLs with embedded credentials are not allowed.")
    if parsed.port not in (None, 80, 443):
        raise UrlError("Only the standard web ports (80 and 443) are allowed.")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise UrlError("The host name could not be resolved.")
    for info in infos:
        if not _is_public_ip(info[4][0]):
            raise UrlError("This address points to a private or internal network and is blocked.")
    return parsed.geturl()


def fetch_html(url: str) -> tuple[str, str]:
    """Return (final_url, html). Redirects are followed manually so every hop is validated."""
    current = validate_url(url)
    for _ in range(MAX_REDIRECTS + 1):
        try:
            resp = requests.get(current, headers=HEADERS, timeout=TIMEOUT, allow_redirects=False, stream=True)
        except requests.RequestException:
            raise UrlError("Could not download the page. Check the link and try again.")
        if resp.is_redirect or resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location")
            resp.close()
            if not location:
                raise UrlError("The page redirected without a destination.")
            current = validate_url(urljoin(current, location))
            continue
        if resp.status_code != 200:
            resp.close()
            raise UrlError(f"The site responded with status {resp.status_code}.")
        ctype = resp.headers.get("Content-Type", "")
        if "html" not in ctype and "text" not in ctype:
            resp.close()
            raise UrlError("The link does not point to a web page.")
        chunks, size = [], 0
        for chunk in resp.iter_content(8192):
            size += len(chunk)
            if size > MAX_BYTES:
                resp.close()
                raise UrlError("The page is too large to analyse.")
            chunks.append(chunk)
        resp.close()
        enc = resp.encoding or "utf-8"
        return current, b"".join(chunks).decode(enc, errors="replace")
    raise UrlError("Too many redirects.")


def extract_article(html: str) -> tuple[str, str]:
    """Return (title, article_text)."""
    soup = BeautifulSoup(html, "html.parser")
    og = soup.find("meta", property="og:title")
    title = (og.get("content") if og and og.get("content") else (soup.title.string if soup.title and soup.title.string else "")).strip()
    for tag in soup(["script", "style", "nav", "footer", "aside", "form", "noscript", "header"]):
        tag.decompose()
    container = soup.find("article") or soup.body or soup
    paras = [p.get_text(" ", strip=True) for p in container.find_all("p")]
    paras = [p for p in paras if len(p) >= 40]
    text = "\n".join(paras)
    if len(text) < 100:
        raise UrlError("Could not extract readable article text from this page.")
    return title, text[:50000]


def fetch_article(url: str) -> dict:
    final_url, html = fetch_html(url)
    title, text = extract_article(html)
    parsed = urlparse(final_url)
    return {"url": final_url, "domain": parsed.hostname, "https": parsed.scheme == "https", "title": title, "text": text}
