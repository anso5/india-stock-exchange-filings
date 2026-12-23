# Contributing

Thanks for taking a look. A few things that keep the project easy to maintain:

- Keep the core dependency-light. Anything heavy (OCR engines, vision models)
  goes behind an optional extra, not into the base install.
- The repo ships code, not filings. Don't commit downloaded exchange data.
  Tests run against the small synthetic fixtures in `tests/fixtures/` with the
  network mocked.
- New filing types are usually a `routes.json` entry plus a parser, not a change
  to the fetch layer.

Run the tests:

```
pip install -e .
python -m unittest discover -s tests -t .
```

Please add a test for anything you fix or add.
