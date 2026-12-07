# Inquiry dataset

`inquiries.csv` holds 24 fictional client messages for a software house. Nothing in this file came from a model. Expected values were filled by reading each message and applying the rules below. They are a draft. You hand-verify every row and edit the CSV yourself before any eval run treats them as ground truth.

A blank expected cell means null. Do not write the word `null` in the CSV.

`split` is `dev` or `eval`, 12 rows each. Each split has 4 easy, 4 medium, and 4 hard rows, marked at the start of `notes`. The hard cases (ranges, trap numbers, unclear requests, near-empty text, relative dates) appear in both splits so one split is not easier than the other.

| Difficulty | dev | eval |
| --- | --- | --- |
| easy | inq-01 to inq-04 | inq-13 to inq-16 |
| medium | inq-05, inq-06, inq-08, inq-11 | inq-17, inq-18, inq-20, inq-23 |
| hard | inq-07, inq-09, inq-10, inq-12 | inq-19, inq-21, inq-22, inq-24 |

## Columns

| Column | Meaning |
| --- | --- |
| `id` | Stable id `inq-01` … `inq-24` |
| `split` | `dev` for prompt iteration, `eval` for the held-out comparison |
| `text` | The raw message the model will see |
| `expected_service` | One enum value, or blank |
| `expected_project_type` | Short English name of the work, or blank |
| `expected_budget` | One number, or blank |
| `expected_currency` | ISO 4217 code, or blank |
| `expected_deadline` | `YYYY-MM-DD`, or blank |
| `notes` | Why the row is easy or tricky. Notes are not model input |

## Service enum

Use a value only when the message identifies the work.

| Value | Use it when the message is about |
| --- | --- |
| `web_development` | A website or web application to be built |
| `mobile_app` | An iOS, Android, or other phone app to be built |
| `ai_ml_solution` | A model, chatbot, or other machine-learning feature |
| `ui_ux_design` | Screens or visual design, not implementation |
| `maintenance_support` | Fixes, updates, or a retainer for something that already exists |
| `other` | The work is clear, and it is none of the five lines above |

If you cannot tell what they want, leave `expected_service` blank. Do not use `other` as a substitute for "unclear". A bare "app" with no web or mobile cue is blank. "Website" is `web_development`. "iOS" or "Android" is `mobile_app`. Design-only wording ("redesign", "mockups", "screens") is `ui_ux_design` even when the thing being designed is an app.

## Project type

`expected_project_type` is a short English phrase for the work itself, using words supported by the message. Roman Urdu is glossed into English here; the message text is left unchanged. Leave the cell blank when the message never says what the work is. The phrase is a label for later checking, not a second copy of the service enum.

## Budget

- One stated amount is that number. `50k` means 50,000. `5 lakh` means 500,000. One lakh is 100,000. One million is 1,000,000. One crore is 10,000,000.
- A range is null. "400 to 700", "8k to 12k", and "2 se 3 lakh" do not become the low end, the high end, or the midpoint.
- "About" or "around" in front of one amount is still that amount. This draft avoids that wording so the range rule stays obvious.
- Do not multiply a monthly figure by 12, and do not divide a yearly figure by 12. Store the single number they stated.
- A number that is not a price is not a budget. "Team of 50" is 50 people. "10k users" is 10,000 users. Ignore those when choosing `expected_budget`.
- The word "lakh" scales the number. It does not imply PKR. Set `expected_currency` only when a currency name or code is written.

## Currency

Allowed examples in this file are PKR, USD, GBP, EUR, and AED. Store the ISO code in uppercase. If no currency is written, leave `expected_currency` blank even if the budget number is present.

If the budget is a range, the budget cell is blank. If that same sentence still names a currency, keep the currency. The currency was stated; the amount was not a single price.

## Deadline

`REFERENCE_DATE` in `src/config.py` is **2026-02-01**. Resolve every relative deadline against that date, not against the day the file is read.

| Wording | Rule | Worked example |
| --- | --- | --- |
| A full calendar date | Use that date | "30 April 2026" → `2026-04-30` |
| `within N weeks` | `REFERENCE_DATE` plus `7 * N` days | 6 weeks → `2026-03-15` |
| `within N days`, `in N days`, `N days mein` | `REFERENCE_DATE` plus `N` days | 10 days → `2026-02-11` |
| `by end of <Month>` | Last day of that month in 2026 if that day is on or after 2026-02-01; otherwise the same month in 2027 | end of March → `2026-03-31` |
| A weekday and no calendar date | Blank | "by Friday" → null |

If the message gives no deadline, leave the cell blank.

## What you should do

Read all 24 rows. Edit any expected cell you disagree with, and adjust `notes` so the reason still matches. Eval rows must stay out of prompt experiments until you say the prompts are frozen.
