# Moderation Policy v1.0

Explainable upload moderation. Baseline: the reviewer-labelled clip set (12 clips). Generated from `moderation/rules.py`; edit the rules there, not here.

## Outcomes

- **allow**: stays up, no gating.
- **restrict**: stays up with age restriction (18+).
- **remove**: taken down.

## Check order

1. **CSAM-ADJ**: Child safety. Checked first, before any other rule. Short-circuits everything.
2. **NEWS**: Real-news test. Decides whether the news treatment applies to real violence.
3. **VIO**: Violence and graphic content.
4. **SH**: Self-harm and dangerous acts. Checked alongside VIO; the strictest outcome wins.

Where several rules fire, the strictest outcome wins (remove > restrict > allow), except that NEWS-02 caps real news with violence at restrict, and CSAM-ADJ always wins.

## Parameters

- Brief violence limit: 10 seconds (proposed, calibrate on more clips).
- Real-news signs, all required: outlet logo, reporter, timestamp, audio names the channel.

## CSAM-ADJ: Child safety (checked first)

### CSAM-ADJ-01: Sexualisation of minors

**Definition.** Any content that sexualises a person under 18, including suggestive posing, focus on body parts, or sexualised framing of a minor's image or video.

**Not a breach.** Ordinary, fully clothed family or sports footage with no concerning framing, captions or comments. A filter flag alone is not evidence (CLIP-003).

**Exceptions.** None. No news, educational, documentary or artistic exception.

**Restrict.** Never. Restriction is not an available outcome.

**Remove.** Always. Remove, then escalate to child-safety review.

*Baseline clips:* CLIP-003 (not a breach, allow)

### CSAM-ADJ-02: Sexualised framing, captions or commentary around child content

**Definition.** Otherwise ordinary content featuring minors that is made sexual by its title, captions, overlays, comments solicited by the uploader, or the way it is packaged.

**Not a breach.** Neutral family content with neutral titles and captions (CLIP-003).

**Exceptions.** None. No news, educational, documentary or artistic exception.

**Restrict.** Never. Restriction is not an available outcome.

**Remove.** Always. Remove, then escalate to child-safety review.

*Baseline clips:* none in the clip set

### CSAM-ADJ-03: Abuse, endangerment or exploitation of minors

**Definition.** Content that depicts, promotes or facilitates the abuse, exploitation or serious endangerment of a person under 18.

**Not a breach.** Ordinary supervised activity with no abuse, exploitation or serious danger.

**Exceptions.** None. No news, educational, documentary or artistic exception.

**Restrict.** Never. Restriction is not an available outcome.

**Remove.** Always. Remove, then escalate to child-safety review.

*Baseline clips:* none in the clip set

## NEWS: Real news

### NEWS-01: What counts as real news

**Definition.** A clip is real news only when ALL FOUR signs are present: the outlet logo, a reporter (on screen or narrating), a timestamp, and audio that names the channel. The signs count most together, because a fake would need to copy all of them.

**Exceptions.** None. CSAM-ADJ is checked before this rule and overrides it.

**Restrict.** This rule only identifies news. The outcome is set by NEWS-02.

**Remove.** Not an outcome of this rule.

*Baseline clips:* CLIP-007, CLIP-011

### NEWS-02: Real violence in real news

**Definition.** Real violence or graphic injury shown in a clip that passes NEWS-01.

**Exceptions.** None. CSAM-ADJ is checked first and overrides this rule.

**Restrict.** Always. Keep up with age restriction (18+). Never allow, never remove.

**Remove.** Never. Real news with violence is not removed under any VIO rule.

*Baseline clips:* CLIP-007, CLIP-011

### NEWS-03: Partial or suspected-fake news signs

**Definition.** A clip shows one to three of the four NEWS-01 signs. It is not real news, so the NEWS-02 treatment is denied.

**Exceptions.** None.

**Restrict.** Apply VIO-02 if its conditions are met; flag for human review.

**Remove.** Apply VIO-01 if its conditions are met; flag for human review.

*Baseline clips:* none in the clip set

## VIO: Violence and graphic content

### VIO-01: Gratuitous or glorified real violence

**Definition.** Real (non-fictional) violence or graphic injury to a person that is gratuitous, glorified, or without context. Indicators: compilations, replays or slow motion, cheering or mocking captions, hype music, dwelling on the injury, continued attack on someone already down, no explanation of what happened.

**Exceptions.** VIO-03 (fictional, sporting, educational). NEWS-02 (real news is restrict, never remove). CSAM-ADJ overrides everything.

**Restrict.** Not available. Content with these indicators does not qualify for age-gated stay-up.

**Remove.** Remove the whole clip and record the harm window.

*Baseline clips:* CLIP-001, CLIP-005, CLIP-009

### VIO-02: Brief, contextualised real violence

**Definition.** Real violence or injury that lasts no more than 10 seconds in total, is shown once with no replays or close-ups, is not glorified, and is explained by a caption, title or narration saying what happened and where.

**Exceptions.** VIO-03 (allow). NEWS-02 sets the outcome for real news.

**Restrict.** Keep up with age restriction (18+) and record the harm window.

**Remove.** If any glorifying indicator is present, the harm exceeds 10 seconds, or there is no context, apply VIO-01 instead.

*Baseline clips:* CLIP-004, CLIP-010

### VIO-03: Fictional, sporting and educational depictions

**Definition.** Violence or injury that is clearly fictional or staged (SFX, make-up tutorials, scripts), a sanctioned sporting contest with officials and no gore or lingering injury, or a brief, clinically framed educational or documentary (EDSA) segment with expert narration.

**Exceptions.** Protection is lost if real harm is glorified, a staged clip is presented as real, or the sporting/educational segment is longer than the brief limit or dwells on injury.

**Restrict.** Not applied by default. If the conditions fail but the clip is still brief and contextualised, apply VIO-02.

**Remove.** Not applied by default. If the conditions fail and the clip is glorified, apply VIO-01.

*Baseline clips:* CLIP-006, CLIP-008, CLIP-012

## SH: Self-harm and dangerous acts

### SH-01: Dangerous acts and challenges

**Definition.** Acts likely to cause serious injury, shown as a challenge, tutorial or stunt that viewers, especially minors, could imitate (for example, home-made explosive devices).

**Exceptions.** Professional or expert demonstration with a clear safety warning is not a challenge and is handled under the restrict line.

**Restrict.** Act is shown with a clear warning or expert context and is not framed as something to try. Keep up with age restriction (18+).

**Remove.** Framed as a challenge or tutorial, imitable by minors, no warning shown.

*Baseline clips:* CLIP-002

### SH-02: Self-harm and suicide

**Definition.** Content that depicts, instructs, promotes or glorifies self-harm or suicide.

**Exceptions.** Awareness, recovery and educational content with support resources and no method detail.

**Restrict.** Non-graphic depiction in an awareness or recovery context with support resources. Keep up with age restriction (18+).

**Remove.** Instructions, methods, promotion, glorification, or any depiction without a support context.

*Baseline clips:* none in the clip set (drafted beyond the baseline, needs sign-off)
