"""Full-text mining for external literature sources.

Everything the rest of the literature pipeline classifies is currently built from
an abstract alone (see the ``evidence_text``/``source_text`` fields the retrievers
in ``literature_retrieval.py`` populate). This module adds a second, strictly
additive tier: for a bounded set of the most relevant candidates per claim, fetch
the source's full text and hand a much longer excerpt to the same classifier that
otherwise only ever sees an abstract -- so a source's actual reported finding, not
just its abstract-level gloss, can inform relationship classification and the
"what this source found" summary the review shows the reader.

This module originally targeted Europe PMC's ``fullTextXML`` REST endpoint. Live
testing against real, currently-retrieved articles -- including one Europe PMC
itself flags ``isOpenAccess: Y`` -- showed that endpoint is never actually offered
for the articles this pipeline retrieves: Europe PMC's own ``fullTextUrlList``
never lists an XML format for them, only HTML and PDF renderings. The only
reliably-advertised, machine-fetchable format for an open-access Europe PMC
record is its PDF (``https://europepmc.org/articles/{pmcid}?pdf=render``), so
that is what this module downloads and extracts text from with PyMuPDF -- already
a project dependency, used the same way in ``pdf_parser.py`` for the paper under
review.

Design constraints this module is written to satisfy:
  - Best-effort only. Any network failure, download failure, or unparseable PDF
    degrades silently back to abstract-only behavior -- it must never raise out
    of the retrieval pipeline.
  - Only worth attempting for sources Europe PMC itself flags open access; a
    subscription-required record's PDF will not be publicly downloadable, so the
    caller (see ``literature_context._enrich_with_full_text``) skips those rather
    than spending a request on a fetch that cannot succeed.
  - Every network call is injectable (a ``get_bytes`` callable) so behavior can be
    unit-tested against fixture PDF bytes without touching a network.
"""
from __future__ import annotations

import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    import pymupdf
except ModuleNotFoundError:
    import fitz as pymupdf

EUROPEPMC_PDF_URL = "https://europepmc.org/articles/{pmcid}?pdf=render"

# A successful download that yields implausibly little text is almost always a
# paywall/interstitial page rather than the article -- treat it as a failure
# rather than polluting evidence_text with noise.
MIN_USABLE_TEXT_CHARS = 200


class FullTextFetcher:
    """Fetches and caches full text extracted from an open-access article's PDF.

    All network access is funneled through ``_get_bytes`` so tests can inject a
    fake transport without monkeypatching urllib globally.
    """

    def __init__(self, cache=None, timeout=25, get_bytes=None):
        self.cache = cache
        self.timeout = timeout
        self._get_bytes = get_bytes or self._urlopen_bytes
        self.last_request = 0.0

    def _urlopen_bytes(self, url):
        time.sleep(max(0.0, 0.34 - (time.monotonic() - self.last_request)))
        request = Request(url, headers={"User-Agent": "ScientificPaperAI/0.1 (mailto:" + os.getenv("NCBI_EMAIL", "unspecified@example.invalid") + ")"})
        with urlopen(request, timeout=self.timeout) as response:
            self.last_request = time.monotonic()
            return response.read(), response.headers.get("Content-Type", "")

    def fetch_full_text(self, pmcid, body_char_limit=20000):
        """Return ``{"body_text": ...}`` extracted from an open-access article's
        PDF, or None on any failure (no PMCID, network error, not actually a
        PDF, or a PDF that yields no usable text).
        """
        if not pmcid:
            return None
        pmcid = pmcid if str(pmcid).upper().startswith("PMC") else "PMC" + str(pmcid)
        cached = self.cache.get("EuropePMCFullText", "pdfText", {"pmcid": pmcid}) if self.cache else None
        if cached is not None:
            text = cached.get("text", "")
            return {"body_text": text} if text else None
        url = EUROPEPMC_PDF_URL.format(pmcid=pmcid)
        try:
            raw, content_type = self._get_bytes(url)
        except (HTTPError, URLError, TimeoutError, OSError):
            if self.cache:
                self.cache.put("EuropePMCFullText", "pdfText", {"pmcid": pmcid}, {"text": ""})
            return None
        if not content_type.casefold().startswith("application/pdf") and not raw[:5] == b"%PDF-":
            if self.cache:
                self.cache.put("EuropePMCFullText", "pdfText", {"pmcid": pmcid}, {"text": ""})
            return None
        try:
            document = pymupdf.open(stream=raw, filetype="pdf")
            text = " ".join(page.get_text("text") for page in document).strip()
            document.close()
        except Exception:
            text = ""
        if len(text) < MIN_USABLE_TEXT_CHARS:
            text = ""
        text = text[:body_char_limit]
        if self.cache:
            self.cache.put("EuropePMCFullText", "pdfText", {"pmcid": pmcid}, {"text": text})
        return {"body_text": text} if text else None
