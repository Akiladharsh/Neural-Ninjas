from typing import Any, cast

import pymupdf

from app.core.exceptions import DocumentParseError


class PyMuPDFParser:
    def parse(self, content: bytes) -> list[dict[str, str | int]]:
        try:
            pdf_api = cast(Any, pymupdf)
            with pdf_api.open(stream=content, filetype="pdf") as document:
                pages = [
                    {"page_number": page_number, "text": page.get_text("text")}
                    for page_number, page in enumerate(document, start=1)
                ]
        except (pymupdf.FileDataError, RuntimeError) as error:
            raise DocumentParseError("The uploaded file is not a readable PDF.") from error

        if not any(str(page["text"]).strip() for page in pages):
            raise DocumentParseError("The PDF contains no extractable text.")
        return pages
