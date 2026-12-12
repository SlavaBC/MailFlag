"""RFC recipient-header formatting for user-visible message metadata."""

from email.header import decode_header
from email.utils import getaddresses
import re


SPACE_RE = re.compile(r"\s+")
UNAVAILABLE = "Recipient unavailable"
UNDISCLOSED_RE = re.compile(r"\bundisclosed(?:[- ]recipients?)?\b", re.I)


def _decode_header(value):
    pieces = []
    for payload, charset in decode_header(str(value or "")):
        if isinstance(payload, bytes):
            try:
                pieces.append(payload.decode(charset or "utf-8", "replace"))
            except LookupError:
                pieces.append(payload.decode("utf-8", "replace"))
        else:
            pieces.append(payload)
    return SPACE_RE.sub(" ", "".join(pieces)).strip()


def _header_values(message, name):
    try:
        values = message.get_all(name, [])
    except AttributeError:
        try:
            value = message[name]
        except (KeyError, TypeError):
            value = ""
        values = [value] if value else []
    return [value for value in values if value]


def format_recipients(values, max_name_chars=120):
    """Format all usable recipients while always preserving email addresses."""
    decoded = [_decode_header(value) for value in values if value]
    result = []
    seen = set()
    for name, address in getaddresses(decoded):
        name = _decode_header(name).strip(' "')
        address = SPACE_RE.sub("", address or "").strip()
        if not address:
            continue
        key = address.casefold()
        if key in seen:
            continue
        seen.add(key)
        if max_name_chars and len(name) > max_name_chars:
            name = name[:max_name_chars - 1].rstrip() + "…"
        result.append(f"{name} <{address}>" if name else address)
    return ", ".join(result)


def format_message_recipient(message, max_name_chars=120):
    """Return To recipients, then delivery-header fallback, or unavailable."""
    obj = getattr(message, "obj", message)
    to_values = _header_values(obj, "To")
    decoded_to = " ".join(_decode_header(value) for value in to_values)
    if not UNDISCLOSED_RE.search(decoded_to):
        formatted = format_recipients(to_values, max_name_chars)
        if formatted:
            return formatted

    for name in ("Delivered-To", "X-Original-To"):
        formatted = format_recipients(_header_values(obj, name), max_name_chars)
        if formatted:
            return formatted
    return UNAVAILABLE


__all__ = [
    "UNAVAILABLE", "format_message_recipient", "format_recipients",
]
