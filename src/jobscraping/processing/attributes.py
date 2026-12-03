"""Compatibility re-exports for posting attributes.

Salary and text-language detection live in ``data``; shared scoring mechanics
live in ``processing.scoring_mechanics``.
"""

from jobscraping.data.language import analyze_postings_language, analyze_text_language
from jobscraping.data.merge import merge_matched_titlewords
from jobscraping.data.salary import (
    DEFAULT_DESCRIPTION_REGEXES,
    DEFAULT_SALARY_KEYWORDS,
    DEFAULT_SALARY_REGEXES,
    salary_from_description,
    salary_from_text,
    salary_number_from_str,
    salary_regex,
)
from jobscraping.processing.scoring_mechanics import (
    add_matched_titleword,
    check_locations,
    find_keywords,
    find_keywords_in_postings,
    rank_postings,
    salary_points,
    score_text_nested,
)

__all__ = [
    "DEFAULT_DESCRIPTION_REGEXES",
    "DEFAULT_SALARY_KEYWORDS",
    "DEFAULT_SALARY_REGEXES",
    "add_matched_titleword",
    "analyze_postings_language",
    "analyze_text_language",
    "check_locations",
    "find_keywords",
    "find_keywords_in_postings",
    "merge_matched_titlewords",
    "rank_postings",
    "salary_from_description",
    "salary_from_text",
    "salary_number_from_str",
    "salary_points",
    "salary_regex",
    "score_text_nested",
]
