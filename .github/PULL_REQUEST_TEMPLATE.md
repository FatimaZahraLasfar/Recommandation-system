## Description
<!-- Explain what changed and why. -->

## Verification
- [ ] `pytest -q` passes.
- [ ] `ruff check src tests scripts` passes.
- [ ] Docker build and smoke test checked when relevant.
- [ ] DVC pipeline checked when the required data and remote are available.
- [ ] `params.yaml` and `dvc.lock` updated when pipeline dependencies or parameters change.
- [ ] README or documentation updated when behavior changes.
- [ ] No secrets, local environment files, datasets, or unintended generated artifacts included.

## Self-review
- [ ] Changes reviewed.
- [ ] No unrelated files included.
- [ ] Commit messages describe the changes clearly.

## Notes
<!-- Mention limitations, pending tasks, or decisions. -->
