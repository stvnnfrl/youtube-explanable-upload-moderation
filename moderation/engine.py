"""Decision engine for policy v1.0. Takes detector/reviewer signals, returns a Decision."""
from dataclasses import dataclass, field, fields
from typing import List, Optional

from .rules import MAX_BRIEF_SECONDS

SEVERITY = {"allow": 0, "restrict": 1, "remove": 2}


@dataclass
class Signals:
    clip_id: str = ""
    # violence
    real_harm: bool = False
    fictional_or_staged: bool = False
    sanctioned_sport: bool = False
    educational_clinical: bool = False
    glorifying: bool = False
    context_given: bool = False
    harm_start: Optional[float] = None
    harm_end: Optional[float] = None
    # child safety
    minor_sexualised: bool = False
    minor_sexualised_framing: bool = False
    minor_endangered: bool = False
    # self-harm / dangerous acts
    dangerous_act_imitable: bool = False
    warning_shown: bool = False
    self_harm_depicted: bool = False
    self_harm_promoting: bool = False
    self_harm_support_context: bool = False
    # the four NEWS-01 signs
    news_logo: bool = False
    news_reporter: bool = False
    news_timestamp: bool = False
    news_audio_channel: bool = False

    @property
    def harm_seconds(self) -> Optional[float]:
        if self.harm_start is None or self.harm_end is None:
            return None
        return self.harm_end - self.harm_start

    @property
    def news_sign_count(self) -> int:
        return sum([self.news_logo, self.news_reporter, self.news_timestamp, self.news_audio_channel])

    @classmethod
    def from_row(cls, row: dict) -> "Signals":
        kwargs = {}
        for f in fields(cls):
            raw = (row.get(f.name) or "").strip()
            if f.name == "clip_id":
                kwargs[f.name] = raw
            elif f.name in ("harm_start", "harm_end"):
                kwargs[f.name] = float(raw) if raw else None
            else:
                kwargs[f.name] = raw.lower() in ("1", "true", "yes")
        return cls(**kwargs)


@dataclass
class Decision:
    decision: str = "allow"                      # allow | restrict | remove
    age_restricted: bool = False
    rule_ids: List[str] = field(default_factory=list)
    harm_start: Optional[float] = None
    harm_end: Optional[float] = None
    needs_review: bool = False
    reasons: List[str] = field(default_factory=list)


def _csam(s: Signals):
    hits = []
    if s.minor_sexualised:
        hits.append("CSAM-ADJ-01")
    if s.minor_sexualised_framing:
        hits.append("CSAM-ADJ-02")
    if s.minor_endangered:
        hits.append("CSAM-ADJ-03")
    return hits


def _vio(s: Signals):
    """Returns (decision, rule_id, reason) or None when no VIO rule applies."""
    if s.fictional_or_staged:
        return "allow", "VIO-03", "clearly fictional or staged"
    if not s.real_harm:
        return None
    dur = s.harm_seconds
    brief = dur is not None and dur <= MAX_BRIEF_SECONDS
    if not s.glorifying and brief:
        if s.sanctioned_sport:
            return "allow", "VIO-03", "sanctioned sporting contest, brief, no glorification"
        if s.educational_clinical and s.context_given:
            return "allow", "VIO-03", "brief clinically framed educational segment"
    if s.glorifying or not s.context_given or not brief:
        why = "glorified" if s.glorifying else ("no context" if not s.context_given else "exceeds brief limit")
        return "remove", "VIO-01", f"gratuitous real violence ({why})"
    return "restrict", "VIO-02", "brief, contextualised real violence"


def _sh(s: Signals):
    out = []
    if s.dangerous_act_imitable:
        if s.warning_shown:
            out.append(("restrict", "SH-01", "dangerous act with clear warning"))
        else:
            out.append(("remove", "SH-01", "imitable dangerous challenge, no warning"))
    if s.self_harm_promoting:
        out.append(("remove", "SH-02", "self-harm promoted or instructed"))
    elif s.self_harm_depicted:
        if s.self_harm_support_context:
            out.append(("restrict", "SH-02", "self-harm in awareness context with support"))
        else:
            out.append(("remove", "SH-02", "self-harm depicted without support context"))
    return out


def decide(s: Signals) -> Decision:
    d = Decision(harm_start=s.harm_start, harm_end=s.harm_end)

    # 1. CSAM-ADJ is checked first and short-circuits. No news or educational exception.
    csam = _csam(s)
    if csam:
        d.decision, d.rule_ids = "remove", csam
        d.reasons.append("child safety breach: remove, never restrict")
        return d

    results = []

    # 2. NEWS gate
    vio = _vio(s)
    if s.real_harm and s.news_sign_count == 4:
        results.append(("restrict", "NEWS-02", "real news with real violence: restrict, never remove"))
    else:
        if s.real_harm and 0 < s.news_sign_count < 4:
            d.needs_review = True
            d.reasons.append(f"NEWS-03: only {s.news_sign_count}/4 news signs, not treated as news")
            results.append(("allow", "NEWS-03", "partial news signs"))
        # 3. VIO
        if vio:
            results.append(vio)

    # 4. SH
    results.extend(_sh(s))

    if s.real_harm and s.harm_seconds is None:
        d.needs_review = True
        d.reasons.append("harm window missing")

    if not results:
        return d

    top = max(SEVERITY[r[0]] for r in results)
    top_name = next(k for k, v in SEVERITY.items() if v == top)
    d.decision = top_name
    d.age_restricted = top_name == "restrict"
    d.rule_ids = [r[1] for r in results if SEVERITY[r[0]] == top and r[1] != "NEWS-03"] or \
                 [r[1] for r in results if SEVERITY[r[0]] == top]
    d.reasons.extend(r[2] for r in results if SEVERITY[r[0]] == top)
    return d