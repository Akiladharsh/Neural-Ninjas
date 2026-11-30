import re
from typing import ClassVar


class PIIScanService:
    _patterns: ClassVar[dict[str, re.Pattern[str]]] = {
        "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
        "phone": re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"),
        "pan": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE),
        "aadhaar": re.compile(r"(?<!\d)\d{4}\s?\d{4}\s?\d{4}(?!\d)"),
    }

    def scan(
        self, records: list[dict[str, str | int | float | bool | None]]
    ) -> list[dict[str, object]]:
        findings: list[dict[str, object]] = []
        for record_index, record in enumerate(records):
            for field_name, raw_value in record.items():
                value = str(raw_value)
                lowered_name = field_name.casefold()
                detected = [
                    category
                    for category, pattern in self._patterns.items()
                    if pattern.search(value)
                ]
                if any(term in lowered_name for term in ("email", "mail")):
                    detected.append("email_field")
                if any(term in lowered_name for term in ("phone", "mobile", "telephone")):
                    detected.append("phone_field")
                if "aadhaar" in lowered_name:
                    detected.append("aadhaar_field")
                if "pan" in lowered_name:
                    detected.append("pan_field")
                if detected:
                    findings.append(
                        {
                            "record_index": record_index,
                            "field_name": field_name,
                            "sensitivity_types": sorted(set(detected)),
                        }
                    )
        return findings
