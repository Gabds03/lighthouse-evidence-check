"""Standalone Lighthouse XBRL text, number, and unit normalization helpers."""

import html.entities
import re
from decimal import Decimal, InvalidOperation

TRANSFORMATION_NS = re.compile(r"http://www\.xbrl\.org/inlineXBRL/transformation/(2010-04-20|2011-07-31|2015-02-26|2020-02-12|2022-02-16)")
XBRLI = "http://www.xbrl.org/2003/instance"
ISO4217 = "http://www.xbrl.org/2003/iso4217"
XML_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}


class XBRLError(ValueError):
    pass


def _entities(body):
    def replace(match):
        name = match.group(1)
        if name in XML_ENTITIES or name not in html.entities.name2codepoint:
            return match.group(0)
        return f"&#{html.entities.name2codepoint[name]};"
    return re.sub(r"&([A-Za-z][A-Za-z0-9]*);", replace, body)


def _split(tag):
    return tuple(tag[1:].split("}", 1)) if tag.startswith("{") else ("", tag)


def short_concept(uri, local):
    if re.fullmatch(r"http://fasb\.org/us-gaap/\d{4}(-\d\d-\d\d)?", uri or ""):
        return "us-gaap:" + local
    if re.fullmatch(r"http://xbrl\.sec\.gov/dei/\d{4}(-\d\d-\d\d)?", uri or ""):
        return "dei:" + local
    return "{%s}%s" % (uri, local)


def _qname(text, bindings):
    text = (text or "").strip()
    prefix, _, local = text.rpartition(":")
    uri = bindings.get(prefix, [None])[-1] if bindings.get(prefix) else None
    if uri is None:
        raise XBRLError(f"Unbound namespace prefix in {text!r}.")
    return uri, local


def transform(raw, fmt):
    """Apply a supported Inline XBRL numeric transformation to displayed text."""
    text = raw.replace(" ", " ").strip()
    local = (fmt or ("", ""))[1].lower().replace("-", "")
    uri = (fmt or ("", ""))[0]
    if fmt and re.fullmatch(r"http://www\.sec\.gov/inlineXBRL/transformation/\d{4}-\d\d-\d\d", uri or ""):
        raise XBRLError(f"Unsupported SEC transformation {fmt[1]}.")
    if fmt and not TRANSFORMATION_NS.fullmatch(uri or ""):
        raise XBRLError(f"Unregistered transformation namespace {uri!r} for {fmt[1]}.")
    if local in ("zerodash", "fixedzero", "numdash"):
        if text and not re.fullmatch(r"[-‒–—―\s]*|0", text):
            raise XBRLError("Zero-dash transformation applied to non-dash text.")
        return Decimal(0)
    if not fmt or local in ("numdotdecimal", "numcommadot", "numspacedot"):
        cleaned = re.sub(r"[,\s]", "", text) if fmt else text
    elif local in ("numcommadecimal", "numdotcomma", "numspacecomma"):
        cleaned = re.sub(r"[.\s]", "", text).replace(",", ".")
    else:
        raise XBRLError(f"Unsupported transformation {fmt[1]}.")
    if not re.fullmatch(r"\d+(\.\d*)?|\.\d+", cleaned):
        raise XBRLError(f"Displayed text {raw!r} is not a supported unsigned number.")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        raise XBRLError(f"Invalid number {raw!r}.") from None


def _measure(unit_el, bindings_at):
    def measures(parent):
        return [_qname(m.text, bindings_at[m]) for m in parent if _split(m.tag) == (XBRLI, "measure")]
    divide = next((c for c in unit_el if _split(c.tag) == (XBRLI, "divide")), None)
    if divide is None:
        found = measures(unit_el)
        return found, []
    num = next(c for c in divide if _split(c.tag)[1] == "unitNumerator")
    den = next(c for c in divide if _split(c.tag)[1] == "unitDenominator")
    return measures(num), measures(den)


def unit_label(numerator, denominator):
    def name(m):
        uri, local = m
        return local if uri in (ISO4217, XBRLI) else "{%s}%s" % m
    top = "*".join(name(m) for m in numerator)
    return top + ("/" + "*".join(name(m) for m in denominator) if denominator else "")
