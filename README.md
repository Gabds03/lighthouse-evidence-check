# Lighthouse Evidence Check

A focused Python sample from Lighthouse, a macOS research project I created with coding agents. I contributed to the evidence validation logic; the standalone test adaptations were prepared with AI assistance.

## Architecture

- `filing_text.py` processes HTML filings into text and table rows, preserving cell boundaries and normalizing values and period labels.
- `xbrl_normalization.py` normalizes tagged numeric values, concept namespaces and units for downstream evidence handling.
- `evidence_check.py` checks that a generated explanation uses signed numbers and fiscal-quarter labels present in the saved evidence.

These are small, standalone excerpts from the evidence pipeline. They do not include the full application, trading strategies, network services, or private data.

## Run the tests

```bash
python3 -B -m unittest -v
```

The 14 offline unit tests use synthetic fixtures and only the Python standard library. They cover number formats, HTML table cells, quarter labels, namespace bindings and rejection of unsupported values. The evidence check validates number and label consistency; it does not establish that a value belongs to the correct metric.
