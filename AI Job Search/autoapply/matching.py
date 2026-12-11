"""Deterministic job scoring (0-100) and classification.

This is the always-available evaluator. A Claude-based evaluator (phase 4)
can add a second opinion, but it never overrides a hard NOT ELIGIBLE here.

Classes:
  HIGH MATCH          score >= 70 and no blocker
  POTENTIAL MATCH     50 <= score < 70 and no blocker
  NOT ELIGIBLE        a hard blocker (seniority far above, wrong function,
                      location the candidate cannot work in), or score < 50
  NEEDS HUMAN REVIEW  information missing or ambiguous (no description,
                      unknown location, experience requirement unclear)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .candidate import Candidate

RULES_VERSION = "rules-8"

HIGH, POTENTIAL, NOT_ELIGIBLE, REVIEW = "HIGH MATCH", "POTENTIAL MATCH", "NOT ELIGIBLE", "NEEDS HUMAN REVIEW"

# Title must look like an individual-contributor software engineering role.
TITLE_POSITIVE = re.compile(
    r"\b(software|backend|back[- ]end|full[- ]?stack|platform|sde|swe|developer|"
    r"engineer|programmer|member of technical staff|mts)\b", re.I)
TITLE_ENGINEERING = re.compile(r"\b(engineer|developer|sde|swe|programmer|member of technical staff|mts)\b", re.I)
# Hard exclusions: wrong level or wrong function.
TITLE_EXCLUDE = [
    (re.compile(r"\b(intern|internship|apprentice|new grad|graduate|fresher|trainee|campus|university)\b", re.I), "entry-level / intern role"),
    (re.compile(r"\b(principal|distinguished|fellow|director|vp|vice president|head of|chief)\b", re.I), "far above target level"),
    (re.compile(r"\b(manager|management)\b", re.I), "people-management role"),
    (re.compile(r"\b(qa|test engineer|sdet|quality assurance|automation tester|engineer in test|"
                r"developer in test|test automation|ui test|test|system testing|testing and automation|quality engineer)\b", re.I), "QA / test role"),
    (re.compile(r"\b(ios|android|mobile|flutter|react native)\b", re.I), "mobile role"),
    (re.compile(r"\b(data scientist|machine learning scientist|research scientist|applied scientist)\b", re.I), "research / data-science role"),
    (re.compile(r"\b(sales|account executive|recruiter|designer|product manager|marketing|support engineer|"
                r"solutions? (engineer|architect)|customer|consultant|consulting engineer|technical writer|"
                r"value engineer|technical services engineer|courseware|demo engineer\w*|trainer|instructor)\b", re.I),
     "non-engineering function (sales / support / consulting / training)"),
    (re.compile(r"\b(hardware|firmware|asic|rtl|silicon|fpga|analog|embedded|verification|validation|drivers?|"
                r"kernel|bsp|soc|post-silicon|pre-silicon|cpu architecture|gpu architecture|power & performance)\b", re.I),
     "hardware / embedded / driver role"),
]
# Engineering, but a different discipline from backend / full-stack software work.
ADJACENT = re.compile(r"\b(data engineer|data engineering|analytics engineer|machine learning engineer|ml engineer|"
                      r"ai engineer|mlops|devops|site reliability|sre|security engineer|network engineer|"
                      r"forward deployed|cloud engineer|infrastructure engineer|database engineer|dba|"
                      r"reliability engineer|application engineer|applications engineer|applications developer|"
                      r"business intelligence|bi engineer|server administrat\w*|system administrat\w*|"
                      r"network delivery|network operations|site operations|it engineer|desktop support|"
                      # business-systems / CRM platform development, not backend product engineering
                      r"salesforce|netsuite|servicenow|workday|sap|oracle ebs|oracle cloud|oracle fusion|epm|erp|"
                      r"hcm|dynamics 365|crm|"
                      # customer-deployment, IT and operations roles
                      r"deployment engineer|workato|it automation|enterprise architecture|cloud operations|"
                      r"operations engineer|production engineer|database operations)\b", re.I)
# Frontend-only roles (a full-stack title that mentions a front end is kept).
FRONTEND = re.compile(r"\b(front[- ]?end|ui engineer|ui developer|react developer|angular developer|web developer)\b", re.I)
FULLSTACK = re.compile(r"\bfull[- ]?stack\b", re.I)
STAFF = re.compile(r"\b(staff|lead|architect|sr\.? staff)\b", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|iii|3|l5|sde ?iii|swe ?iii)\b", re.I)
JUNIOR = re.compile(r"\b(junior|jr\.?|associate|entry[- ]level|l3)\b|\b(sde|swe|engineer|developer)\s+i\b(?!i)", re.I)

# "5+ years", "minimum of 4 years", "3-5 years", "at least 6 yrs"
EXP_RANGE = re.compile(r"(\d{1,2})\s*(?:-|to|–)\s*(\d{1,2})\s*\+?\s*(?:years|yrs)", re.I)
EXP_MIN = re.compile(r"(?:(?:minimum|min\.?|at least)\s*(?:of\s*)?)?(\d{1,2})\s*\+?\s*(?:years|yrs)", re.I)

INDIA_WORDS = ("india", "bengaluru", "bangalore", "hyderabad", "pune", "chennai", "gurugram", "gurgaon",
               "noida", "mumbai", "delhi", "kolkata", "ahmedabad", "karnataka", "telangana", "maharashtra",
               "tamil nadu", "haryana")
# Places a remote role is commonly tied to that the candidate cannot work from.
ELSEWHERE = re.compile(r"\b(united states|usa|u\.s\.|us|canada|americas|north america|latam|latin america|"
                       r"brazil|mexico|argentina|colombia|australia|new zealand|japan|korea|china|philippines|"
                       r"indonesia|vietnam|thailand|israel|south africa|california|new york|texas|washington|"
                       r"seattle|san francisco|austin|toronto|vancouver|sydney|melbourne|tokyo)\b", re.I)


@dataclass
class Evaluation:
    score: int
    classification: str
    reasons: list[str] = field(default_factory=list)
    experience_min_years: float | None = None


def _norm_skill(s: str) -> str:
    return re.sub(r"[^a-z0-9+#]", "", s.lower())


def experience_required(text: str | None) -> float | None:
    """Smallest stated minimum in the posting, from the qualifications text.
    Returns None when nothing parseable is there."""
    if not text:
        return None
    found: list[float] = []
    for m in EXP_RANGE.finditer(text):
        lo, hi = int(m.group(1)), int(m.group(2))
        if lo <= hi <= 30:
            found.append(lo)
    for m in EXP_MIN.finditer(text):
        n = int(m.group(1))
        ctx = text[max(0, m.start() - 40): m.end() + 60].lower()
        if n <= 25 and ("experience" in ctx or "industry" in ctx or "professional" in ctx):
            found.append(n)
    return min(found) if found else None


def location_verdict(location: str | None, workplace: str | None, candidate: Candidate) -> tuple[int, str | None, str]:
    """Return (points out of 15, blocker or None, note). A multi-location
    posting is judged by its best location for the candidate."""
    if not location:
        return 5, None, "location not stated"
    loc = location.lower()
    if any(c.lower() in loc for c in candidate.preferred_cities):
        return 15, None, f"in a preferred city ({location})"
    if any(c.lower() in loc for c in candidate.acceptable_cities):
        return 10, None, f"in India but not Bengaluru ({location})"
    if any(w in loc for w in INDIA_WORDS):
        return 13 if ("remote" in loc or workplace == "remote") else 8, None, f"India ({location})"
    if any(c.lower() in loc for c in candidate.abroad_countries):
        return 7, None, f"abroad in an allowed country ({location}); needs visa sponsorship"
    if "remote" in loc or workplace == "remote":
        if ELSEWHERE.search(loc):
            return 0, f"remote, but tied to a country you cannot work in ({location})", location
        return 6, "REVIEW", f"remote, eligible countries not stated ({location})"
    return 0, f"location {location} is outside your allowed countries", location


def evaluate(title: str, description: str | None, location: str | None, workplace: str | None,
             candidate: Candidate) -> Evaluation:
    reasons: list[str] = []
    blockers: list[str] = []
    review: list[str] = []
    years = candidate.years_experience
    level_cap = False

    # ---- title (30) -------------------------------------------------------
    title_pts = 0
    if not TITLE_POSITIVE.search(title) or not TITLE_ENGINEERING.search(title):
        blockers.append(f"title '{title}' is not a software engineering role")
    for pattern, why in TITLE_EXCLUDE:
        if pattern.search(title):
            blockers.append(f"title: {why}")
            break
    if not blockers:
        if any(t.lower() == title.lower() for t in candidate.target_titles):
            title_pts = 30
        elif ADJACENT.search(title):
            title_pts = 12
            review.append("adjacent discipline (data / ML / SRE / security / business systems / ops / deployment), not core backend")
        elif FRONTEND.search(title) and not FULLSTACK.search(title):
            title_pts = 12
            review.append("frontend-focused role; your profile is backend / distributed systems")
        elif STAFF.search(title):
            title_pts = 12
            review.append("Staff / Lead level: usually 8+ years; check the bar")
        elif SENIOR.search(title):
            title_pts = 28
        elif JUNIOR.search(title):
            title_pts = 14
            level_cap = True
            reasons.append("title reads junior for your experience; capped at POTENTIAL MATCH")
        else:
            title_pts = 25
        reasons.append(f"title fits ({title_pts}/30)")

    # ---- experience (25) --------------------------------------------------
    exp_min = experience_required(description)
    if exp_min is None:
        exp_pts = 15
        if description:
            reasons.append("no experience requirement stated")
        else:
            review.append("no job description fetched")
    elif exp_min > years + 1.0:
        exp_pts = 0
        blockers.append(f"asks for {exp_min:g}+ years; you have {years:g}")
    elif exp_min > years:
        exp_pts = 15
        review.append(f"asks for {exp_min:g}+ years, slightly above your {years:g}")
    elif exp_min < years - 4:
        exp_pts = 15
        reasons.append(f"asks for {exp_min:g}+ years; may be below your level")
    else:
        exp_pts = 25
        reasons.append(f"experience fits ({exp_min:g}+ asked, {years:g} held)")

    # ---- skills (30) ------------------------------------------------------
    skill_pts = 0
    if description:
        text = _norm_skill(description)
        prim = [s for s in candidate.skills_primary if _norm_skill(s) and _norm_skill(s) in text]
        sec = [s for s in candidate.skills_secondary if _norm_skill(s) and _norm_skill(s) in text]
        skill_pts = min(30, 4 * len(prim) + 2 * len(sec))
        if prim or sec:
            reasons.append(f"skills matched: {', '.join(dict.fromkeys(prim + sec))} ({skill_pts}/30)")
        else:
            reasons.append("no listed skill found in the description")
    else:
        skill_pts = 10

    # ---- location (15) ----------------------------------------------------
    loc_pts, loc_block, loc_note = location_verdict(location, workplace, candidate)
    if loc_block == "REVIEW":
        review.append(loc_note)
    elif loc_block:
        blockers.append(loc_block)
    else:
        reasons.append(f"location: {loc_note}")
        if not location:
            review.append("location not stated")

    score = max(0, min(100, title_pts + exp_pts + skill_pts + loc_pts))
    if blockers:
        return Evaluation(min(score, 40), NOT_ELIGIBLE, blockers + reasons, exp_min)
    if review:
        return Evaluation(score, REVIEW, review + reasons, exp_min)
    if score >= 70 and not level_cap:
        return Evaluation(score, HIGH, reasons, exp_min)
    if score >= 50:
        return Evaluation(score, POTENTIAL, reasons, exp_min)
    return Evaluation(score, NOT_ELIGIBLE, [f"score {score} below 50"] + reasons, exp_min)


def make_title_filter():
    """Cheap pre-filter used while listing a board: keep anything that might be
    an engineering role, so the full evaluator sees it and records a verdict."""
    def keep(title: str) -> bool:
        return bool(TITLE_POSITIVE.search(title or "") and TITLE_ENGINEERING.search(title or ""))
    return keep


def make_location_filter(candidate: Candidate, regions: list[str]):
    """Decide whether to spend a request on the description."""
    words = [w.lower() for w in (list(INDIA_WORDS) + candidate.preferred_cities + candidate.acceptable_cities
                                 + candidate.abroad_countries + list(regions or []))]

    def keep(location: str | None) -> bool:
        if not location:
            return True
        loc = location.lower()
        return "remote" in loc or any(w in loc for w in words)
    return keep
