from pathlib import Path

from app.infrastructure.parsing.clause_splitter import ClauseSplitter
from app.infrastructure.parsing.pymupdf_parser import PyMuPDFParser


class DocumentIngestionAgent:
    def __init__(self) -> None:
        self._parser = PyMuPDFParser()
        self._splitter = ClauseSplitter()

    def parse(self, content: bytes) -> list[dict[str, str | int]]:
        pages = self._parser.parse(content)
        return self._splitter.split(pages)

    @staticmethod
    def read(path: Path) -> bytes:
        return path.read_bytes()
