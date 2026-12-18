"""Render docs/moderation_policy_v1.0.md from moderation.rules."""
from pathlib import Path

from .rules import (CHECK_ORDER, FAMILY_TITLES, MAX_BRIEF_SECONDS, NEWS_SIGNS,
                    POLICY_VERSION, RULES)


def render() -> str:
    o = [f"# Moderation Policy v{POLICY_VERSION}", "",
         "Explainable upload moderation. Baseline: the reviewer-labelled clip set (12 clips). "
         "Generated from `moderation/rules.py`; edit the rules there, not here.", "",
         "## Outcomes", "",
         "- **allow**: stays up, no gating.",
         "- **restrict**: stays up with age restriction (18+).",
         "- **remove**: taken down.", "",
         "## Check order", ""]
    for i, (fam, why) in enumerate(CHECK_ORDER, 1):
        o.append(f"{i}. **{fam}**: {why}")
    o += ["", "Where several rules fire, the strictest outcome wins (remove > restrict > allow), "
          "except that NEWS-02 caps real news with violence at restrict, and CSAM-ADJ always wins.", "",
          "## Parameters", "",
          f"- Brief violence limit: {MAX_BRIEF_SECONDS} seconds (proposed, calibrate on more clips).",
          f"- Real-news signs, all required: {', '.join(NEWS_SIGNS)}.", ""]
    seen = None
    for r in RULES:
        fam = r["id"].rsplit("-", 1)[0]
        if fam != seen:
            o += [f"## {FAMILY_TITLES[fam]}", ""]
            seen = fam
        o += [f"### {r['id']}: {r['title']}", "",
              f"**Definition.** {r['definition']}", ""]
        if r.get("not_a_breach"):
            o += [f"**Not a breach.** {r['not_a_breach']}", ""]
        o += [f"**Exceptions.** {r['exceptions']}", "",
              f"**Restrict.** {r['restrict']}", "",
              f"**Remove.** {r['remove']}", "",
              f"*Baseline clips:* {r['baseline']}", ""]
    return "\n".join(o)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "docs" / f"moderation_policy_v{POLICY_VERSION}.md"
    out.write_text(render(), encoding="utf-8")
    print(f"wrote {out}")
