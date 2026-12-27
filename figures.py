"""Compare monetary amounts and percentages across Polish and English notation."""
import re
from decimal import Decimal


_CURRENCY = r"pln|zł(?:ot\w*)?|eur(?:o)?|€|usd|\$"
_SCALE = (r"tys\.?|tysiąc(?:e|a|em|ami|ach)?|tysięcy|thousand|mln|million\w*|"
          r"milion\w*|mld|billion\w*|miliard\w*")
_PERCENT = r"%|proc\.?|percent(?:age)?|procent\w*"
_CARDINALS = {
    **dict(enumerate(
        "jeden dwa trzy cztery pięć sześć siedem osiem dziewięć dziesięć jedenaście "
        "dwanaście trzynaście czternaście piętnaście szesnaście siedemnaście "
        "osiemnaście dziewiętnaście".split(), 1
    )),
    **{i * 10: word for i, word in enumerate(
        "dwadzieścia trzydzieści czterdzieści pięćdziesiąt sześćdziesiąt "
        "siedemdziesiąt osiemdziesiąt dziewięćdziesiąt".split(), 2
    )},
    **{i * 100: word for i, word in enumerate(
        "sto dwieście trzysta czterysta pięćset sześćset siedemset osiemset dziewięćset".split(), 1
    )},
}
_VALUES = {word: n for n, word in _CARDINALS.items()}
_VALUES.update({"pół": Decimal("0.5"), "półtora": Decimal("1.5")})
_WORD = "(?:" + "|".join(_VALUES) + ")"
_WRITTEN_AMOUNT = re.compile(
    rf"\b{_WORD}(?:\s+{_WORD})*(?:\s+i\s+pół)?(?=\s+(?:{_SCALE})\s*(?:{_CURRENCY})(?!\w))"
)
_PERCENT_RANGE = re.compile(
    rf"\b(z|od|from)\s+(\d+(?:[.,]\d+)?)\s+(do|to)\s+(\d+(?:[.,]\d+)?)\s*(?:{_PERCENT})(?!\w)"
)


def _written_amount(match):
    """Expand a complete Polish multiplier, never just the last word of a number."""
    if re.search(r"\bi\s+$", match.string[:match.start()]) and match[0] == "pół":
        return match[0]  # Don't treat the tail of an unknown expression as a standalone half.
    words = match[0].split()
    extra = 0
    if words[-2:] == ["i", "pół"]:
        words = words[:-2]
        extra = Decimal("0.5")
    numbers = [_VALUES[word] for word in words]
    if len(numbers) == 1 and not extra:
        return str(numbers[0])
    # Hundreds, optionally followed by tens and units or a single teen.
    if any(n < 1 for n in numbers):
        return match[0]
    for left, right in zip(numbers, numbers[1:]):
        if not (left >= 100 > right or 100 > left >= 20 and right < 10):
            return match[0]
    return str(sum(numbers) + extra)


_FIGURE = re.compile(
    rf"(?<!\w)(?:(?P<prefix>{_CURRENCY})\s*)?"
    r"(?P<number>\d{1,3}(?:[ ,\u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    rf"(?:\s*(?P<scale>{_SCALE}))?"
    rf"\s*(?P<unit>{_CURRENCY}|{_PERCENT})?(?!\w)",
    re.IGNORECASE,
)


def _figures(text):
    text = _WRITTEN_AMOUNT.sub(_written_amount, text.lower())
    # A shared percentage unit applies to both endpoints, e.g. "z 15 do 25 proc."
    text = _PERCENT_RANGE.sub(r"\1 \2% \3 \4%", text)
    for match in _FIGURE.finditer(text):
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
