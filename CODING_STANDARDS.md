# Coding standards

The rules for code and tests in this repo. `/code-review` checks a diff against them.

## Code style

- Blunt, minimal code. Ideally one file readable top to bottom. KISS and DRY.
- Each function has a short docstring. Add a short comment where a step is not obvious.

## Tests

- A test checks behaviour that matters: a physics result, a rule of a task, or a promise
  that other code relies on.
- Keep each test fast: small inputs, so `pytest tests/` stays quick.
