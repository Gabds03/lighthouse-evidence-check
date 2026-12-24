# Lighthouse Evidence Check

A small Python code sample from Lighthouse, a macOS research project I created with coding agents. I contributed to the evidence validation logic; the standalone tests were prepared with AI assistance.

## What it does

- Checks whether a generated explanation uses numeric values and fiscal-quarter labels present in saved evidence.
- Rejects unsupported numbers, changed signs and missing quarter labels.
- Runs offline using only the Python standard library and synthetic test data.

## Run

```bash
python3 -B -m unittest -v
```

The sample contains the extracted `numbers_ok` function and four unit tests. It checks numeric and label consistency, not whether a value is associated with the correct financial metric. The full Lighthouse application is not included.
