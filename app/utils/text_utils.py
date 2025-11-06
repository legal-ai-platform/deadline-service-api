# app/utils/text_utils.py
import re
from html import unescape

def sanitize_text(text: str) -> str:
    if not text:
        return ""
    # Remove HTML tags
    clean = re.sub(r"<[^>]+>", "", text)
    # Decode HTML entities (&auml; → ä, etc.)
    clean = unescape(clean)
    # Normalize all whitespace to single space
    clean = " ".join(clean.split())
    return clean