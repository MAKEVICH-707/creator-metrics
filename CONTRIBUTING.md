# Contributing

Thanks for considering a contribution to Creator Metrics.

- Keep the core library dependency-free unless a new dependency is essential and justified.
- Add or update tests for behavior changes and bug fixes.
- Update the README or schema documentation when the input format, metric definitions, or CLI behavior changes.
- Keep formulas explicit. Do not silently mix currencies, infer missing attribution, or average percentages when totals are available.
- Use clear error messages for invalid input.

## Run checks locally

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
python -m creator_metrics report examples/sample.csv --group-by platform
```

## Pull request checklist

- [ ] Tests added or updated
- [ ] All tests pass locally
- [ ] Documentation updated where needed
- [ ] No credentials, private exports, or personal data included
- [ ] New metrics have documented formulas and edge-case behavior

By submitting a contribution, you agree that it may be distributed under the project's MIT license.
