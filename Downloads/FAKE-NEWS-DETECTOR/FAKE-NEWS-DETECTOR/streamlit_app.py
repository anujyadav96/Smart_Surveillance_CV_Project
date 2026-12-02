from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import requests
import streamlit as st
from bs4 import BeautifulSoup

from ml_model.predict import ModelNotTrainedError, Predictor


@st.cache_resource
def load_predictor() -> Predictor:
    return Predictor()


def is_public_host(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname
    if host.lower() in {"localhost"} or host.endswith(".localhost"):
        return False
    try:
        addresses = socket.getaddrinfo(host, None)
        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        return True
    except socket.gaierror:
        return False


def fetch_article(url: str) -> tuple[str, str]:
    if not is_public_host(url):
        raise ValueError("Private or invalid URLs are not allowed.")

    response = requests.get(url, timeout=12, allow_redirects=True)
    response.raise_for_status()
    final_url = response.url
    if not is_public_host(final_url):
        raise ValueError("Redirected to a private or invalid URL.")

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    headline = soup.find("h1")
    headline_text = headline.get_text(" ", strip=True) if headline else title

    candidates = soup.select("article p, main p, [role='article'] p")
    paragraphs = [p.get_text(" ", strip=True) for p in candidates]
    body = "\n".join(p for p in paragraphs if len(p) > 40)
    if not body:
        body = soup.get_text(" ", strip=True)
    return headline_text, body[:50000]


st.set_page_config(page_title="Fake News Detector", page_icon="F", layout="wide")
st.title("Fake News Detector")
st.caption("Writing-pattern classification. This model does not verify facts or replace credible reporting.")

try:
    predictor = load_predictor()
except ModelNotTrainedError:
    st.error("The ML model is missing. Train it with ml_model/train.py before deployment.")
    st.stop()

tab_text, tab_url = st.tabs(["Analyze text", "Analyze URL"])

with tab_text:
    headline = st.text_input("Headline (optional)")
    article_text = st.text_area("Article text", height=220)
    if st.button("Analyze news", type="primary", use_container_width=True):
        combined = f"{headline.strip()} {article_text.strip()}".strip()
        if len(combined) < 10:
            st.warning("Enter a headline or article text.")
        else:
            try:
                result = predictor.predict(combined)
                st.subheader(result["prediction"])
                st.progress(min(result["confidence"] / 100, 1.0), text=f"Model confidence: {result['confidence']}%")
                st.write({
                    "Likely real": result["probabilities"]["real"],
                    "Likely fake": result["probabilities"]["fake"],
                    "Model": f"{result['model_name']} ({result['model_version']})",
                })
                if result["keywords"]:
                    st.write("Influential terms")
                    st.dataframe(
                        {
                            "Term": [item["word"] for item in result["keywords"]],
                            "Direction": [item["direction"] for item in result["keywords"]],
                            "Weight": [item["weight"] for item in result["keywords"]],
                        },
                        hide_index=True,
                        use_container_width=True,
                    )
            except ValueError as exc:
                st.error(str(exc))

with tab_url:
    url = st.text_input("Article URL")
    if st.button("Analyze URL", type="primary", use_container_width=True):
        if not url.strip():
            st.warning("Enter an article URL.")
        else:
            try:
                headline, body = fetch_article(url.strip())
                if len(body.strip()) < 10:
                    st.error("No usable article text was found.")
                else:
                    result = predictor.predict(f"{headline} {body}")
                    st.subheader(result["prediction"])
                    st.progress(min(result["confidence"] / 100, 1.0), text=f"Model confidence: {result['confidence']}%")
                    st.write({
                        "Source": urlparse(url).netloc,
                        "Likely real": result["probabilities"]["real"],
                        "Likely fake": result["probabilities"]["fake"],
                        "Model": f"{result['model_name']} ({result['model_version']})",
                    })
            except (requests.RequestException, ValueError) as exc:
                st.error(f"Could not analyze URL: {exc}")
