from urllib.parse import urlparse
from xml.etree import ElementTree

import httpx

from app.core.exceptions import RegulatorFeedError


class RegulatorFeedService:
    _allowed_domains = (
        "rbi.org.in",
        "sebi.gov.in",
        "irdai.gov.in",
        "cert-in.org.in",
        "meity.gov.in",
    )

    def __init__(self, feeds: dict[str, str]) -> None:
        self._feeds = feeds

    def poll(self) -> list[dict[str, str]]:
        if not self._feeds:
            raise RegulatorFeedError("No regulator RSS feeds are configured.")
        updates: list[dict[str, str]] = []
        for regulator, feed_url in sorted(self._feeds.items()):
            parsed_url = urlparse(feed_url)
            host = (parsed_url.hostname or "").casefold()
            if parsed_url.scheme != "https" or not any(
                host == domain or host.endswith(f".{domain}") for domain in self._allowed_domains
            ):
                raise RegulatorFeedError(
                    f"Feed for {regulator} must use HTTPS on an approved regulator domain."
                )
            try:
                response = httpx.get(feed_url, timeout=10.0, follow_redirects=False)
                response.raise_for_status()
                root = ElementTree.fromstring(response.content)
            except (httpx.HTTPError, ElementTree.ParseError) as error:
                raise RegulatorFeedError(f"Unable to read the {regulator} feed.") from error
            for entry in root.iter():
                tag = entry.tag.rsplit("}", maxsplit=1)[-1]
                if tag not in {"item", "entry"}:
                    continue
                title = self._child_text(entry, "title")
                link = self._child_text(entry, "link")
                published = self._child_text(entry, "pubDate") or self._child_text(entry, "updated")
                if title and link:
                    updates.append(
                        {
                            "regulator": regulator,
                            "title": title,
                            "link": link,
                            "published": published,
                        }
                    )
                if len(updates) >= 50:
                    return updates
        return updates

    @staticmethod
    def _child_text(element: ElementTree.Element, name: str) -> str:
        for child in element:
            if child.tag.rsplit("}", maxsplit=1)[-1] == name:
                return child.text or child.attrib.get("href", "")
        return ""
