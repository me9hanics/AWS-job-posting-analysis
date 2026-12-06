# B34 — Move profile rules and delete the empty modules

Status: done · Milestone: M6 Profiles · Phase 6 · Size: M

- Depends on: B33
- Files: `src/jobscraping/profiles/dani.py`,
  `src/jobscraping/processing/scoring_mechanics.py`,
  `src/jobscraping/processing/attributes.py`,
  `src/jobscraping/processing/derive.py`, `src/jobscraping/data/language.py`,
  `processing/candidate_filtering.py`, `selection_filtering.py`, `scoring.py`,
  `tests/`

## Do

1. Keep candidate admission, role contributions, language assessment and title
   exclusions in the profile module.
2. Put shared ranking/keyword mechanics in `processing/scoring_mechanics.py`.
3. Delete the three empty modules.
4. Keep language **evidence** extraction (`extract_language_requirements`,
   `guess_required_languages`) generic; the profile keeps only the policy that
   turns evidence into `language_adjustment` and `language_excluded` (Q29).

## Implementation notes

`assess_language(text, posting_language, policy)` receives the detected language
today. After B29/B33 that value comes from the input record, so the profile
function only needs the evidence and its policy values. Do not move
`language_requirements.py` into `profiles/`; it is profile-neutral.

Derivation reuses `data.language.analyze_postings_language(only_missing=True)`
for both candidates and the removed delta, so language detection lives in the
data layer and supplied annotations are never overwritten.

## Known findings

Left as-is because they are code this ticket only moves (see
[checks](../README.md#linting-and-typing)):

- Ruff, `processing/scoring_mechanics.py`: UP035 line 4; UP006 lines 24, 63, 64,
  111, 114, 134, 137; PERF102 line 37; SIM102 line 94.
- ty, `processing/scoring_mechanics.py`: `unsupported-operator` lines 63, 64,
  134; `invalid-parameter-default` line 137; `missing-argument` /
  `unknown-argument` lines 157–168.
- ty, `profiles/dani.py`: `missing-union-attribute` in the nested scoring-table
  lookup.

## Done when

- The empty modules are gone.
- `profiles/dani.py` imports no pipeline module.
- Candidate and selection behaviour are separately testable.
- The profile module contains no language-evidence parsing; it consumes the
  language and requirements from the record.
- New code passes `ruff` and `ty`; findings in untouched old code are reported,
  not fixed ([checks](../README.md#linting-and-typing)).
