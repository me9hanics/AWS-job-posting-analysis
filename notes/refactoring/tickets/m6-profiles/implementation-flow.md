# M6 implementation flow — profiles

Status: plan, 2026-11-27. The milestone's own view of what B32–B35 build and
where each piece sits. Tickets run in order; each gets its own chain and the mock
shapes it introduces. Mock code shows boundaries only — it is never imported or
copied verbatim.

`In → Does → Out → Next`, per ticket. A ticket whose parts are not continuous
gets one chain per part. B33 is one continuous derivation segment and is shown as
one chain with its inner blocks in execution order.

Design sources: [specs.md](../../design/specs.md) for `ProfileConfig`,
`SCORED_POSTINGS` and `SELECTED_POSTINGS`; [module-seams.md](../../design/module-seams.md)
for the allowed `processing` → `profiles` direction; [artifacts.md](../../design/artifacts.md)
for the derivation stage interface; [breakdown/profiles.md](../../breakdown/profiles.md)
for the target contract. M5 ended with the universal vault storing annotated,
profile-neutral records and with `data/*` doing loading, merging and the neutral
diff.

## Decisions this plan fixes

1. **The profile contract is a module of plain functions plus `ProfileConfig`; no
   wrapper object.** Generic derivation receives the profile module itself
   (`profiles.dani`) as a policy namespace and reads its plain functions and its
   `keywords` table. A `ProfileRules` `Protocol` exists only for typing; nothing
   is instantiated. This is the smallest shape that satisfies Q5 and keeps the
   derivation signature from growing one parameter per rule.
2. **`ProfileConfig` keeps its decided fields.** `scoring`, `language` and
   `outputs` are annotated as `Mapping[str, object]`: the Dani scoring value is a
   nested regex table, not a float map, and `outputs` carries the company-location
   tokens the output layer needs. The profile's keyword vocabulary
   (`DANI_PHRASES`: titlewords, banned words, description order) stays a module
   constant exposed through `profile.keywords`; B32 deliberately does not move it
   into `ProfileConfig`.
3. **`processing/derive_profile_postings.py` is deleted in B33.** `processing`
   must not import `profiles` (module seam), so the Dani binding moves to
   `pipelines/dani.py`, which already imports both. `processing/derive.py` becomes
   the only generic derivation body. Tests import the pipeline helper or pass
   `config` and `profile` explicitly.
4. **Generic derivation never reads an input file.** Records and previous profile
   history are arguments supplied by the caller (Q28). The current
   `path → latest file` fallback moves to `pipelines/dani.load_profile_history`;
   `derive.py` only writes the artifacts it is told to write, through
   `data/load.save_json`.
5. **Language facts are consumed, not recomputed.** A record's `language` and
   `guessed_required_languages` are used when the key is present; detection runs
   only for missing values (Q29). The profile policy receives language
   *evidence*, not raw text: B33 keeps today's text-taking call while the body is
   moved, and B34 switches the profile to
   `assess_language(evidence, posting_language, policy)` with derivation doing
   the generic extraction.
6. **Dani's hidden branches move out of derivation.** The Vienna penalty becomes
   `profiles.dani.score_adjustment(posting)`; the company-list location tokens
   become `ProfileConfig.outputs["company_locations"]`. No `"vienna"`, `"wien"` or
   `DANI_*` literal survives in `processing/`.
7. **B35 makes the three profile artifacts match the decided semantics.** Current
   is selected only; history keeps every candidate; newly-added is the selected
   delta. `only_thresholded_stored` disappears. The migration-baseline write is
   removed in B33; `efficient_storing` and its timestamped debug dump are left
   for B44 (D26).
8. **Shared scoring mechanics move to `processing/scoring_mechanics.py` in
   B34.** `processing/attributes.py` becomes a re-export shim for the names
   scrapers and `postings_utils` still import; B44 removes the shim.

---

## B32 — `ProfileConfig` and Dani defaults

- **In:** [design/specs.md](../../design/specs.md#profileconfig) and the Dani
  values currently spread across `config/configs.py` and `profiles/dani.py`.
- **Does:** add the frozen dataclass and one `DANI_PROFILE` instance assembled at
  the bottom of `profiles/dani.py`, after the module's in-place table mutations.
  No call site changes.
- **Out:** `config.models.ProfileConfig` and `profiles.dani.DANI_PROFILE`.
- **Next:** B33 receives both as arguments; no Dani default remains in a
  derivation signature.

```python
# src/jobscraping/config/models.py
@dataclass(frozen=True)
class ProfileConfig:
    name: str
    threshold: float = 0.01
    salary_bearable: int = 4100
    locations_primary: tuple[str, ...] = ()
    locations_secondary: tuple[str, ...] = ()
    scoring: Mapping[str, object] = field(default_factory=dict)
    language: Mapping[str, object] = field(default_factory=dict)
    outputs: Mapping[str, object] = field(default_factory=dict)

# src/jobscraping/profiles/dani.py  (bottom, after DANI_PHRASES / scoring mutations)
DANI_PROFILE = ProfileConfig(
    name="dani",
    threshold=0.01,
    salary_bearable=DANI_SALARY_BEARABLE,
    locations_primary=tuple(configs.LOCATIONS_DESIRED),
    locations_secondary=tuple(configs.LOCATIONS_SECONDARY),
    scoring=DANI_KEYWORD_SCORING,
    language=DANI_LANGUAGE_POLICY,
    outputs={"company_locations": ("vienna", "wien")},
)
```

No input path enters the dataclass (Q28). `DANI_PHRASES` is not copied into it;
the profile module is still the vocabulary owner.

## B33 — generic derivation

One continuous derivation segment. The profile module is passed whole; the mock
`ProfileRules` is a structural type, not a runtime wrapper.

```python
# src/jobscraping/processing/derive.py
class ProfileRules(Protocol):
    keywords: Mapping[str, object]
    def is_candidate(self, posting: dict, keywords: Mapping[str, object]) -> bool: ...
    def role_contributions(self, title: str, description: str) -> dict[str, float]: ...
    def assess_language(self, text: str, posting_language, policy) -> dict: ...
    def title_excluded(self, posting: dict, keywords: Mapping[str, object]) -> bool: ...
    def score_adjustment(self, posting: dict) -> float: ...

def derive_profile_postings(
    records: dict,
    *,
    config: ProfileConfig,
    profile: ProfileRules,
    path,
    previous_history: dict | None = None,
    current_postings_filename: str | None = CURRENT_POSTINGS_FILENAME,
    newly_added_postings_filename: str | None = NEWLY_ADDED_POSTINGS_FILENAME,
    postings_history_filename: str | None = POSTINGS_HISTORY_FILENAME,
    transformations=(),
    only_thresholded_stored: bool = False,   # removed in B35
    efficient_storing: bool = True,          # removed in B44
):
    ...
```

Execution order inside the body:

1. **Candidates.**
   - In: `records` (caller-supplied universal records or a fixture), `profile.keywords`.
   - Does: `{id: p for id, p in records.items() if profile.is_candidate(p, profile.keywords)}`.
   - Out: `candidates` in input order.
   - Next: annotation and scoring.
2. **Missing annotations.**
   - In: `candidates`.
   - Does: batch `analyze_text_language` over descriptions of records whose
     `language` key is missing; `guess_required_languages(title + description)`
     only when the key is absent. A present key, including an empty list or dict,
     is authoritative.
   - Out: candidates carrying both profile-neutral fields.
   - Next: scoring and language policy.
3. **Ranking.**
   - In: `candidates`, `config.scoring`, `config.salary_bearable`,
     `config.locations_primary`, `config.locations_secondary`, and
     `profile.keywords["description_keywords_order"]`.
   - Does: `rank_postings(...)` then `find_keywords_in_postings(...)`, exactly as
     today.
   - Out: `points` and `keywords` on every candidate.
   - Next: per-record policy.
4. **Profile policy.**
   - In: one candidate, `profile`, `config.language`.
   - Does, in today's order: add `profile.score_adjustment`, set
     `guessed_required_languages` when missing, set `role_families`, apply
     `profile.assess_language(...)`, add `language_adjustment`, set
     `profile_excluded`.
   - Out: scored candidates with `SCORED_POSTINGS` policy fields.
   - Next: ordering, diff and history.
5. **Ordering and delta.**
   - In: scored candidates, `previous_history`.
   - Does: sort by `points`; copy `previous_history` and default missing `points`
     to `0`; `compare.get_added_and_removed(candidates, previous_for_diff)`;
     sort `added`/`removed` by points.
   - Out: `added`, `removed`.
   - Next: removed policy and selection.
6. **Removed policy.**
   - In: `removed` records.
   - Does: detect language when missing, apply `profile.assess_language` and
     `profile.title_excluded` so the removed delta keeps today's eligibility
     rules without resetting its stored points.
   - Out: eligible-aware `removed`.
   - Next: result assembly.
7. **History.**
   - In: candidates, `previous_history`.
   - Does: `data.merge.merge_observations(candidates, previous_history)`.
   - Out: `history`, containing every candidate, including below-threshold ones.
   - Next: written artifact; B35 keeps this invariant.
8. **Selection and writes.**
   - In: candidates/added/removed, `config.threshold`, `transformations`.
   - Does: `select_postings(...)` (exclusion flags + threshold + transformations)
     and write current, history and newly-added through `save_json`; keep the
     `efficient_storing` debug write and the `excel_file_path: None` return shape.
   - Out: `{"results", "added", "removed", "companies", "excel_file_path"}`.
   - Next: `schedule/dani_collect` renders the selected `results`.

`companies` is computed from `results` with
`config.outputs.get("company_locations", ())`; no Vienna literal remains.

The Dani binding moves next to the existing pipeline wrapper:

```python
# src/jobscraping/pipelines/dani.py
from jobscraping.profiles import dani

def load_profile_history(path, filename=POSTINGS_HISTORY_FILENAME) -> dict: ...

def derive_dani_postings(records, path, previous_history=None, *, config=dani.DANI_PROFILE, **kwargs):
    return derive.derive_profile_postings(
        records, config=config, profile=dani, path=path,
        previous_history=previous_history or {}, **kwargs,
    )
```

`collect_dani_postings` loads the profile history through
`load_profile_history` (including the previous `path → latest file` fallback),
passes it as `previous_history`, and keeps the universal seed load it already
does. `processing/derive_profile_postings.py` is deleted; its two importers
(`pipelines/dani.py`, tests) move in this ticket. The migration-baseline write is
deleted here; the test that pinned it is updated in the same change.

## B34 — profile rules, scoring mechanics and the empty modules

Three parts, one chain per part.

**Part 1 — rule ownership**

- **In:** `profiles/dani.py` and the remaining policy calls in `derive.py`.
- **Does:** keep `is_candidate`, `role_contributions`, `assess_language`,
  `title_excluded` and `score_adjustment` in the profile module. Change
  `assess_language` to consume evidence; derivation calls
  `extract_language_requirements(text)` generically and passes the list.
- **Out:** the final profile contract used by `derive.py`.
- **Next:** B35 selection and future profile modules.

```python
# src/jobscraping/profiles/dani.py
def is_candidate(posting, keywords) -> bool: ...
def role_contributions(title, description="") -> dict[str, float]: ...
def assess_language(evidence: list[LanguageEvidence], posting_language, policy=None) -> dict: ...
def title_excluded(posting, keywords) -> bool: ...
def score_adjustment(posting) -> float: ...          # 0.0 or -DANI_NON_VIENNA_PENALTY
```

The profile imports `LanguageEvidence` from `data.language`, never
`extract_language_requirements` or `guess_required_languages`. The returned dict
keeps `language_adjustment`, `language_excluded`, `language_reason` and
`language_evidence` (serialised from the evidence argument), so output shape is
unchanged.

**Part 2 — shared mechanics**

- **In:** `processing/attributes.py`'s scoring/keyword functions.
- **Does:** move `salary_points`, `check_locations`, `score_text_nested`,
  `rank_postings`, `find_keywords`, `find_keywords_in_postings` and
  `add_matched_titleword` to `processing/scoring_mechanics.py`; turn
  `attributes.py` into a re-export shim (data detection names plus these).
- **Out:** profile-agnostic mechanics imported by `derive.py`, scrapers and
  `postings_utils`.
- **Next:** B44 removes the shim.

```python
# src/jobscraping/processing/scoring_mechanics.py
def salary_points(...): ...
def check_locations(...): ...
def score_text_nested(...): ...
def rank_postings(...): ...
def find_keywords(...): ...
def find_keywords_in_postings(...): ...
def add_matched_titleword(...): ...
```

**Part 3 — separate testability and cleanup**

- **In:** the three empty modules.
- **Does:** delete `processing/candidate_filtering.py`,
  `processing/selection_filtering.py` and `processing/scoring.py`. Expose
  `select_postings(postings, config, transformations=())` from `derive.py` so
  selection is testable without rebuilding scores.
- **Out:** no placeholder modules; candidate admission and selection have
  separate tests.
- **Next:** B35 exercises `select_postings` with the new artifact rules.

`tests/test_language_requirements.py` passes
`extract_language_requirements(text)` to `assess_language` instead of raw text;
every expected adjustment/exclusion stays the same.
`tests/test_raw_collection.py` keeps calling `is_candidate(record, {})`.

## B35 — current selected-only

- **In:** candidates, history, added and removed from B33/B34.
- **Does:** write current from `select_postings(candidates, ...)`; write
  newly-added from `select_postings(added, ...)`; keep history as the merge of all
  candidates; remove `only_thresholded_stored`.
- **Out:** the profile artifacts with the agreed meaning.
- **Next:** `schedule/dani_collect` renders `results` (the same selected set as
  current).

```python
current = select_postings(candidates, config, transformations)
added_selected = select_postings(added, config, transformations)
removed_selected = select_postings(removed, config, transformations)
history = merge_observations(candidates, previous_history)
results = current
```

Artifact meaning:

| File | Contents |
| --- | --- |
| `current_postings.json` | selected postings only |
| `postings_history.json` | every candidate, including below-threshold and excluded ones |
| `newly_added_postings.json` | selected postings whose key was absent from the previous history |

The delta comparison still happens before selection. A known reappearance is in
history, so it is not added. A posting already in history that crosses the
threshold is not added (score-driven entrants stay out of newly added).

Deliberate test-baseline updates:

- `test_native_low_scores_and_title_exclusions_stay_in_candidate_artifacts` is
  renamed to `..._stay_in_history_but_not_current`; current and newly-added are
  empty, history contains all three records.
- `test_candidate_history_retains_exclusions_and_replaces_derived_values` drops
  the `migration_baseline_*.json` assertions.
- `test_previous_file_fallback_keeps_known_ids_out_of_new_feed` exercises
  `pipelines.dani.load_profile_history` instead of derivation's removed loader.
- New cases: a below-threshold candidate is in history and absent from current; a
  selected current record is also in history; a known reappearance stays out of
  newly added.
- Existing point expectations (`2.36`, `1.0`, `0.45`, `-4`, ordering) are not
  changed; only artifact membership assertions move.

## The milestone end to end

```text
schedule/dani_collect.get_dani_postings                              (untouched)
  -> pipelines.dani.collect_dani_postings
       run_universal_scrape_flow -> universal current (annotated)    (M4/M5)
       load_profile_history(path)                                    (B33)
       derive_dani_postings(records, path, previous_history)
         processing.derive.derive_profile_postings(config=DANI_PROFILE,
                                                    profile=profiles.dani)
           candidate -> fill missing annotations -> rank -> policy
           -> diff -> merge history -> select -> save                (B33/B34)
  -> profile artifacts: current(selected) / history(all) / newly-added(selected delta)
  -> generate_outputs(results)                                       (untouched)
```

## Gates for the milestone

- `uv run python -m unittest discover -s tests` → `OK`; report the printed
  count. The WIP modules stay green.
- `rg "jobscraping.profiles" src/jobscraping/processing` → none.
- `rg "jobscraping.pipelines" src/jobscraping/profiles` → none.
- `rg "DANI_|vienna|wien" src/jobscraping/processing` → none (case-insensitive).
- `rg "def load_postings|get_filename_from_dir" src/jobscraping/processing` → none.
- `rg "candidate_filtering|selection_filtering|scoring.py" src/jobscraping` →
  none.
- A below-threshold candidate exists in `postings_history.json` and not in
  `current_postings.json`.
- A known reappearance is not in `newly_added_postings.json`.
- Dani's selected set and point values match the pre-B35 expectations.
- New code in B32–B35 passes `uvx ruff check` and `uvx ty check`; findings in code
  the tickets only move are reported, not fixed. "Too many arguments" is raised
  with the user, never silenced.
- Ticket status rows in [tickets/README.md](../README.md) updated in the same
  change as each ticket. Work stays in the working tree.

## Document updates made with this plan

- [specs.md](../../design/specs.md): `ProfileConfig.scoring`, `.language` and
  `.outputs` sketched as object mappings, matching the nested Dani tables and
  output tokens.
- [tickets/README.md](../README.md): link to this milestone flow.
- [B33-generic-derivation.md](B33-generic-derivation.md): file list notes the
  deleted `processing/derive_profile_postings.py` and the new
  `pipelines/dani.py` binding.
