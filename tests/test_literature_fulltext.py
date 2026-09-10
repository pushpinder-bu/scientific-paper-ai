from pathlib import Path

from app.literature_fulltext import FullTextFetcher


def _minimal_pdf_bytes(text=None):
    """A small PDF PyMuPDF can open, containing the given text.

    Real article text comfortably clears MIN_USABLE_TEXT_CHARS, so the fixture
    default does too. insert_text does not wrap, so longer text is paginated in
    fixed-size chunks via insert_textbox rather than clipped at the page edge.
    """
    import pymupdf
    if text is None:
        text = ("Loss of KMT2D disrupts chromatin accessibility at enhancer regions in neural "
                "progenitors, with decoupled cell-cycle timing relative to controls. ") * 3
    document = pymupdf.open()
    chunk_size = 700
    chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)] or [""]
    for chunk in chunks:
        page = document.new_page()
        rect = pymupdf.Rect(36, 36, page.rect.width - 36, page.rect.height - 36)
        page.insert_textbox(rect, chunk, fontsize=9)
    raw = document.tobytes()
    document.close()
    return raw


class _FakeCache:
    def __init__(self):
        self.store = {}

    def get(self, provider, operation, params):
        return self.store.get((provider, operation, tuple(sorted(params.items()))))

    def put(self, provider, operation, params, payload):
        self.store[(provider, operation, tuple(sorted(params.items())))] = payload


def test_fetch_full_text_returns_none_without_a_pmcid():
    fetcher = FullTextFetcher(get_bytes=lambda url: (b"should not be called", "application/pdf"))
    assert fetcher.fetch_full_text(None) is None
    assert fetcher.fetch_full_text("") is None


def test_fetch_full_text_degrades_to_none_on_network_error():
    def raise_error(url):
        raise OSError("network unavailable")

    fetcher = FullTextFetcher(get_bytes=raise_error)
    assert fetcher.fetch_full_text("PMC1234567") is None


def test_fetch_full_text_requests_the_open_access_pdf_render_url():
    seen = []

    def fake_get_bytes(url):
        seen.append(url)
        return _minimal_pdf_bytes(), "application/pdf"

    fetcher = FullTextFetcher(get_bytes=fake_get_bytes)
    fetcher.fetch_full_text("PMC1234567")
    assert seen == ["https://europepmc.org/articles/PMC1234567?pdf=render"]


def test_fetch_full_text_extracts_pdf_text_and_caches_it():
    calls = []

    def fake_get_bytes(url):
        calls.append(url)
        return _minimal_pdf_bytes(), "application/pdf"

    cache = _FakeCache()
    fetcher = FullTextFetcher(cache=cache, get_bytes=fake_get_bytes)
    parsed = fetcher.fetch_full_text("PMC1234567")
    assert "chromatin accessibility" in parsed["body_text"]
    assert len(calls) == 1
    # A second call for the same PMCID should hit the cache, not the network again.
    fetcher.fetch_full_text("PMC1234567")
    assert len(calls) == 1


def test_fetch_full_text_rejects_a_non_pdf_response():
    def fake_get_bytes(url):
        return b"<html>paywalled, please subscribe</html>", "text/html"

    fetcher = FullTextFetcher(get_bytes=fake_get_bytes)
    assert fetcher.fetch_full_text("PMC1234567") is None


def test_fetch_full_text_rejects_implausibly_short_text_as_a_likely_interstitial():
    def fake_get_bytes(url):
        return _minimal_pdf_bytes("Please sign in."), "application/pdf"

    fetcher = FullTextFetcher(get_bytes=fake_get_bytes)
    assert fetcher.fetch_full_text("PMC1234567") is None


def test_fetch_full_text_normalizes_a_bare_numeric_id_with_the_pmc_prefix():
    seen = []

    def fake_get_bytes(url):
        seen.append(url)
        return _minimal_pdf_bytes(), "application/pdf"

    fetcher = FullTextFetcher(get_bytes=fake_get_bytes)
    fetcher.fetch_full_text("1234567")
    assert seen == ["https://europepmc.org/articles/PMC1234567?pdf=render"]


def test_fetch_full_text_truncates_to_the_body_char_limit():
    def fake_get_bytes(url):
        return _minimal_pdf_bytes("word " * 2000), "application/pdf"

    fetcher = FullTextFetcher(get_bytes=fake_get_bytes)
    parsed = fetcher.fetch_full_text("PMC1234567", body_char_limit=50)
    assert parsed is not None
    assert len(parsed["body_text"]) <= 50
