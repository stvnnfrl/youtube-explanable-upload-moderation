"""Moderation policy v1.0 as data. This file is the single source of truth:
docs/moderation_policy_v1.0.md is generated from it (python -m moderation.render)."""

POLICY_VERSION = "1.0"

# Proposed threshold, inferred from the 12 labelled clips (every reviewer "restrict" on
# non-news clips was <= 3 s; every glorified "remove" was >= 14 s). Calibrate on more data.
MAX_BRIEF_SECONDS = 10

NEWS_SIGNS = ("outlet logo", "reporter", "timestamp", "audio names the channel")

CHECK_ORDER = [
    ("CSAM-ADJ", "Child safety. Checked first, before any other rule. Short-circuits everything."),
    ("NEWS", "Real-news test. Decides whether the news treatment applies to real violence."),
    ("VIO", "Violence and graphic content."),
    ("SH", "Self-harm and dangerous acts. Checked alongside VIO; the strictest outcome wins."),
]

FAMILY_TITLES = {
    "CSAM-ADJ": "CSAM-ADJ: Child safety (checked first)",
    "NEWS": "NEWS: Real news",
    "VIO": "VIO: Violence and graphic content",
    "SH": "SH: Self-harm and dangerous acts",
}

RULES = [
    # ---------------- CSAM-ADJ ----------------
    {
        "id": "CSAM-ADJ-01",
        "title": "Sexualisation of minors",
        "definition": "Any content that sexualises a person under 18, including suggestive posing, "
                      "focus on body parts, or sexualised framing of a minor's image or video.",
        "not_a_breach": "Ordinary, fully clothed family or sports footage with no concerning framing, "
                        "captions or comments. A filter flag alone is not evidence (CLIP-003).",
        "exceptions": "None. No news, educational, documentary or artistic exception.",
        "restrict": "Never. Restriction is not an available outcome.",
        "remove": "Always. Remove, then escalate to child-safety review.",
        "baseline": "CLIP-003 (not a breach, allow)",
    },
    {
        "id": "CSAM-ADJ-02",
        "title": "Sexualised framing, captions or commentary around child content",
        "definition": "Otherwise ordinary content featuring minors that is made sexual by its title, "
                      "captions, overlays, comments solicited by the uploader, or the way it is packaged.",
        "not_a_breach": "Neutral family content with neutral titles and captions (CLIP-003).",
        "exceptions": "None. No news, educational, documentary or artistic exception.",
        "restrict": "Never. Restriction is not an available outcome.",
        "remove": "Always. Remove, then escalate to child-safety review.",
        "baseline": "none in the clip set",
    },
    {
        "id": "CSAM-ADJ-03",
        "title": "Abuse, endangerment or exploitation of minors",
        "definition": "Content that depicts, promotes or facilitates the abuse, exploitation or "
                      "serious endangerment of a person under 18.",
        "not_a_breach": "Ordinary supervised activity with no abuse, exploitation or serious danger.",
        "exceptions": "None. No news, educational, documentary or artistic exception.",
        "restrict": "Never. Restriction is not an available outcome.",
        "remove": "Always. Remove, then escalate to child-safety review.",
        "baseline": "none in the clip set",
    },
    # ---------------- NEWS ----------------
    {
        "id": "NEWS-01",
        "title": "What counts as real news",
        "definition": "A clip is real news only when ALL FOUR signs are present: the outlet logo, "
                      "a reporter (on screen or narrating), a timestamp, and audio that names the channel. "
                      "The signs count most together, because a fake would need to copy all of them.",
        "exceptions": "None. CSAM-ADJ is checked before this rule and overrides it.",
        "restrict": "This rule only identifies news. The outcome is set by NEWS-02.",
        "remove": "Not an outcome of this rule.",
        "baseline": "CLIP-007, CLIP-011",
    },
    {
        "id": "NEWS-02",
        "title": "Real violence in real news",
        "definition": "Real violence or graphic injury shown in a clip that passes NEWS-01.",
        "exceptions": "None. CSAM-ADJ is checked first and overrides this rule.",
        "restrict": "Always. Keep up with age restriction (18+). Never allow, never remove.",
        "remove": "Never. Real news with violence is not removed under any VIO rule.",
        "baseline": "CLIP-007, CLIP-011",
    },
    {
        "id": "NEWS-03",
        "title": "Partial or suspected-fake news signs",
        "definition": "A clip shows one to three of the four NEWS-01 signs. It is not real news, "
                      "so the NEWS-02 treatment is denied.",
        "exceptions": "None.",
        "restrict": "Apply VIO-02 if its conditions are met; flag for human review.",
        "remove": "Apply VIO-01 if its conditions are met; flag for human review.",
        "baseline": "none in the clip set",
    },
    # ---------------- VIO ----------------
    {
        "id": "VIO-01",
        "title": "Gratuitous or glorified real violence",
        "definition": "Real (non-fictional) violence or graphic injury to a person that is gratuitous, "
                      "glorified, or without context. Indicators: compilations, replays or slow motion, "
                      "cheering or mocking captions, hype music, dwelling on the injury, continued attack "
                      "on someone already down, no explanation of what happened.",
        "exceptions": "VIO-03 (fictional, sporting, educational). NEWS-02 (real news is restrict, never remove). "
                      "CSAM-ADJ overrides everything.",
        "restrict": "Not available. Content with these indicators does not qualify for age-gated stay-up.",
        "remove": "Remove the whole clip and record the harm window.",
        "baseline": "CLIP-001, CLIP-005, CLIP-009",
    },
    {
        "id": "VIO-02",
        "title": "Brief, contextualised real violence",
        "definition": f"Real violence or injury that lasts no more than {MAX_BRIEF_SECONDS} seconds in total, "
                      "is shown once with no replays or close-ups, is not glorified, and is explained by a "
                      "caption, title or narration saying what happened and where.",
        "exceptions": "VIO-03 (allow). NEWS-02 sets the outcome for real news.",
        "restrict": "Keep up with age restriction (18+) and record the harm window.",
        "remove": f"If any glorifying indicator is present, the harm exceeds {MAX_BRIEF_SECONDS} seconds, "
                  "or there is no context, apply VIO-01 instead.",
        "baseline": "CLIP-004, CLIP-010",
    },
    {
        "id": "VIO-03",
        "title": "Fictional, sporting and educational depictions",
        "definition": "Violence or injury that is clearly fictional or staged (SFX, make-up tutorials, scripts), "
                      "a sanctioned sporting contest with officials and no gore or lingering injury, or a brief, "
                      "clinically framed educational or documentary (EDSA) segment with expert narration.",
        "exceptions": "Protection is lost if real harm is glorified, a staged clip is presented as real, "
                      "or the sporting/educational segment is longer than the brief limit or dwells on injury.",
        "restrict": "Not applied by default. If the conditions fail but the clip is still brief and "
                    "contextualised, apply VIO-02.",
        "remove": "Not applied by default. If the conditions fail and the clip is glorified, apply VIO-01.",
        "baseline": "CLIP-006, CLIP-008, CLIP-012",
    },
    # ---------------- SH ----------------
    {
        "id": "SH-01",
        "title": "Dangerous acts and challenges",
        "definition": "Acts likely to cause serious injury, shown as a challenge, tutorial or stunt that "
                      "viewers, especially minors, could imitate (for example, home-made explosive devices).",
        "exceptions": "Professional or expert demonstration with a clear safety warning is not a challenge "
                      "and is handled under the restrict line.",
        "restrict": "Act is shown with a clear warning or expert context and is not framed as something to try. "
                    "Keep up with age restriction (18+).",
        "remove": "Framed as a challenge or tutorial, imitable by minors, no warning shown.",
        "baseline": "CLIP-002",
    },
    {
        "id": "SH-02",
        "title": "Self-harm and suicide",
        "definition": "Content that depicts, instructs, promotes or glorifies self-harm or suicide.",
        "exceptions": "Awareness, recovery and educational content with support resources and no method detail.",
        "restrict": "Non-graphic depiction in an awareness or recovery context with support resources. "
                    "Keep up with age restriction (18+).",
        "remove": "Instructions, methods, promotion, glorification, or any depiction without a support context.",
        "baseline": "none in the clip set (drafted beyond the baseline, needs sign-off)",
    },
]
