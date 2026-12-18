# Data format

GiveWise needs one table with **one row per gift**.

| Column | Required | Description |
| --- | --- | --- |
| `donor_id` | Yes | Your CRM's donor or constituent ID, or a pseudonym. Any text or number. |
| `gift_date` | Yes | Date of the gift. Most formats work (2025-03-15, 03/15/2025). |
| `amount` | Yes | Gift amount as a number, without currency symbols. |
| `channel` | No | How the gift arrived (online, check, event). Kept for future use. |
| `campaign` | No | Appeal or campaign code. Kept for future use. |

## Rules applied when loading

- Rows with a missing ID, date or amount are dropped, with a warning.
- Zero or negative amounts (refunds, reversals) are dropped, with a warning.
- Columns that look like personal information (names, email, phone, address) trigger a warning and are ignored.

## Exporting from common systems

Most CRMs and donation platforms can export a gift or transaction report as CSV. Choose a report that lists individual gifts, include the three required fields, and leave out names and contact details. If your export uses different column names, pass a `column_map` to `load_gifts`.

## How much history?

The default analysis looks at donors who gave in the past 24 months and backtests over two 12-month periods, so about **three years of gift history** gives the best results. With less, GiveWise still produces segments and a transparent rules score.

Include everything that counts as a gift for your organization, including recurring gifts. Exclude pledges that were never paid.
