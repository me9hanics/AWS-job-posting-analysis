"""Profile-neutral posting scoring and keyword mechanics."""

import re
from typing import Any, Callable, Dict, List


def salary_points(
    salary,
    root_value=None,
    salary_ratio=0.15 / 100,
    high_dropoff=True,
    dropoff_bearable_ratio=1.25,
):
    """Calculate salary-based score, with optional dropoff."""
    if not root_value:
        root_value = 5000
    points = (salary - root_value) * salary_ratio
    if high_dropoff & (salary > root_value * dropoff_bearable_ratio):
        max_points = (root_value * dropoff_bearable_ratio - root_value) * salary_ratio
        points = 2 * max_points - points
    return points


def check_locations(locations: List, locations_desired: List):
    """Check if any desired location is present in the given locations list."""
    if locations and locations_desired:
        for location in locations:
            for desired in locations_desired:
                if desired.lower() in location.lower():
                    return True
    return False


def score_text_nested(text: str, rules: dict) -> float:
    """Recursively score text based on nested regex pattern rules."""
    score = 0.0
    for _key, value in rules.items():
        if isinstance(value, dict):
            if "patterns" in value:
                flags = value.get("flags", 0)
                matches = []
                for pattern, points in value["patterns"].items():
                    if re.search(pattern, text, flags=flags):
                        matches.append(points)
                score += (
                    max(matches, default=0)
                    if value.get("aggregation") == "max"
                    else sum(matches)
                )
            else:
                score += score_text_nested(text, value)
    return score


def rank_postings(
    postings: dict,
    keyword_points=None,
    desc_ratio=0.3,
    root_value=5000,
    salary_ratio=0.15 / 100,
    dropoff_bearable_ratio=1.4,
    overwrite=True,
    locations_desired: List | None = None,
    # TODO: the public spelling "secodary" predates this module; rename to
    # "secondary" when the remaining callers can change together.
    locations_secodary: List | None = None,
    **_kwargs,
):
    """Rank postings using regex-based scoring system."""
    if not keyword_points:
        keyword_points = {}
    if locations_desired is None:
        locations_desired = []
    if locations_secodary is None:
        locations_secodary = []

    for posting_id, posting in postings.items():
        if not overwrite and posting.get("points") is not None:
            continue

        title = posting.get("title", "")
        description = posting.get("description", "")
        salary = posting.get("salary_monthly_guessed")
        title_points = score_text_nested(title, keyword_points)
        description_points = score_text_nested(description, keyword_points) * desc_ratio
        points = title_points + description_points
        if salary:
            points += salary_points(
                salary,
                root_value=root_value,
                salary_ratio=salary_ratio,
                high_dropoff=True,
                dropoff_bearable_ratio=dropoff_bearable_ratio,
            )

        if posting.get("locations"):
            if not check_locations(
                posting["locations"], locations_desired=locations_desired
            ):
                points -= 1
                if not check_locations(
                    posting["locations"], locations_desired=locations_secodary
                ):
                    points -= 1

        postings[posting_id]["points"] = round(points, 2)

    return postings


def find_keywords(
    text: str,
    keywords_list: List[str],
    case_sensitive=False,
    **_kwargs,
) -> List[str]:
    """Find keywords in text from a predefined list."""
    if not keywords_list:
        return []

    found = []
    if not case_sensitive:
        text = text.lower()

    for keyword in keywords_list:
        if not case_sensitive:
            keyword = keyword.lower()
        if keyword in text:
            found.append(keyword)

    return found


def find_keywords_in_postings(
    postings: dict,
    ordered_keywords: List | Dict,
    overwrite=True,
    sort=True,
    method: Callable[[str, list, list, bool, dict], List[Any]] = find_keywords,
    description_key="description",
    **_kwargs,
):
    """Find keywords inside each posting and store them under the posting dict."""
    if isinstance(ordered_keywords, dict):
        ordered_keywords = list(ordered_keywords.keys())

    case_sensitive_keywords = [
        keyword for keyword in ordered_keywords if any(char.isupper() for char in keyword)
    ]
    case_insensitive_keywords = [
        keyword for keyword in ordered_keywords if not any(char.isupper() for char in keyword)
    ]

    for posting_id, posting in postings.items():
        if overwrite or ("keywords" not in posting) or (not posting["keywords"]):
            postings[posting_id]["keywords"] = []
            if description_key in posting:
                text = posting[description_key]
                keywords = method(
                    text,
                    keywords_list=case_sensitive_keywords,
                    case_sensitive=True,
                    sort=sort,
                )
                keywords.extend(
                    method(
                        text,
                        keywords_list=case_insensitive_keywords,
                        case_sensitive=False,
                        sort=sort,
                    )
                )
                postings[posting_id]["keywords"] = list(dict.fromkeys(keywords))
    return postings


def add_matched_titleword(posting_data, titleword):
    """Add a titleword to a posting, avoiding duplicates."""
    if not titleword:
        return posting_data
    matched = posting_data.get("matched_titlewords")
    if not matched:
        posting_data["matched_titlewords"] = [titleword]
    elif titleword not in matched:
        matched.append(titleword)
    return posting_data
