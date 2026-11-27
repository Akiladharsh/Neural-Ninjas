from typing import Protocol


class DocumentParser(Protocol):
    def parse(self, content: bytes) -> list[dict[str, str | int]]: ...
