"""Generic profile derivation from caller-supplied posting records."""

from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import Protocol

from jobscraping.config.constants import (
    CURRENT_POSTINGS_FILENAME,
    NEWLY_ADDED_POSTINGS_FILENAME,
    POSTINGS_HISTORY_FILENAME,
)
from jobscraping.config.models import ProfileConfig
from jobscraping.data.language import LanguageEvidence, analyze_text_language
from jobscraping.data.load import save_json
from jobscraping.data.merge import merge_observations
from jobscraping.processing.language_requirements import (
    extract_language_requirements,
    guess_required_languages,
)
from jobscraping.processing.postings_utils import (
    factual_postings,
    get_added_and_removed,
)
from jobscraping.processing.scoring_mechanics import (
    find_keywords_in_postings,
    rank_postings,
)
from jobscraping.processing.transformations import apply_filters_transformations
from jobscraping.utils.datastruct_utils import sort_dict_by_key


class ProfileRules(Protocol):
    keywords: Mapping[str, list[str]]

    def is_candidate(self, posting: dict, keywords: Mapping[str, object]) -> bool: ...

    def role_contributions(self, title: str, description: str) -> dict[str, float]: ...

    def assess_language(
        self, evidence: list[LanguageEvidence], posting_language, policy
    ) -> dict: ...

    def title_excluded(self, posting: dict, keywords: Mapping[str, object]) -> bool: ...

    def score_adjustment(self, posting: dict) -> float: ...


def select_postings(postings, config: ProfileConfig, transformations=()):
    """Apply profile eligibility, threshold, and optional output transformations."""
    selected = {
        key: posting
        for key, posting in postings.items()
        if not posting.get("language_excluded")
        and not posting.get("profile_excluded")
        and (
            config.threshold is None
            or posting.get("points", 0) >= config.threshold
        )
    }
    return apply_filters_transformations(
        selected, transformations=transformations or ()
    )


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
    efficient_storing: bool = True,
):
    """Derive, diff and persist one profile's view of supplied records."""
    Path(path).mkdir(parents=True, exist_ok=True)
    previous_history = deepcopy(previous_history or {})
    previous_for_diff = deepcopy(previous_history)
    for posting in previous_for_diff.values():
        if posting.get("points") is None:
            posting["points"] = 0

    keywords = profile.keywords
    candidates = {
        key: posting
        for key, posting in factual_postings(records).items()
        if profile.is_candidate(posting, keywords)
    }

    missing_language = [
        key for key, posting in candidates.items() if "language" not in posting
    ]
    detected_languages = analyze_text_language(
        [candidates[key].get("description", "") or "" for key in missing_language]
    )
    for key, language in zip(missing_language, detected_languages):
        candidates[key]["language"] = language

    for posting in candidates.values():
        if "guessed_required_languages" not in posting:
            posting["guessed_required_languages"] = guess_required_languages(
                (posting.get("title") or "") + "\n" + (posting.get("description") or "")
            )

    rank_postings(
        candidates,
        keyword_points=config.scoring,
        root_value=config.salary_bearable,
        locations_desired=list(config.locations_primary),
        locations_secodary=list(config.locations_secondary),
    )
    find_keywords_in_postings(
        candidates,
        ordered_keywords=keywords.get("description_keywords_order", []),
    )
    for posting in candidates.values():
        language_evidence = extract_language_requirements(
            (posting.get("title") or "")
            + "\n"
            + (posting.get("description") or "")
        )
        posting["points"] = round(
            posting["points"] + profile.score_adjustment(posting), 2
        )
        contributions = profile.role_contributions(
            posting.get("title", "") or "", posting.get("description", "") or ""
        )
        posting["role_families"] = [
            family for family, value in contributions.items() if value
        ]
        posting.update(
            profile.assess_language(
                language_evidence,
                posting.get("language"),
                config.language,
            )
        )
        posting["points"] = round(
            posting["points"] + posting["language_adjustment"], 2
        )
        posting["profile_excluded"] = profile.title_excluded(posting, keywords)

    candidates = dict(
        sorted(candidates.items(), key=lambda item: item[1]["points"], reverse=True)
    )
    added, removed = get_added_and_removed(candidates, previous_for_diff)
    added = sort_dict_by_key(added, key="points", descending=True) if added else {}
    removed = sort_dict_by_key(removed, key="points", descending=True) if removed else {}

    for posting in removed.values():
        description = posting.get("description") or ""
        if "language" not in posting:
            posting["language"] = (analyze_text_language(description) or [None])[0]
        posting.update(
            profile.assess_language(
                extract_language_requirements(
                    (posting.get("title") or "") + "\n" + description
                ),
                posting.get("language"),
                config.language,
            )
        )
        posting["profile_excluded"] = profile.title_excluded(posting, keywords)

    history = merge_observations(candidates, previous_history)
    results = select_postings(candidates, config, transformations)
    added_selected = select_postings(added, config, transformations)

    for filename, data in (
        (current_postings_filename, results),
        (postings_history_filename, history),
        (newly_added_postings_filename, added_selected),
    ):
        if filename:
            save_json(data, path, filename)
    if not efficient_storing:
        save_json(candidates, path, "postings", with_timestamp=True)

    company_locations = config.outputs.get("company_locations", ())
    if not isinstance(company_locations, (list, tuple)):
        company_locations = ()
    companies = list(
        dict.fromkeys(
            posting.get("company")
            for posting in results.values()
            if any(
                token in location.lower()
                for location in posting.get("locations", []) or []
                for token in company_locations
            )
        )
    )
    return {
        "results": results,
        "added": added_selected,
        "removed": select_postings(removed, config, transformations),
        "companies": companies,
        "excel_file_path": None,
    }
