import re


CUSTOM_ROLE_OPTION = "Custom job title"

PROFESSION_CATEGORIES = {
    "Technology": [
        "Software Developer",
        "Python Developer",
        "Java Developer",
        "Web Developer",
        "Data Analyst",
        "Data Scientist",
        "AI/ML Engineer",
        "Cybersecurity",
        "IT Support",
        "Cloud/DevOps",
    ],
    "Business and Management": [
        "Business Analyst",
        "Project Manager",
        "Product Manager",
        "Operations Manager",
        "Management Trainee",
    ],
    "Sales and Marketing": [
        "Sales Executive",
        "Business Development",
        "Digital Marketing",
        "SEO Specialist",
        "Social Media Manager",
        "Marketing Manager",
    ],
    "Human Resources": [
        "HR Executive",
        "HR Manager",
        "Recruiter",
        "Talent Acquisition",
    ],
    "Finance and Accounting": [
        "Accountant",
        "Financial Analyst",
        "Banking",
        "Audit",
        "Finance Executive",
    ],
    "Design and Creative": [
        "UI/UX Designer",
        "Graphic Designer",
        "Content Writer",
        "Video Editor",
        "Creative Designer",
    ],
    "Other Professional Fields": [
        "Customer Support",
        "Customer Success",
        "Teacher/Educator",
        "Healthcare Administration",
        "Hospitality",
        "Retail",
        "Legal/Administrative",
    ],
}

INTERVIEW_DIFFICULTIES = [
    "Standard (Experience-matched)",
    "Foundational",
    "Intermediate",
    "Challenging",
]

_LEGACY_ROLE_ALIASES = {
    "machine learning engineer": ("Technology", "AI/ML Engineer"),
    "other": ("Other Professional Fields", CUSTOM_ROLE_OPTION),
}

_LEGACY_EXPERIENCE_MAP = {
    "fresher": 0.0,
    "less than 1 year": 0.5,
    "1-2 years": 1.5,
    "3-5 years": 4.0,
    "more than 5 years": 6.0,
}


def get_category_names():
    return list(PROFESSION_CATEGORIES.keys())


def get_roles_for_category(category):
    roles = list(PROFESSION_CATEGORIES.get(category, PROFESSION_CATEGORIES["Other Professional Fields"]))
    if CUSTOM_ROLE_OPTION not in roles:
        roles.append(CUSTOM_ROLE_OPTION)
    return roles


def infer_profession_category(role):
    """Infer the best matching profession category for a role title."""
    cleaned = str(role or "").strip()
    if not cleaned:
        return "Technology"
    lowered = cleaned.casefold()
    if lowered in _LEGACY_ROLE_ALIASES:
        return _LEGACY_ROLE_ALIASES[lowered][0]
    for category, roles in PROFESSION_CATEGORIES.items():
        if any(r.casefold() == lowered for r in roles):
            return category
    return "Other Professional Fields"


def resolve_role_selection(category, role):
    """Return (dropdown_role, custom_role_text) for pre-filling selectors."""
    cleaned = str(role or "").strip()
    roles = get_roles_for_category(category)
    lowered = cleaned.casefold()
    if lowered in _LEGACY_ROLE_ALIASES:
        mapped = _LEGACY_ROLE_ALIASES[lowered][1]
        if mapped in roles and mapped != CUSTOM_ROLE_OPTION:
            return mapped, ""
    for candidate_role in roles:
        if candidate_role != CUSTOM_ROLE_OPTION and candidate_role.casefold() == lowered:
            return candidate_role, ""
    if cleaned:
        return CUSTOM_ROLE_OPTION, cleaned
    return roles[0], ""


def format_experience_years(years):
    """Format numeric years of experience into a clear human-readable label."""
    try:
        value = round(float(years), 1)
    except (TypeError, ValueError):
        return "0 years (Fresher)"

    value = min(max(value, 0.0), 40.0)
    if value == 0.0:
        return "0 years (Fresher)"
    if value.is_integer():
        whole = int(value)
        return f"{whole} year" if whole == 1 else f"{whole} years"
    return f"{value:.1f} years"


def parse_experience_years(value, default=0.0):
    """Parse stored numeric or legacy experience strings into float years (0.0-40.0)."""
    if value is None:
        return float(default)
    if isinstance(value, (int, float)):
        return min(max(round(float(value), 1), 0.0), 40.0)

    text = str(value).strip()
    if not text:
        return float(default)
    lowered = text.casefold()
    if lowered in _LEGACY_EXPERIENCE_MAP:
        return _LEGACY_EXPERIENCE_MAP[lowered]

    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if match:
        parsed = round(float(match.group(1)), 1)
        return min(max(parsed, 0.0), 40.0)
    return float(default)
