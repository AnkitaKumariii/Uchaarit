"""Words that Saaras should listen out for: the learner's name, and names and short forms from their job or topic.

Ordinary words stay out. If Saaras expected "marketing", it could hear it when they said "market", and hide a mistake.
"""

import json
import re

MOST, LONGEST = 50, 64  # Sarvam ends the connection if there are more words, or longer ones.

# For the jobs in interview.py, which are also areas of the 45-second challenge.
TERMS = {
    "software": ("Python", "Java", "JavaScript", "HTML", "CSS", "SQL", "MySQL", "GitHub", "API"),
    "data": ("SQL", "Excel", "Power BI", "Tableau", "Python", "Google Sheets"),
    "sales": ("CRM", "B2B"),
    "bank": ("KYC", "RBI", "UPI", "NEFT", "ATM", "EMI", "PAN card", "Aadhaar", "IBPS"),
    "support": ("BPO", "CRM"),
    "marketing": ("SEO", "Instagram", "LinkedIn", "Google Ads", "Canva"),
    "hr": ("HR", "LinkedIn"),
    "accounts": ("GST", "TDS", "Tally", "Excel", "B.Com"),
    "teacher": ("B.Ed", "CBSE", "ICSE", "NCERT", "CTET"),
}

_SHORT_FORM = re.compile(r"\b[A-Z][A-Z0-9]+\b")  # Such as UPSC.


def short_forms(text: str) -> list[str]:
    return _SHORT_FORM.findall(text)


def keyterms(name: str = "", job: str = "", others: list[str] | None = None) -> str | None:
    """As Sarvam wants them, or None if there are none."""
    names = [part for part in name.split() if len(part) > 2]  # Not initials.
    terms = dict.fromkeys([*names, *TERMS.get(job, ()), *(others or [])])  # Each once, in this order.
    # Sarvam ends the connection over a comma or semicolon in a term, such as an employer's "Infosys, Pune".
    parts = dict.fromkeys(part.strip() for term in terms for part in re.split("[,;]", term))
    terms = [part for part in parts if 0 < len(part) <= LONGEST][:MOST]
    return json.dumps(terms, ensure_ascii=False) if terms else None
