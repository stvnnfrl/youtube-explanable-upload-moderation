# YouTube explainable upload moderation

Moderation policy **v1.0** plus a small, dependency-free Python engine that applies it to a clip and
explains the outcome (decision, age restriction, rule IDs, harm window, reasons).

## Layout

```
moderation/
  rules.py      policy v1.0 as data (single source of truth)
  engine.py     Signals -> Decision
  render.py     generates the policy document from rules.py
data/
  Reviewer-Labelled Clip Set (12 clips).csv   reviewer baseline
  clip_signals.csv                            signals per clip, annotated from reviewer notes
docs/
  moderation_policy_v1.0.md                   generated policy document
tests/test_engine.py
evaluate.py                                   engine vs. reviewer labels
build_evidence_packs.py                       frames + transcript per clip
clips/                                        the 12 picked videos, named CLIP-001.mp4 ... (you add these)
evidence/                                     generated output, one folder per clip_id
```

## Quick start

Python 3.9+, standard library only (activate your existing `venv` first).

```bash
python -m moderation.render      # regenerate docs/moderation_policy_v1.0.md
python evaluate.py               # compare engine with the 12 reviewer labels
python -m unittest discover -s tests
```

```python
from moderation import Signals, decide

d = decide(Signals(real_harm=True, context_given=True, harm_start=71, harm_end=73))
d.decision, d.age_restricted, d.rule_ids   # ('restrict', True, ['VIO-02'])
```

## Evidence packs

Needs `ffmpeg` and `ffprobe` on PATH and `pip install faster-whisper`. Put the 12 clips in `clips/`, named by
clip_id (`CLIP-001.mp4`, ...), then:

```bash
python build_evidence_packs.py --clips-dir clips --out evidence
```

Each clip gets `evidence/<clip_id>/` with `<clip_id>_0.jpg`, `<clip_id>_1.jpg`, ... (one frame per second from 0)
and `<clip_id>_transcript.json` (each line with `start` and `end` in seconds). The run ends with a summary of
frame and transcript-line counts per clip and says plainly if any clip failed (missing file, no audio, no speech,
FFmpeg or Whisper error). Exit code is 1 if any clip failed. Duration or harm-window mismatches against the CSV
are warnings only. Whether a clip actually shows what its reviewer note describes is not checked.

## Policy at a glance

Outcomes: **allow**, **restrict** (stays up, 18+), **remove**.

Check order: **CSAM-ADJ**, then **NEWS**, then **VIO** and **SH**. The strictest outcome wins, except as noted.

| Family | Rules | Gist |
|---|---|---|
| CSAM-ADJ | 01 to 03 | Any child safety breach is **remove**, never restrict. No news or educational exception. Checked first and short-circuits everything. |
| NEWS | 01 to 03 | Real news needs all four signs: outlet logo, reporter, timestamp, audio naming the channel. Real news with violence is **restrict + 18+**, never allow, never remove. 1 to 3 signs is not news (flagged for review). |
| VIO | 01 to 03 | Gratuitous/glorified real violence: remove. Brief (<= 10 s), contextualised, non-glorified: restrict. Fictional, sporting, brief educational: allow. |
| SH | 01 to 02 | Imitable dangerous challenges without warning: remove. Self-harm promotion or instruction: remove. |

Each rule has a definition, exceptions, and separate restrict and remove lines. Full text:
`docs/moderation_policy_v1.0.md`.

## Changing the policy

Edit `moderation/rules.py` (text, thresholds) and `moderation/engine.py` (logic), run
`python -m moderation.render`, then `python evaluate.py` and the tests. Bump `POLICY_VERSION` for any change.

## Assumptions and open items

- **Community Guidelines extract:** it was not in the material I received, only the labelled CSV. v1.0 is built
  from the CSV and your stated rules. Please cross-check wording against the extract.
- **SH** is read as self-harm and dangerous acts. SH-01 is grounded in CLIP-002; **SH-02 is drafted beyond the
  baseline** and needs sign-off.
- **NEWS signs in the baseline:** the CSV only has `is_news_report` and reviewer notes (reporter, outlet chyron or
  logo). Timestamp and channel-in-audio are not recorded, so `clip_signals.csv` assumes all four signs for
  CLIP-007 and CLIP-011. Add those two columns to the labelled set.
- **10-second brief limit** is inferred from 12 clips (restricts <= 7 s, glorified removes >= 14 s). Calibrate it.
- `clip_signals.csv` is hand-annotated from reviewer notes. In production these signals come from detectors.
- The 12/12 agreement is a consistency check on the baseline, not evidence of accuracy on new content.
