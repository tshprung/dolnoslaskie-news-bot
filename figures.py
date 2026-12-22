"""Compare monetary amounts and percentages across Polish and English notation."""
import re
from decimal import Decimal


_CURRENCY = r"pln|zł(?:ot\w*)?|eur(?:o)?|€|usd|\$"
_FIGURE = re.compile(
    rf"(?<!\w)(?:(?P<prefix>{_CURRENCY})\s*)?"
    r"(?P<number>\d{1,3}(?:[ ,\u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"(?:\s*(?P<scale>tys\.?|thousand|mln|million\w*|milion\w*|mld|billion\w*|miliard\w*))?"
    rf"\s*(?P<unit>{_CURRENCY}|%|proc\.?|percent(?:age)?|procent\w*)?(?!\w)",
    re.IGNORECASE,
)


def _figures(text):
    for match in _FIGURE.finditer(text.lower()):
        unit = match["unit"] or match["prefix"]
        if not unit:
            continue
        if unit.startswith(("zł", "pln")):
            unit = "PLN"
        elif unit.startswith(("€", "eur")):
            unit = "EUR"
        elif unit in ("$", "usd"):
            unit = "USD"
        else:
            unit = "%"
        scale = match["scale"] or ""
        number = re.sub(r"\s", "", match["number"])
        # A Polish scaled amount such as 1,475 mld uses a decimal comma.
        if not scale or "." in number or number.count(",") > 1:
            number = re.sub(r",(?=\d{3}(?:[,.]|$))", "", number)
        value = Decimal(number.replace(",", "."))
        if scale.startswith(("mld", "billion", "miliard")):
            value *= 10**9
        elif scale.startswith(("mln", "million", "milion")):
            value *= 10**6
        elif scale:
            value *= 1000
        yield unit, value


def unsupported_figures(source, draft):
    """Only require evidence for quantities actually used in the draft."""
    return bool(set(_figures(draft)) - set(_figures(source)))
