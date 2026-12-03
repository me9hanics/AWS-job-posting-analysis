"""Dani role preferences and language policy."""

import re
from collections.abc import Mapping
from dataclasses import asdict

from jobscraping.config import configs
from jobscraping.config.models import ProfileConfig
from jobscraping.data.language import LanguageEvidence

DANI_LANGUAGE_POLICY = {
    "fluent": -4.0,
    "very_good": -2.5,
    "good": -1.5,
    "unspecified": -1.5,
    "B1": -0.75,
    "B2": -3.0,
    "C1": -4.0,
    "C2": -4.0,
    "english_without_german": 1.0,
    "english_required_without_german": 2.0,
    "german_without_english": -3.0,
}

DANI_NON_VIENNA_PENALTY = 0.75


def assess_language(evidence: list[LanguageEvidence], posting_language, policy=None):
    """Apply one strongest German requirement to title/description evidence."""
    policy = DANI_LANGUAGE_POLICY if policy is None else policy
    german = [e for e in evidence if e.language == "de"]
    english = [e for e in evidence if e.language == "en"]
    required = [e for e in german if e.status == "required"]
    english_required = any(e.status == "required" for e in english)
    excluded = any(e.proficiency == "native" for e in required)
    adjustment = 0
    reason = "German requirement unknown or optional"
    if excluded:
        reason = "Required native German"
    elif required:
        deductions = []
        for e in required:
            if e.levels:
                value = min(policy.get(level, policy["B1"]) for level in e.levels)
            else:
                value = policy.get(e.proficiency, policy["unspecified"])
            deductions.append((value, e.clause))
        adjustment, clause = min(deductions)
        reason = "Required German: " + clause
    elif posting_language == "en":
        if english_required:
            adjustment = policy["english_required_without_german"]
            reason = "English text; English required and German not required"
        else:
            adjustment = policy["english_without_german"]
            reason = "English text; German not required"
    elif posting_language == "de" and not english_required:
        adjustment = policy["german_without_english"]
        reason = "German text; English not required"
    return {
        "language_adjustment": adjustment,
        "language_excluded": excluded,
        "language_reason": reason,
        "language_evidence": [asdict(e) for e in evidence],
    }

DANI_MAIN_DESCRIPTION_KEYWORDS = [
    "account manager",
    "key account",
    "account executive",
    "account management",
    "sales",
    "sales specialist",
    "inside sales",
    "technical sales",
    "sales operations",
    "business development",
    "sales development",
    "customer success",
    "client success",
    "b2b",
    "negotiation",
    "pricing",
    "pipeline",
    "forecast",
    "revenue",
    "supply chain",
    "scm",
    "logistics",
    "procurement",
    "purchasing",
    "sourcing",
    "inventory",
    "demand planning",
    "order management",
    "operations",
    "finance",
    "financial",
    "controlling",
    "cost",
    "budget",
    "margin",
    "crm",
    "salesforce",
    "dynamics 365",
    "servicenow",
    "erp",
    "excel",
    "power bi",
    "english",
    "german",
    "deutsch",
]

DANI_PHRASES = {
    "locations": ["vienna", "wien", "austria", "osterreich", "oesterreich", "remote"],
    "titlewords": [
        "account manager",
        "key account manager",
        "account executive",
        "account coordinator",
        "sales manager",
        "sales specialist",
        "sales representative",
        "inside sales",
        "technical sales",
        "sales engineer",
        "sales operations",
        "sales analyst",
        "business development",
        "sales development",
        #"commercial analyst",
        "customer success",
        #"customer success manager",
        #"client success",
        "solutions consultant",
        "pre-sales",
        #"presales",
        "solution consultant",
        #"supply chain analyst",
        "supply chain specialist",
        "supply chain coordinator",
        #"procurement specialist",  #purchasing specialist is suitable
        "purchasing specialist",
        "buyer", #?
        "strategic sourcing",
        "logistics coordinator",
        "operations analyst",
        "demand planner",
        #"inventory planner",
        "order management",
        #"order coordinator",
        "pricing analyst",
        "revenue analyst",
        "finance analyst",
        "commercial finance",
    ],
    "banned_words": [
        "director",
        "head of",
        "chief",
        "vp",
        "vice president",
        "owner",
        "founder",
        "team lead",
        "teamleader",
        "teamleiter",
        "leiter",
        "principal",
        "intern",
        "internship",
        "trainee",
        "student",
        "software engineer",
        "developer",
        "data scientist",
        "full stack",
        "tester",
        "qa",
    ],
    "banned_capital_words": [],
    "highlighted_company_titles": [
        "badger meter",
        "deutsche telekom",
        "siemens",
        "dhl",
        "maersk",
        "kuehne",
        "schenker",
        "db schenker",
        "amazon",
        "microsoft",
        "oracle",
        "sap",
    ],
    "description_keywords_order": [
        "account manager",
        "key account",
        "account executive",
        "account management",
        "sales",
        "sales specialist",
        "inside sales",
        "technical sales",
        "sales operations",
        "business development",
        "sales development",
        "customer success",
        "client success",
        "b2b",
        "negotiation",
        "pricing",
        "pipeline",
        "forecast",
        "revenue",
        "supply chain",
        "scm",
        "logistics",
        "procurement",
        "purchasing",
        "sourcing",
        "inventory",
        "demand planning",
        "order management",
        "operations",
        "finance",
        "financial",
        "controlling",
        "cost",
        "budget",
        "margin",
        "crm",
        "salesforce",
        "dynamics 365",
        "servicenow",
        "erp",
        "excel",
        "power bi",
        "english",
        "german",
        "deutsch",
        "contract",
        "proposal",
        "tender",
        "rfp",
        "rfq",
        "quotation",
        "stakeholder",
        "customer",
        "presentation",
        "solution",
    ],
}
DANI_PHRASES["titlewords_dashed"] = [
    word.replace(" ", "-") for word in DANI_PHRASES["titlewords"]
]

DANI_SALARY_BEARABLE = 2600

DANI_KEYWORD_SCORING = {
    "sales_roles": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"account\s+manager": 1.3,
                r"key\s+account": 1.4,
                r"account\s+executive": 1.2,
                r"sales\s+specialist": 1.0,
                r"inside\s+sales": 1.0,
                r"technical\s+sales": 1.0,
                r"sales\s+engineer": 0.8,
                r"sales\s+representative": 0.9,
                r"sales\s+operations": 0.7,
                r"sales\s+analyst": 0.6,
                r"customer\s+success": 0.8,
                r"client\s+success": 0.6,
                r"account\s+management": 0.8,
                r"\bb2b\b": 0.3,
            },
        }
    },
    "business_development": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"business\s+development": 1.1,
                r"sales\s+development": 0.9,
                r"new\s+business": 0.6,
                r"lead\s+generation": 0.2,
                r"prospecting": 0.2,
                r"pipeline": 0.2,
            },
        }
    },
    "supply_chain": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"supply\s+chain": 1.1,
                r"\bscm\b": 0.8,
                r"logistics": 0.7,
                r"inventory": 0.6,
                r"demand\s+planning": 0.7,
                r"order\s+management": 0.6,
                r"operations": 0.3,
                r"warehouse": 0.3,
                r"distribution": 0.2,
                r"transport": 0.2,
            },
        }
    },
    "procurement_sourcing": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"procurement": 0.8,
                r"purchasing": 0.6,
                r"sourcing": 0.6,
                r"buyer": 0.5,
                r"category\s+management": 0.3,
                r"supplier": 0.2,
                r"vendor": 0.2,
            },
        }
    },
    "finance_pricing": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"pricing": 0.6,
                r"margin": 0.3,
                r"revenue": 0.3,
                r"forecast": 0.3,
                r"budget": 0.2,
                r"controlling": 0.3,
                r"finance": 0.2,
                r"financial\s+analysis": 0.5,
                r"cost": 0.2,
                r"tax": 0.1,
                r"credit\s+analysis": 0.3,
                r"risk": 0.1,
            },
        }
    },
    "tools_crm_erp": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"salesforce": 0.5,
                r"dynamics\s*365": 0.5,
                r"\bcrm\b": 0.3,
                r"\berp\b": 0.3,
                r"servicenow": 0.3,
                r"excel": 0.1,
                r"power\s+bi": 0.2,
                r"sap": 0.1,
            },
        }
    },
    "commercial_terms": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"negotiation": 0.4,
                r"contract": 0.3,
                r"proposal": 0.3,
                r"tender": 0.2,
                r"quotation": 0.2,
                r"\brfp\b": 0.2,
                r"\brfq\b": 0.2,
                r"stakeholder": 0.1,
                r"customer": 0.2,
                r"presentation": 0.1,
            },
        }
    },
    "seniority_negative": {
        "ignore_case": {
            "flags": re.IGNORECASE,
            "patterns": {
                r"senior": -0.2,
                r"lead": -0.2,
                r"head\s+of": -0.8,
                r"director": -1.0,
                r"principal": -0.9,
                r"vice\s+president": -1.0,
                r"\bvp\b": -1.0,
                r"(?:5|five)(\+)?\s+years\s+of": -0.6,
                r"7(\+)?\s+years\s+of": -1.2,
            },
        }
    },
}



# Each of the 63 stated interests maps to one bounded role phrase. Existing
# Sales/BD scores stay strongest; new synonyms contribute once per family.
DANI_INTERESTS = {
    "sales": ("Account Manager (international accounts)", "Key Account Manager", "Presales Consultant", "Business Development Analyst (international markets)", "FinTech Business Development"),
    "commercial_operations": ("Sales Operations Analyst", "Revenue Operations Analyst", "Commercial Analyst", "Pricing Analyst", "Revenue Analyst"),
    "procurement": ("Global Procurement Specialist", "Procurement Analyst", "Global Sourcing Specialist", "Strategic Buyer", "Procurement Manager", "Vendor Management Specialist", "Category Specialist", "Contract Manager"),
    "supply_chain": ("Global Supply Chain Analyst", "Supply Chain Planning Analyst", "Demand Planner"),
    "business_operations": ("Business Operations Analyst", "Product Operations Specialist", "Business Analyst", "Operations Consultant", "Process Improvement Specialist", "Business Intelligence Analyst"),
    "projects_it": ("International Project Coordinator", "PMO Analyst (international projects)", "Project Manager", "Implementation Consultant (international clients)", "IT Service Delivery Analyst", "IT Business Analyst"),
    "commercial_finance": ("Commercial Finance Analyst", "Financial Analyst", "FP&A Analyst (Financial Planning & Analysis)", "Business Controller", "Corporate Finance Analyst", "Financial Reporting Analyst", "Financial Operations Analyst"),
    "banking": ("Treasury Analyst", "Credit Risk Analyst", "Financial Risk Analyst", "Corporate Banking Analyst", "Relationship Manager - Corporate Banking", "Payments Analyst", "FinTech Business Analyst", "Transaction Monitoring Analyst", "AML/KYC Analyst", "Credit Analyst", "Financial Product Analyst", "Payments Business Analyst"),
    "investment": ("Investment Operations Analyst", "Capital Management Analyst", "M&A Analyst", "Corporate Development Analyst"),
    "supply_chain_finance": ("Procurement Finance Analyst", "Cost Analyst", "Supply Chain Finance Analyst", "Working Capital Analyst", "Spend Analyst", "Financial Planning Analyst - Supply Chain", "Cost Controller"),
}
DANI_ROLE_WEIGHTS = {"sales": .7, "commercial_operations": .6, "procurement": .6,
                     "supply_chain": .6, "business_operations": .45, "projects_it": .45,
                     "commercial_finance": .55, "banking": .4, "investment": .35,
                     "supply_chain_finance": .55}

# Dani's current first-choice roles.  This is a profile-score preference, not a
# collection or candidate filter: broader stated interests remain eligible.
DANI_PRIORITY_ROLE_PATTERNS = (
    r"business\s+development\s+manager.*fintech",
    r"(?:partnerships?\s+manager.*financial\s+services|financial\s+services.*partnerships?\s+manager)",
    r"corporate\s+sales\s+manager",
    r"merchant\s+acquisition\s+manager",
    r"payment\s+solutions\s+sales\s+manager",
    r"(?:corporate\s+banking\s+relationship\s+manager|relationship\s+manager.*corporate\s+banking)",
    r"client\s+relationship\s+manager.*financial\s+services",
    r"enterprise\s+account\s+executive",
    r"strategic\s+account\s+manager",
    r"(?:key\s+account\s+manager.*\bb2b\b|\bkam\b.*\bb2b\b)",
    r"business\s+development\s+manager",
    r"strategic\s+partnerships?\s+manager",
    r"commercial\s+development\s+manager",
    r"international\s+sales\s+manager",
    r"institutional\s+sales\s+associate",
    r"investment\s+solutions\s+sales",
    r"corporate\s+finance\s+business\s+development",
    r"(?:debt\s+financing|lending)\s+sales",
    r"investor\s+relations\s+associate",
    r"(?:m\s*&\s*a|mergers?\s*(?:&|and)\s*acquisitions?)\s+origination\s+associate",
)


def interest_pattern(label):
    text = re.sub(r"\s*\(.*?\)", "", label.lower())
    text = re.sub(r"^(?:global|international)\s+", "", text)
    aliases = {
        "presales consultant": r"(?:pre[ -]?sales|solutions?)\s+consultant",
        "fp&a analyst": r"(?:fp\s*&\s*a|financial planning (?:&|and) analysis)\s+analyst",
        "aml/kyc analyst": r"(?:aml(?:[/ &]+kyc)?|kyc)\s+analyst",
        "relationship manager - corporate banking": r"relationship manager.*corporate banking",
        "financial planning analyst - supply chain": r"financial planning analyst.*supply chain",
    }
    return r"\b(?:" + aliases.get(text, re.escape(text).replace(r"\ ", r"\s+")) + r")\b"


DANI_ROLE_PATTERNS = {
    family: [(interest_pattern(label), DANI_ROLE_WEIGHTS[family]) for label in labels]
    for family, labels in DANI_INTERESTS.items()
}
DANI_ROLE_PATTERNS["priority_commercial_finance"] = [
    (pattern, 1.6) for pattern in DANI_PRIORITY_ROLE_PATTERNS
]
# These already earn the preserved Sales/BD contributions.
DANI_ROLE_PATTERNS["sales"] = [(interest_pattern("Presales Consultant"), .8)]
DANI_ROLE_PATTERNS["projects_it"].append((r"\bprojektleiter\b", .6))
DANI_ROLE_PATTERNS["supply_chain"].append((r"\bdemand planning\b", .8))
# Remove the overlapping old role contribution when an extended family owns it.
DANI_KEYWORD_SCORING["sales_roles"]["ignore_case"]["patterns"].pop(r"sales\s+operations")
DANI_KEYWORD_SCORING["sales_roles"]["ignore_case"]["patterns"].pop(r"sales\s+analyst")
DANI_ROLE_PATTERNS["commercial_operations"].append((r"\bsales analyst\b", .6))
DANI_ROLE_PATTERNS["commercial_operations"].append((r"\bsales\s+operations\b", .7))
DANI_ROLE_PATTERNS["business_it_projects"] = (
    DANI_ROLE_PATTERNS.pop("business_operations") + DANI_ROLE_PATTERNS.pop("projects_it")
)
for _family, _patterns in DANI_ROLE_PATTERNS.items():
    DANI_KEYWORD_SCORING["roles_" + _family] = {
        "ignore_case": {"flags": re.IGNORECASE, "aggregation": "max", "patterns": dict(_patterns)}
    }


def role_contributions(title, description=""):
    """One strongest contribution per new family, including description ratio."""
    return {family: max(
        [weight for pattern, weight in patterns if re.search(pattern, title, re.IGNORECASE)] +
        [weight * .3 for pattern, weight in patterns if re.search(pattern, description, re.IGNORECASE)] + [0])
        for family, patterns in DANI_ROLE_PATTERNS.items()}


def is_candidate(posting, keywords):
    """Route broadly by search provenance or role evidence; select later."""
    if posting.get("matched_titlewords"):
        return True
    text = posting.get("title", "") + "\n" + posting.get("description", "")
    if re.search(r"\b(?:sales|account|supply chain|procurement|finance|financial)\b", posting.get("title", ""), re.IGNORECASE):
        return True
    if any(re.search(r"\b" + re.escape(word) + r"\b", text, re.IGNORECASE)
           for word in keywords.get("titlewords", [])):
        return True
    if any(role_contributions(text).values()):
        return True
    return any(re.search(pattern, text, re.IGNORECASE)
               for family in ("sales_roles", "business_development", "supply_chain", "procurement_sourcing", "finance_pricing")
               for pattern, points in DANI_KEYWORD_SCORING[family]["ignore_case"]["patterns"].items() if points > 0)


def title_excluded(posting, keywords):
    title = posting.get("title", "")
    return any(re.search(r"\b" + re.escape(word) + r"\b", title, re.IGNORECASE)
               for word in keywords.get("banned_words", [])) or any(
               re.search(r"\b" + re.escape(word) + r"\b", title)
               for word in keywords.get("banned_capital_words", []))


def score_adjustment(posting):
    """Apply Dani's non-Vienna location penalty."""
    locations = posting.get("locations") or []
    if locations and not any(
        "vienna" in location.lower() or re.search(r"\bwien\b", location, re.IGNORECASE)
        for location in locations
    ):
        return -DANI_NON_VIENNA_PENALTY
    return 0.0


# Main description keywords and output ordering evolve together.
DANI_ROLE_DISPLAY_TERMS = [re.sub(r"\s*\(.*?\)", "", label).lower()
                           for labels in DANI_INTERESTS.values() for label in labels]
DANI_MAIN_DESCRIPTION_KEYWORDS = list(dict.fromkeys(DANI_MAIN_DESCRIPTION_KEYWORDS + DANI_ROLE_DISPLAY_TERMS))
DANI_PHRASES["description_keywords_order"] = list(dict.fromkeys(
    DANI_PHRASES["description_keywords_order"] + DANI_ROLE_DISPLAY_TERMS))

# Saved current coverage (2026-11-03) has zero matching titles in several new
# families and no matching query provenance. These representative searches
# cover the gaps without issuing one search per interest.
DANI_ADDITIONAL_QUERIES = [
    "revenue operations", "procurement", "supply chain analyst", "business analyst",
    "project coordinator", "financial analyst", "payments", "investment operations",
    "controller", "sourcing",
]
DANI_PHRASES["titlewords"] = list(dict.fromkeys(DANI_PHRASES["titlewords"] + DANI_ADDITIONAL_QUERIES))
DANI_PHRASES["titlewords_dashed"] = [word.replace(" ", "-") for word in DANI_PHRASES["titlewords"]]

keywords: Mapping[str, list[str]] = DANI_PHRASES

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
