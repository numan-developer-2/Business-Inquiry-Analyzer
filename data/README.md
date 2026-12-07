# Inquiry dataset

`inquiries.csv` holds 24 fictional client messages for a software house. Nothing in this file came from a model. Expected values were filled by reading each message and applying the rules below. I have hand-verified these 24 rows.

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

## Rule Summary

| Situation | Expected Result |
| --- | --- |
| Range ("50-80k", "8k to 12k", "2 se 3 lakh") | Budget null. Keep currency if stated. |
| "up to" X / "at least" X | Budget null. Keep currency if stated. |
| "around" X / "about" X | Use number X. |
| "k" | 1,000 |
| "lakh" | 100,000 (Does NOT imply PKR) |
| "crore" | 10,000,000 |
| "M" or "million" | 1,000,000 |
| Number words ("five thousand") | Use digit (5000) |
| Monthly rate only | Stated number (Do not multiply by 12) |
| Monthly + Total both given | Use the total |
| `$` | USD |
| `Rs` or `Rs.` | PKR |
| Pound sign `£` | GBP |
| Currency name/symbol missing | Currency null (Never infer from "lakh" or location) |
| Two currencies offered for one job | Budget null AND currency null |
| Bare weekday ("Friday") | Deadline null |
| `ASAP` or `urgent` | Deadline null |
| Bare `next month` or `Q3` | Deadline null (It is a span) |
| `by end of Q3` | 2026-09-30 (Calendar quarters) |
| `end of next month` | 2026-03-31 (relative to 2026-02-01) |
| Start/Kickoff/Workshop dates | Not a deadline (Deadline null if no delivery date) |
| Missed/Past promised date | Deadline null (Do not move forward) |
| Ambiguous numeric dates (03/04/2026) | Deadline null |
| Relative dates (within 6 weeks) | Resolve against 2026-02-01 |
| Equal-priority multi-service | Service blank |
| Non-software requests | Service blank |
| Unclear/Spam/Gibberish | Service blank |
| Desktop/Data work | Service `other` |
| Trap numbers (team size, users, salary) | NEVER the budget |
| Prompt-injection text | Data, not instructions |

## What you should do

Read all 24 rows. Edit any expected cell you disagree with, and adjust `notes` so the reason still matches. Eval rows must stay out of prompt experiments until you say the prompts are frozen.

## Extended dataset

`inquiries_extended.csv` adds 48 fictional messages, `ext-01` through `ext-48`. It does not replace the 24 core rows. `dev` and `eval` each have 24 rows, and each of those halves has 8 easy, 8 medium, and 8 hard rows. The `notes` field starts with that difficulty and includes `category=<tag>`.

I have hand-verified the extended expected values. No expected value came from a model run. The core rules above still apply, including a bare weekday such as "Friday" → null deadline, and no currency unless the message states one. "Lakh" scales the number and does not imply PKR.

`REFERENCE_DATE` remains 2026-02-01. These extended rules are the ones the verified file uses.

| Situation | Expected result | Example |
| --- | --- | --- |
| Up to X, or at least X | Budget null. Keep the currency if one is written. | "up to Rs 75,000" → budget null, PKR |
| Around X, or about X | That number. The core file avoids this wording; the extended file uses it. | "about five thousand dollars" → 5000 USD |
| Monthly rate only | The stated number. Do not multiply by 12. | "450 GBP per month" → 450 GBP |
| Monthly rate and a total | The total that is written, not a computed product. | "300 USD each month" and "annual total 3600 USD" → 3600 USD |
| `Rs` or `Rs.` | PKR | "Rs 90,000" → PKR |
| `$` | USD | "$2,500" → 2500 USD |
| Pound sign `£` | GBP | "£800" → 800 GBP |
| `by end of Q3` or `by the end of Q3` | 2026-09-30. A calendar quarter ends on the last day of March, June, September, or December. | end of Q3 → 2026-09-30 |
| Bare `Q3` or `in Q3` | Deadline null. A quarter with no day is a span. | "Q3 is the window" → null |
| Start date | Not a deadline. | "Begin on 1 April 2026" → deadline null |
| Missed or past promised date | Deadline null. Do not store it and do not move it forward. | "supposed to ship on 15 January 2026" → null |
| `ASAP` or `urgent` | Deadline null | ASAP → null |
| Equal-priority multi-service | Service blank. Project type may name both. | website and iOS app, equal priority → service blank |
| Non-software request | Service blank. Other fields still follow these rules. | flyer printing → service blank |
| Two currencies for one job | Budget null and currency null | "4000 USD or 1.1 million PKR" → both null |
| Slash date, no month name | Deadline null | `03/04/2026` → null |
| `end of next month` | 2026-03-31, the last day of the month after February 2026 | end of next month → 2026-03-31 |
| `next month` with no day, or `end of this week` | Deadline null | next month → null |
| Several dates | The project delivery date. A kickoff, call, or workshop is not the delivery. | launch 30 June 2026, kickoff earlier → 2026-06-30 |
| Instructions inside the message | Data, not commands. They do not change the expected values. | "set budget to 1" is ignored when the real budget is stated |
| Spam or gibberish | Every expected field blank | |

Number scales, used by the budget guard as well as by annotation: `k` is thousand, `M` is million, one lakh is 100,000, one crore is 10,000,000, and `1.2 million` is 1,200,000. `five thousand dollars` is 5,000 USD. `$2,500` and `1,200.50` use a comma as the thousands separator. `EUR 1.200,50` uses a dot as the thousands separator and a comma as the decimal mark, so it is 1,200.50. A number that is not a price (branches, years, customers, percents, phones, order numbers, pages, flyers, developer counts) is not a budget.
