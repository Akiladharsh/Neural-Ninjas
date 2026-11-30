import re
from pathlib import Path


def load_policy_sections(path: Path) -> list[tuple[str, str, str]]:
    content = path.read_text(encoding="utf-8")
    chunks = re.split(r"(?m)^##\s+", content)
    sections: list[tuple[str, str, str]] = []
    for chunk in chunks:
        lines = chunk.strip().splitlines()
        if not lines:
            continue
        title = lines[0].strip()
        section_id = title.split(".", maxsplit=1)[0].strip()
        sections.append((section_id, title, "\n".join(lines[1:]).strip()))
    return sections
