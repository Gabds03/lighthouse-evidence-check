import unittest
from decimal import Decimal
from xml.etree.ElementTree import fromstring

from xbrl_normalization import (
    ISO4217,
    XBRLI,
    XBRLError,
    _entities,
    _measure,
    short_concept,
    transform,
    unit_label,
)


STANDARD_TRANSFORM = "http://www.xbrl.org/inlineXBRL/transformation/2020-02-12"


class XBRLNormalizationTests(unittest.TestCase):
    def test_normalizes_decimal_comma_and_dash(self):
        self.assertEqual(transform("1.234,50", (STANDARD_TRANSFORM, "num-comma-decimal")), Decimal("1234.50"))
        self.assertEqual(transform("—", (STANDARD_TRANSFORM, "zero-dash")), Decimal("0"))

    def test_rejects_unregistered_namespace_and_invalid_number(self):
        for raw, fmt in (("5", ("urn:example", "fixed-zero")), ("unknown", None)):
            with self.subTest(raw=raw, fmt=fmt), self.assertRaises(XBRLError):
                transform(raw, fmt)

    def test_preserves_concept_namespace_and_normalizes_entities(self):
        self.assertEqual(short_concept("urn:example:synthetic", "Reading"), "{urn:example:synthetic}Reading")
        self.assertEqual(_entities("A&nbsp;B &amp; C"), "A&#160;B &amp; C")

    def test_resolves_divided_unit_from_local_namespace_bindings(self):
        element = fromstring(
            f'<unit xmlns="{XBRLI}"><divide>'
            '<unitNumerator><measure>iso:USD</measure></unitNumerator>'
            '<unitDenominator><measure>x:shares</measure></unitDenominator>'
            '</divide></unit>'
        )
        bindings = {"iso": [ISO4217], "x": [XBRLI]}
        measures = {child: bindings for child in element.iter(f"{{{XBRLI}}}measure")}
        numerator, denominator = _measure(element, measures)
        self.assertEqual(unit_label(numerator, denominator), "USD/shares")
