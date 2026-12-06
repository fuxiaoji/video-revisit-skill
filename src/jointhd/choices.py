"""Parse an explicit multiple-choice submission against the supplied options."""

import re
import unicodedata


_PREFIX = r'(?:(?:final\s+)?answer\s*:\s*)?'
_LETTER = re.compile(_PREFIX + r'(?:\*\*)?([A-Z])(?:\*\*)?\.?', re.I | re.ASCII)
_LABEL_TEXT = re.compile(_PREFIX + r'(?:\*\*)?([A-Z])(?:\*\*)?[.)]\s+(.+)', re.I | re.ASCII)


def _clean(text):
    normalized = unicodedata.normalize('NFKC', text).strip().removesuffix('**')
    return ' '.join(normalized.removeprefix('**').rstrip('.').casefold().split())


def parse_choice(text, options):
    """Read the final nonempty line; option text must match the labelled choice."""
    lines = [line.strip() for line in text.splitlines() if line.strip()] if isinstance(text, str) else []
    if not lines:
        return ''
    line = lines[-1]
    match = _LETTER.fullmatch(line) or _LABEL_TEXT.fullmatch(line)
    if not match:
        return ''
    letter = match[1].upper()
    index = ord(letter) - ord('A')
    count = options if isinstance(options, int) else len(options)
    if index >= count:
        return ''
    if match.re is _LABEL_TEXT:
        if isinstance(options, int) or _clean(match[2]) != _clean(options[index]):
            return ''
        if not re.match(r'(?:final\s+)?answer\s*:', line, re.I):
            earlier = (_LABEL_TEXT.fullmatch(item) for item in lines[:-1])
            if any(item and item[1].upper() != letter for item in earlier):
                return ''
    return letter
