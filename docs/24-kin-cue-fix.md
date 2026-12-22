# Names after a cue: a branch that never matched

Three rules in `gateway/names.py` (kinship cue, client cue, "call X") were meant to catch "cue + word + ال-surname". A broken
character class (`AR_WORD[1:-1]` drops the opening `[`) meant that branch never matched: `خويا فرحات القلعي جا اليوم` had
nothing detected, and in `كلم فرحات القلعي` the family name stayed visible.

Repairing only the character class is not enough. It also flags a verb and its object ("الزبون دفع المبلغ"), so the
surname must now have the nisba form (ال…ي), and the word before it must not start with ال ("كلم المدير الفني").

Rules only, leak = PII sentences with nothing detected, alarms = clean sentences with something detected:

| set | before | class repaired only | this change |
|---|---|---|---|
| kin_cue_v1 (new) | leak 5/15, alarms 9/25 | 0/15, 19/25 | 0/15, 10/25 |
| arabic_pii_v2_heldout | 1/26, 0/12 | 0/26, 0/12 | 0/26, 0/12 |
| arabic_pii_v3_heldout | 5/111, 2/40 | 3/111, 2/40 | 3/111, 2/40 |
| names_unlisted_v2 | 5/53, 1/14 | 4/53, 1/14 | 4/53, 1/14 |

`arabic_pii_v1`, `tn_heldout_v4`, `pt_br_pii_v1`, `tn_dev` and `tn_unlisted_probe` keep the same leak and alarm counts.

Limits:
* `kin_cue_v1` was written and hashed before the rule changed, but by the same author, and the nisba restriction was chosen
  after seeing its false alarms. Its numbers are optimistic; the older held-out sets are the better evidence.
* One new false alarm: a verb followed by an ال…ي noun ("زوجتي تطبخ الكسكسي").
* 9 of the 25 clean lines were already flagged before this change by other rules ("الحريف يسوق السيارة", "بلغ عدد"). Not fixed here.
