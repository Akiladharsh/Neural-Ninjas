def truncate_at_word_boundary(text: str, max_chars: int) -> str:
    if max_chars < 0:
        raise ValueError("max_chars must be non-negative.")
    if len(text) <= max_chars:
        return text
    boundary = text[:max_chars].rfind(" ")
    if boundary > 0:
        return text[:boundary].rstrip()
    next_boundary = text.find(" ", max_chars)
    return text if next_boundary < 0 else text[:next_boundary]
