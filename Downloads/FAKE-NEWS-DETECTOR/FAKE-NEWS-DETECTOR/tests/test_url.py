import socket

import pytest

from app.services import url_service

ARTICLE_HTML = """<html><head><title>City council passes budget</title></head><body><nav>menu</nav><article>
<p>The city council announced on Tuesday that the annual budget was approved after a long public hearing.</p>
<p>According to a spokesperson, the agency will publish the full report and survey data next month.</p>
</article><footer>footer</footer></body></html>"""


def fake_dns(ip):
    return lambda host, port, **kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]


@pytest.mark.parametrize("url", ["ftp://example.com/a", "file:///etc/passwd", "http://user:pw@example.com/", "http://example.com:8080/", "notaurl"])
def test_rejects_bad_schemes_ports_credentials(url, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("93.184.216.34"))
    with pytest.raises(url_service.UrlError):
        url_service.validate_url(url)


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "172.16.0.9", "::1", "0.0.0.0"])
def test_ssrf_private_addresses_blocked(ip, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns(ip))
    with pytest.raises(url_service.UrlError, match="private"):
        url_service.validate_url("http://internal.example.com/")


def test_extract_article():
    title, text = url_service.extract_article(ARTICLE_HTML)
    assert title == "City council passes budget" and "annual budget" in text and "menu" not in text


def test_extract_fails_on_empty_page():
    with pytest.raises(url_service.UrlError):
        url_service.extract_article("<html><body><p>hi</p></body></html>")


class FakeResp:
    def __init__(self, status=200, body=ARTICLE_HTML, headers=None):
        self.status_code, self._body, self.encoding = status, body.encode(), "utf-8"
        self.headers = headers or {"Content-Type": "text/html"}
        self.is_redirect = status in (301, 302)

    def iter_content(self, n):
        yield self._body

    def close(self):
        pass


def test_endpoint_with_mocked_fetch(client, auth, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("93.184.216.34"))
    monkeypatch.setattr(url_service.requests, "get", lambda *a, **k: FakeResp())
    r = client.post("/api/news/analyze-url", json={"url": "https://news.example.com/story"}, headers=auth)
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["source_type"] == "url" and d["source_verification"]["domain"] == "news.example.com" and d["source_verification"]["https"] is True


def test_redirect_to_internal_address_blocked(client, auth, monkeypatch):
    calls = {"n": 0}

    def dns(host, port, **kw):
        ip = "93.184.216.34" if host == "news.example.com" else "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]

    def get(*a, **k):
        calls["n"] += 1
        return FakeResp(302, headers={"Location": "http://evil.internal/admin"})

    monkeypatch.setattr(socket, "getaddrinfo", dns)
    monkeypatch.setattr(url_service.requests, "get", get)
    r = client.post("/api/news/analyze-url", json={"url": "https://news.example.com/x"}, headers=auth)
    assert r.status_code == 422 and "private" in r.json()["detail"] and calls["n"] == 1


def test_non_html_and_error_status(client, auth, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("93.184.216.34"))
    monkeypatch.setattr(url_service.requests, "get", lambda *a, **k: FakeResp(headers={"Content-Type": "application/pdf"}))
    assert client.post("/api/news/analyze-url", json={"url": "https://a.example.com/f"}, headers=auth).status_code == 422
    monkeypatch.setattr(url_service.requests, "get", lambda *a, **k: FakeResp(status=404))
    assert client.post("/api/news/analyze-url", json={"url": "https://a.example.com/f"}, headers=auth).status_code == 422
