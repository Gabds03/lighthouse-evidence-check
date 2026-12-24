import unittest
from decimal import Decimal

from filing_text import lines_of, norm, number


class FilingTextTests(unittest.TestCase):
    def test_number_parser(self):
        # Adapted from the existing Lighthouse parser test.
        self.assertEqual(number("(0.12)"), Decimal("-0.12"))
        self.assertEqual(number("$ 1,050.50"), Decimal("1050.50"))
        self.assertIsNone(number("—"))

    def test_zero_width_cells_are_removed(self):
        # Adapted from Lighthouse's zero-width-cell regression test.
        html = "<table><tr><td>Example metric</td><td>\u200b</td><td>.34</td><td>\u200b</td><td>.44</td></tr></table>"
        result = lines_of(html.encode("utf-8"))
        self.assertEqual(result[0]["cells"], ["Example metric", ".34", ".44"])

    def test_normalizes_typographic_quotes_and_spacing(self):
        self.assertEqual(norm("  A\u00a0“quoted”\u200b label  "), 'A "quoted" label')

    def test_keeps_table_cells_and_ignores_script_and_style_text(self):
        html = (
            b"<p>Example report</p><script>hidden script</script><style>hidden style</style>"
            b"<table><tr><td>Example metric</td><td>$</td><td>(.07</td>"
            b"<td>)</td><td></td></tr></table>"
        )
        result = lines_of(html)
        self.assertEqual(result[0], {"text": "Example report", "cells": None})
        self.assertEqual(result[1]["cells"], ["Example metric", "(.07)"])
        self.assertTrue(result[1]["has_blank"])
        self.assertEqual(number(result[1]["cells"][1]), Decimal("-0.07"))
        self.assertEqual(len(result), 2)

    def test_reads_dates_and_year_columns_in_source_order(self):
        from filing_text import header_dates, header_years

        result = lines_of(
            b"<p>March 30, 2027 and March 31, 2026</p>"
            b"<table><tr><td>2027</td><td>2026</td></tr>"
            b"<tr><td>Example metric</td><td>2</td><td>1</td></tr></table>"
        )
        self.assertEqual(header_dates(result, 2), ["2027-03-30", "2026-03-31"])
        self.assertEqual(header_years(result, 2), [2027, 2026])

    def test_reports_ambiguous_quarter_column(self):
        from filing_text import quarter_cell

        header = "Nine months ended | Three months ended"
        self.assertEqual(quarter_cell(header, 4), (2, None))
        self.assertIsNotNone(quarter_cell(header, 3)[1])
