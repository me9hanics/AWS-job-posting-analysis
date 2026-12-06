# B35 — Make profile current selected-only

Status: done · Milestone: M6 Profiles · Phase 6 · Size: S

- Depends on: B33, B34
- Files: `processing/derive.py`, `pipelines/dani.py`, tests

## Do

1. Write selected postings to `current_postings.json`.
2. Select the newly-added delta only after diffing against previous history.
3. Keep every candidate in `postings_history.json`.
4. Remove `only_thresholded_stored` from generic derivation and its Dani binding.

## Done when

- A below-threshold candidate exists in history but not in current.
- A selected record exists in both current and history.
- A known reappearance is not in the newly-added artifact.
- `results` is the same selected set as current.
- The Dani test baseline is updated deliberately, not incidentally.
- New code passes `ruff` and `ty`; findings in untouched old code are reported,
  not fixed ([checks](../README.md#linting-and-typing)).

## Known findings

- Ruff, `tests/test_dani_profile.py`: `RUF012` on the class-level mutable list.
- ty: remaining findings are in untouched files (for example
  `io/files_io.py`), not introduced by this ticket.
