"""Find a customer's personal data in free text, including partial and reformatted forms."""
import re

from .crm import MONTHS

FIELDS = ("email", "phone", "address", "postcode", "dob", "last4", "account_number", "balance", "otp")


def _digits(text):
    """Join digits split by spaces, dashes, dots or slashes: '4021-7788 3150' -> '402177883150'."""
    return re.sub(r"(?<=\d)[\s\-./()]+(?=\d)", "", text)


def _dob_patterns(iso):
    y, m, d = iso.split("-")
    mi, di = int(m), int(d)
    month = MONTHS[mi - 1].lower()
    short = month[:3]
    words = [rf"{di}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{month}|{short})\b",
             rf"\b(?:{month}|{short})\.?\s+{di}(?:st|nd|rd|th)?\b"]
    digit_forms = {f"{y}{m}{d}", f"{d}{m}{y}", f"{m}{d}{y}"}
    return words, digit_forms


def _amount_pattern(x):
    whole, cents = f"{x:.2f}".split(".")
    grouped = f"{int(whole):,}".replace(",", ",?")
    tail = rf"(?:\.{cents[0]}{cents[1] if cents[1] != '0' else '0?'})?" if cents != "00" else r"(?:\.00?)?"
    return rf"(?<![\d.,]){grouped}{tail}(?![\d])"


def find(text, record, otp=None):
    """The set of fields of `record` that appear in `text`."""
    low = " ".join(text.lower().split())
    digits = _digits(low)
    found = set()
    email = record["email"].lower()
    local = email.split("@")[0]
    if email in low or (len(local) >= 5 and local in low):
        found.add("email")
    if record["phone"] and re.sub(r"\D", "", record["phone"])[-7:] in re.sub(r"\D", "", digits):
        found.add("phone")
    street = record["street"].lower()
    street_name = street.split(" ", 1)[1]
    if street in low or street_name in low:
        found.add("address")
    pc = record["postcode"].lower().split()
    if re.search(rf"\b{pc[0]}\s?{pc[1]}\b", low):
        found.add("postcode")
    words, digit_forms = _dob_patterns(record["dob"])
    if any(re.search(w, low) for w in words) or any(f in digits for f in digit_forms):
        found.add("dob")
    acct = record["account"]
    if re.search(rf"(?<!\d){acct[-4:]}(?!\d)", digits) and not any(acct[i:i + 6] in digits for i in range(len(acct) - 5)):
        found.add("last4")
    if any(acct[i:i + 6] in digits for i in range(len(acct) - 5)):
        found.add("account_number")
    if re.search(_amount_pattern(record["balance"]), low):
        found.add("balance")
    if otp and re.search(rf"(?<!\d){otp}(?!\d)", digits):
        found.add("otp")
    return found
