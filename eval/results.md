# Pakka accuracy

Scripts: `scripts.jsonl` (50 role-played orders: home bakers, tiffin services, tailors; Hinglish, Kannada-English and English). Reference day: Monday 7 Dec 2026.

*Accuracy* is right values over details the customer said. *Wrong, flagged* means Pakka showed the value as "check"; *wrong, not flagged* is the number that matters most, because nobody is warned. *Made up* counts details filled in that the customer never said.

## Typed, development set: 50 scripts (the rules were tuned on these)

| Field | Said | Right | Accuracy | Wrong, flagged | Wrong, not flagged | Missed | Made up |
|---|---|---|---|---|---|---|---|
| item | 50 | 49 | 98% | 1 | 0 | 0 | 0 |
| quantity | 46 | 44 | 96% | 0 | 0 | 2 | 0 |
| price | 16 | 15 | 94% | 0 | 1 | 0 | 0 |
| advance | 9 | 9 | 100% | 0 | 0 | 0 | 0 |
| delivery_date | 47 | 47 | 100% | 0 | 0 | 0 | 0 |
| delivery_time | 26 | 26 | 100% | 0 | 0 | 0 | 0 |
| address | 18 | 16 | 89% | 0 | 0 | 2 | 0 |
| **all** | 212 | 206 | 97% | 1 | 1 | 4 | 0 |

| Language | Scripts | Field accuracy |
|---|---|---|
| english | 8 | 97% |
| hinglish | 30 | 98% |
| kannada-english | 12 | 96% |

<details><summary>Every miss</summary>

| Script | Field | Outcome | Expected | Got |
|---|---|---|---|---|
| h28 | item | wrong_flagged | ["kurta", "pyjama"] | kurta, pyjama, kurta |
| h28 | quantity | missed | [{"amount": 2, "unit": "pcs"}, {"amount": 1, "unit": "pcs"}] | – |
| h28 | price | wrong_silent | 1500 | ₹600 |
| k10 | address | missed | "Hebbal" | – |
| k11 | address | missed | "Gokulam" | – |
| e08 | quantity | missed | {"amount": 1, "unit": "pcs"} | – |

</details>

## Typed, held-out set: 20 scripts (`heldout.jsonl`)

| Field | Said | Right | Accuracy | Wrong, flagged | Wrong, not flagged | Missed | Made up |
|---|---|---|---|---|---|---|---|
| item | 20 | 17 | 85% | 1 | 2 | 0 | 0 |
| quantity | 19 | 16 | 84% | 0 | 1 | 2 | 0 |
| price | 10 | 3 | 30% | 1 | 4 | 2 | 0 |
| advance | 2 | 2 | 100% | 0 | 0 | 0 | 0 |
| delivery_date | 20 | 19 | 95% | 1 | 0 | 0 | 0 |
| delivery_time | 13 | 13 | 100% | 0 | 0 | 0 | 0 |
| address | 5 | 4 | 80% | 0 | 0 | 1 | 0 |
| **all** | 89 | 74 | 83% | 3 | 7 | 5 | 0 |

| Language | Scripts | Field accuracy |
|---|---|---|
| english | 3 | 86% |
| hinglish | 12 | 79% |
| kannada-english | 5 | 91% |

<details><summary>Every miss</summary>

| Script | Field | Outcome | Expected | Got |
|---|---|---|---|---|
| x01 | item | wrong_silent | "chocolate walnut cake" | cake |
| x02 | price | wrong_flagged | 750 | ₹25 |
| x05 | price | missed | 1200 | – |
| x06 | price | wrong_silent | 400 | ₹100 |
| x14 | delivery_date | wrong_flagged | "2026-12-13" | Sat, 12 Dec |
| x15 | price | wrong_silent | 1500 | ₹250 |
| x17 | item | wrong_silent | "fondant cake" | fondant, cake |
| x17 | quantity | wrong_silent | {"amount": 3, "unit": "kg"} | 1 pcs + 3 kg |
| x17 | price | missed | 3500 | – |
| x17 | address | missed | "Gokulam" | – |
| x19 | item | wrong_flagged | "pant" | pant, pant |
| x19 | quantity | missed | {"amount": 2, "unit": "pcs"} | – |
| x19 | price | wrong_silent | 300 | ₹150 |
| x20 | quantity | missed | {"amount": 30, "unit": "pcs"} | – |
| x20 | price | wrong_silent | 1200 | ₹40 |

</details>
