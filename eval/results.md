# Pakka accuracy

Scripts: `scripts.jsonl` (50 role-played orders: home bakers, tiffin services, tailors; Hinglish, Kannada-English and English). Reference day: Monday 7 Dec 2026.

*Accuracy* is right values over details the customer said. *Wrong, flagged* means Pakka showed the value as "check"; *wrong, not flagged* is the number that matters most, because nobody is warned. *Made up* counts details filled in that the customer never said.

## Text: the 50 scripts as typed (extraction only)

| Field | Said | Right | Accuracy | Wrong, flagged | Wrong, not flagged | Missed | Made up |
|---|---|---|---|---|---|---|---|
| item | 50 | 41 | 82% | 2 | 5 | 2 | 0 |
| quantity | 46 | 36 | 78% | 0 | 3 | 7 | 0 |
| price | 16 | 9 | 56% | 0 | 5 | 2 | 0 |
| advance | 9 | 9 | 100% | 0 | 0 | 0 | 0 |
| delivery_date | 47 | 45 | 96% | 0 | 0 | 2 | 0 |
| delivery_time | 26 | 24 | 92% | 0 | 1 | 1 | 0 |
| address | 18 | 13 | 72% | 0 | 1 | 4 | 0 |
| **all** | 212 | 177 | 83% | 2 | 15 | 18 | 0 |

| Language | Scripts | Field accuracy |
|---|---|---|
| english | 8 | 74% |
| hinglish | 30 | 89% |
| kannada-english | 12 | 76% |

<details><summary>Every miss</summary>

| Script | Field | Outcome | Expected | Got |
|---|---|---|---|---|
| h03 | item | wrong_flagged | "tiffin" | tiffin, roz, tiffin |
| h03 | quantity | missed | {"amount": 2, "unit": "pcs"} | – |
| h03 | price | wrong_silent | 240 | ₹120 |
| h09 | address | wrong_silent | "Gokulam third stage" | stage |
| h16 | item | wrong_silent | "salwar suit" | salwar suit, suit, silai, agle |
| h16 | quantity | missed | {"amount": 1, "unit": "pcs"} | – |
| h16 | price | missed | 800 | – |
| h17 | item | missed | "chocolate truffle" | – |
| h19 | address | missed | "Infosys gate 3" | – |
| h21 | price | wrong_silent | 1100 | ₹1200 |
| h28 | item | wrong_flagged | ["kurta", "pyjama"] | kurta, pyjama, kurta, pyjama |
| h28 | quantity | missed | [{"amount": 2, "unit": "pcs"}, {"amount": 1, "unit": "pcs"}] | – |
| h28 | price | wrong_silent | 1500 | ₹600 |
| h29 | delivery_time | wrong_silent | "19:00" | 7:00 AM |
| k03 | item | wrong_silent | "tiffin" | tiffin, kalisi |
| k03 | quantity | missed | {"amount": 3, "unit": "pcs"} | – |
| k04 | quantity | wrong_silent | {"amount": 2, "unit": "kg"} | 1 kg + 2 kg |
| k05 | item | wrong_silent | "blouse" | blouse, tareeku olage, ondakke |
| k05 | quantity | wrong_silent | {"amount": 4, "unit": "pcs"} | 4 pcs + 15 pcs |
| k05 | price | missed | 1600 | – |
| k05 | delivery_date | missed | "2026-12-15" | – |
| k09 | item | wrong_silent | "photo cake" | photo cake, shanivaara |
| k09 | quantity | missed | {"amount": 2, "unit": "kg"} | – |
| k09 | delivery_date | missed | "2026-12-12" | – |
| k10 | address | missed | "Hebbal" | – |
| k11 | address | missed | "Gokulam" | – |
| e04 | quantity | wrong_silent | {"amount": 2.5, "unit": "kg"} | 3 kg + 2.5 kg |
| e04 | delivery_time | missed | "19:00" | – |
| e05 | item | missed | "lunch tiffins" | – |
| e05 | quantity | missed | {"amount": 4, "unit": "pcs"} | – |
| e05 | price | wrong_silent | 440 | ₹110 |
| e05 | address | missed | "Infosys gate 3" | – |
| e07 | price | wrong_silent | 1000 | ₹500 |
| e08 | item | wrong_silent | "eggless cakes" | you have, eggless cakes |
| e08 | quantity | missed | {"amount": 1, "unit": "pcs"} | – |

</details>
