"""The bureau checklist.

A claim is not a conclusion. This module takes the structured facts a
checker has gathered about a claim and returns the flags the bureau
would raise, plus a *suggested* stamp. The stamp logic never overclaims:
when key evidence is missing, the suggestion stays NOT PROVEN YET.

Flags (each one is a question the claim has not answered yet):

- MISSING_DENOMINATOR        a count or percentage with nothing under it
- AVERAGE_WITHOUT_DISTRIBUTION  a mean with no spread behind it
- SILENCE_UNCOUNTED          only the replies/survivors were counted
- NO_FALSIFIER               nothing named that would prove it wrong
- RANKING_WITHOUT_GAP        "first beat second" — by how much?
- GUEST_LIST_SAMPLE          a big sample that was preselected at the door

Stamps: PROVEN / DEBUNKED / EXPLAINED / NOT PROVEN YET.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Flag(str, Enum):
    MISSING_DENOMINATOR = "MISSING_DENOMINATOR"
    AVERAGE_WITHOUT_DISTRIBUTION = "AVERAGE_WITHOUT_DISTRIBUTION"
    SILENCE_UNCOUNTED = "SILENCE_UNCOUNTED"
    NO_FALSIFIER = "NO_FALSIFIER"
    RANKING_WITHOUT_GAP = "RANKING_WITHOUT_GAP"
    GUEST_LIST_SAMPLE = "GUEST_LIST_SAMPLE"


FLAG_QUESTIONS = {
    Flag.MISSING_DENOMINATOR: "Out of how many? A numerator without a denominator is a suspect without an address.",
    Flag.AVERAGE_WITHOUT_DISTRIBUTION: "What does the spread look like? A mean can be a disguise.",
    Flag.SILENCE_UNCOUNTED: "Who stayed silent, and were they counted? Count the quiet posts too.",
    Flag.NO_FALSIFIER: "What would prove this wrong? A claim with no falsifier cannot lose, so it cannot win either.",
    Flag.RANKING_WITHOUT_GAP: "First beat second — by how much? Order is not evidence; the distance is.",
    Flag.GUEST_LIST_SAMPLE: "Who was allowed in? A big sample can still be a guest list.",
}


class Stamp(str, Enum):
    PROVEN = "PROVEN"
    DEBUNKED = "DEBUNKED"
    EXPLAINED = "EXPLAINED"
    NOT_PROVEN_YET = "NOT PROVEN YET"


@dataclass
class Claim:
    """Structured facts gathered about one claim.

    Only `text` is required. Everything else is evidence the checker
    either has or does not have — leaving a field empty is honest,
    and the checklist will say so.
    """

    text: str
    numerator: float | None = None
    denominator: float | None = None
    average: float | None = None
    distribution: str | None = None  # median / spread / top-holder notes
    silence_count: int | None = None  # non-respondents, quiet rooms, dropouts
    falsifier: str | None = None  # what observation would prove it wrong
    ranking: str | None = None  # e.g. "ranked #1 of 40 products"
    ranking_gap: str | None = None  # e.g. "51 vs 49" or "99 vs 1"
    admission: str | None = None  # who was allowed into the sample, and how
    preselected: bool = False  # sample admission was filtered in advance
    evidence_for: bool = False  # direct evidence supporting the claim
    evidence_against: bool = False  # direct evidence contradicting the claim
    explained_by: str | None = None  # a mundane mechanism that accounts for it


@dataclass
class Report:
    claim: str
    flags: list[Flag] = field(default_factory=list)
    stamp: Stamp = Stamp.NOT_PROVEN_YET
    rate: float | None = None  # numerator / denominator, when both exist

    def render(self) -> str:
        lines = [f"Claim: {self.claim}"]
        if self.rate is not None:
            lines.append(f"Rate: {self.rate:.4g} (numerator over denominator)")
        if self.flags:
            lines.append("Flags:")
            for flag in self.flags:
                lines.append(f"  - {flag.value}: {FLAG_QUESTIONS[flag]}")
        else:
            lines.append("Flags: none — every checklist question has an answer.")
        lines.append(f"Suggested stamp: {self.stamp.value}")
        return "\n".join(lines)


def check_claim(claim: Claim) -> Report:
    flags: list[Flag] = []

    if claim.numerator is not None and not claim.denominator:
        flags.append(Flag.MISSING_DENOMINATOR)
    if claim.average is not None and not claim.distribution:
        flags.append(Flag.AVERAGE_WITHOUT_DISTRIBUTION)
    if claim.silence_count is None:
        flags.append(Flag.SILENCE_UNCOUNTED)
    if not claim.falsifier:
        flags.append(Flag.NO_FALSIFIER)
    if claim.ranking and not claim.ranking_gap:
        flags.append(Flag.RANKING_WITHOUT_GAP)
    if claim.preselected and not claim.admission:
        flags.append(Flag.GUEST_LIST_SAMPLE)

    rate = None
    if claim.numerator is not None and claim.denominator:
        rate = claim.numerator / claim.denominator

    stamp = _suggest_stamp(claim, flags)
    return Report(claim=claim.text, flags=flags, stamp=stamp, rate=rate)


def _suggest_stamp(claim: Claim, flags: list[Flag]) -> Stamp:
    # A mundane mechanism that fully accounts for the observation wins
    # over both belief and debunking: the mystery is explained.
    if claim.explained_by and not claim.evidence_for:
        return Stamp.EXPLAINED
    # Direct contradiction debunks, whatever else is missing.
    if claim.evidence_against and not claim.evidence_for:
        return Stamp.DEBUNKED
    # PROVEN is earned only with direct evidence AND a clean checklist.
    # Any open flag keeps the stamp at NOT PROVEN YET — never overclaim.
    if claim.evidence_for and not flags and not claim.evidence_against:
        return Stamp.PROVEN
    return Stamp.NOT_PROVEN_YET
