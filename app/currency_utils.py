import re
from decimal import Decimal, InvalidOperation


_RUPEE_PATTERN = re.compile(r"^[0-9]+\.[0-9]{2}$")


def parse_rupees(value):
    if not isinstance(value, str) or not _RUPEE_PATTERN.fullmatch(value):
        raise ValueError("amount")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError("amount")
    if amount <= 0:
        raise ValueError("amount")
    whole, fraction = value.split(".")
    return f"{int(whole)}.{fraction}"


def to_cents(value):
    rupees = parse_rupees(value)
    whole, fraction = rupees.split(".")
    return int(whole) * 100 + int(fraction)


def from_cents(value):
    whole, fraction = divmod(int(value), 100)
    return f"{whole}.{fraction:02d}"


def to_float(value):
    rupees = parse_rupees(value)
    return float(rupees)


def round_rupees(value):
    return float(parse_rupees(value))


def as_money(value):
    if isinstance(value, str):
        return parse_rupees(value)
    return from_cents(int(round(float(value) * 100)))
