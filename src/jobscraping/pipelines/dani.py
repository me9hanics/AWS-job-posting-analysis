"""Dani's pipeline binding for generic profile derivation."""

from dataclasses import replace
from pathlib import Path

from jobscraping.config.configs import POSTINGS_PATH
from jobscraping.config.constants import POSTINGS_HISTORY_FILENAME
from jobscraping.data.load import load_postings
from jobscraping.io.files_io import get_filename_from_dir
from jobscraping.pipelines.scrape_universal import run_universal_scrape_flow
from jobscraping.processing.derive import derive_profile_postings
from jobscraping.profiles import dani


def load_profile_history(path, filename=POSTINGS_HISTORY_FILENAME) -> dict:
    """Load profile history, falling back to the latest legacy posting file."""
    directory = Path(path)
    if not directory.is_dir():
        return {}
    if not filename or not (directory / filename).is_file():
        filename = get_filename_from_dir(str(directory), index=-1)
    return load_postings(directory, filename) if filename else {}


def derive_dani_postings(
    records, path, previous_history=None, *, config=dani.DANI_PROFILE, **kwargs
):
    """Bind Dani's policy module and config to generic derivation."""
    legacy_config = {}
    for argument, field in (
        ("rankings", "scoring"),
        ("salary_bearable", "salary_bearable"),
        ("language_policy", "language"),
        ("threshold", "threshold"),
        ("locations_primary", "locations_primary"),
        ("locations_secondary", "locations_secondary"),
    ):
        if argument in kwargs:
            legacy_config[field] = kwargs.pop(argument)
    if legacy_config:
        config = replace(config, **legacy_config)

    derivation_options = {
        key: kwargs[key]
        for key in (
            "current_postings_filename",
            "newly_added_postings_filename",
            "postings_history_filename",
            "transformations",
            "efficient_storing",
        )
        if key in kwargs
    }
    return derive_profile_postings(
        records,
        config=config,
        profile=dani,
        path=path,
        previous_history=previous_history,
        **derivation_options,
    )


def collect_dani_postings(path, raw_path=None, **kwargs):
    raw_path = raw_path or f"{POSTINGS_PATH}/universal/collections/dani"
    history_name = kwargs.get("postings_history_filename", POSTINGS_HISTORY_FILENAME)
    config = kwargs.pop("config", dani.DANI_PROFILE)
    seed = load_postings(path, history_name) if history_name else {}
    raw = run_universal_scrape_flow(path=raw_path, seed_history=seed, **kwargs)
    previous_history = load_profile_history(path, history_name)
    return derive_dani_postings(
        raw,
        path=path,
        previous_history=previous_history,
        config=config,
        **kwargs,
    )
