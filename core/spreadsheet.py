"""Keep text values inert when opened in spreadsheet software."""


def safe_cell(value: object) -> str:
    text = "" if value is None else str(value)
    if isinstance(value, str) and (text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(("=", "+", "-", "@"))):
        return "'" + text
    return text
