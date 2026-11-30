import pytest

from app.application import regulator_feed_service
from app.application.regulator_feed_service import RegulatorFeedService
from app.core.exceptions import RegulatorFeedError


def test_poll_requires_feeds_to_be_configured() -> None:
    with pytest.raises(RegulatorFeedError, match="No regulator RSS feeds"):
        RegulatorFeedService({}).poll()


def test_poll_rejects_non_regulator_hosts_before_requesting() -> None:
    service = RegulatorFeedService({"RBI": "https://example.com/feed.xml"})

    with pytest.raises(RegulatorFeedError, match="approved regulator domain"):
        service.poll()


def test_poll_parses_rss_entries_from_configured_regulator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeResponse:
        content = (
            b"<rss><channel><item><title>New circular</title>"
            b"<link>https://rbi.org.in/circular/1</link>"
            b"<pubDate>Sun, 29 Nov 2026 10:00:00 GMT</pubDate></item></channel></rss>"
        )

        def raise_for_status(self) -> None:
            return None

    monkeypatch.setattr(
        regulator_feed_service.httpx,
        "get",
        lambda *_args, **_kwargs: FakeResponse(),
    )
    service = RegulatorFeedService({"RBI": "https://rbi.org.in/feed.xml"})

    updates = service.poll()

    assert updates == [
        {
            "regulator": "RBI",
            "title": "New circular",
            "link": "https://rbi.org.in/circular/1",
            "published": "Sun, 29 Nov 2026 10:00:00 GMT",
        }
    ]
