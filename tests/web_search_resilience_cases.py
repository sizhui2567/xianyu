import requests

from app.services.ai_reply_engine import AIReplyEngine


class _FakeResponse:
    def __init__(self, text: str, status_code: int = 200):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"status={self.status_code}")


def test_perform_web_search_retries_after_connection_reset(monkeypatch):
    engine = AIReplyEngine()
    call_urls = []

    rss_xml = """
    <rss><channel>
      <item><title>T1</title><link>https://example.com/1</link><description>D1</description></item>
    </channel></rss>
    """

    def fake_get(url, params=None, headers=None, timeout=None):
        call_urls.append(url)
        if len(call_urls) == 1:
            raise requests.exceptions.ConnectionError("connection reset")
        return _FakeResponse(rss_xml, 200)

    monkeypatch.setattr("app.services.ai_reply_engine.requests.get", fake_get)

    results = engine.perform_web_search("test query", top_k=3, timeout_sec=3)

    assert len(results) == 1
    assert results[0]["title"] == "T1"
    assert len(call_urls) >= 2


def test_perform_web_search_returns_empty_when_all_attempts_fail(monkeypatch):
    engine = AIReplyEngine()
    call_count = 0

    def fake_get(url, params=None, headers=None, timeout=None):
        nonlocal call_count
        call_count += 1
        raise requests.exceptions.ConnectionError("always fail")

    monkeypatch.setattr("app.services.ai_reply_engine.requests.get", fake_get)

    results = engine.perform_web_search("test query", top_k=3, timeout_sec=3)

    assert results == []
    assert call_count >= 1
