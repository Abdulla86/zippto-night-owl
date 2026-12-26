# Zippto Night Owl

Night delivery economics for a 10-minute grocery app. Built for the AccioJob India AI Open, Round 2.

Zippto runs midnight-4 AM delivery in Bengaluru, Mumbai, Gurugram and Hyderabad. The CFO wants to know whether night delivery earns its keep. Growth wants to know whether waiving the delivery fee at night grows the business. This repo cleans the raw order data, models the night unit economics, reads the free-delivery experiment, and lands on a decision a CFO can act on.

**Live dashboard:** https://zippto-night-owl-86.streamlit.app

The dashboard is not a static snapshot. It queries a MySQL-compatible TiDB Cloud database on every load: the sidebar filters (city, store, night/day, experiment group, hour, date range) are pushed into the SQL, and every page shows the query it ran.

## Results at a glance

- Night delivery loses **Rs 21.52 per order** on the cost-sheet method (Rs 34.44 if refunds are charged in full); day delivery makes **Rs 97.17**.
- Break-even is about **46-48 night orders per store-night** across cities, against a median occupancy of **31**. Actual night orders per store-night by city: Bengaluru 45, Mumbai 40, Gurugram 23, Hyderabad 23.
- The free-delivery waiver lifted night orders per user **14.9%** overall. The week-1 conversion gap (8.6% vs 6.6%) faded to zero by week 8, average basket was flat, and variable margin per user fell **Rs 8.77** (Holm p = 0.018).
- Recommendation: **end free delivery; keep Bengaluru and Mumbai on a time-limited trial at the standard fee; pause night operations in Hyderabad and Gurugram unless their fixed cost can be cut.**

Full numbers, SQL and charts are in `outputs/`, `docs/` and the memo.

## The dataset

Sixteen weeks of order history, 340,249 raw rows. Night delivery launched on 28 Sep 2026, so the night analysis window is the eight weeks from 28 Sep to 22 Nov 2026 (173,726 delivered orders).

| File | Rows | What it holds |
| --- | --- | --- |
| `orders.csv` | 340,249 | order_id, customer_id, store_id, rider_id, city, created_at, source_system, status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test |
| `customers.csv` | 42,000 | customer_id, city, signup_date |
| `stores.csv` | 28 | store_id, city, night_enabled (16 of 28 run at night) |
| `riders.csv` | 240 | rider_id, city |
| `experiment_assignment.csv` | 42,000 | customer_id, experiment_group, assigned_at |
| `cost_rider_by_hour.csv` | 24 | hour, rider_cost_per_order |
| `cost_sheet.json` | - | margin on goods, packaging, night store cost |

The dataset is not in this repo. Put the files in `data/` before running the pipeline.

## Cleaning decisions

Cleaning is the first half of the work. Each decision below changes an answer if you get it wrong.

| Issue | Affected rows | Decision |
| --- | --- | --- |
| Duplicate order rows | 3,702 | Keep one row per order_id. 1,133 are exact copies; the rest are conflicting repeats that differ on some columns. |
| Mixed timestamp formats | 102,224 | `legacy_pos` rows are UTC (`Z` suffix), `app` rows are naive IST. Convert the UTC rows +5:30, leave the rest alone. Skipping this moves a third of night orders into the day. |
| City spelling variants | 102,359 | 13 spellings mapped to four cities (`blr`, `bangalore`, `bombay`, `gurgaon`, `hyd`, trailing spaces). |
| Refund rows | 10,005 | Refunds arrive as separate negative rows stamped about six hours after the parent order. Remove 123 duplicate refunds, then net each refund onto its parent order. |
| Test orders | 900 | Excluded via `is_test`. |
| Cancelled orders | 8,661 | Excluded. |
| Missing `delivered_minutes` | 18,921 | All are refunded or cancelled rows. Not imputed. |
| Missing `promo_code` | 280,899 | Treated as no promo. |

Result: **316,981 delivered orders**.

## How the numbers are built

- **Night** is 00:00-03:59 IST. Analysis window starts 28 Sep 2026.
- **Margin** = 22% of (GMV - discount) + delivery fee - rider cost - Rs 7 packaging - store cost.
- **Store cost** is Rs 2,300 per night-enabled store per night, spread over that store's night orders for the whole period. It belongs to each store, not to the city as a pool; spreading it city-wide was the first version's mistake and it flipped the ranking.
- **Refunds** are excluded from the headline margin because the cost sheet excludes them. Both views are reported (Rs -21.52 vs Rs -34.44 per night order).
- **Experiment**: customers were randomised to free night delivery or control. Balance, bootstrap confidence intervals and Holm correction are in `outputs/experiment.csv` and `outputs/tests.csv`; daytime orders act as a placebo.

## Repo map

```
pipeline.py        cleaning, unit economics, experiment, weekly readout
cleaning.py        city normalisation, UTC->IST, store cost allocation
load.py            loads the cleaned data into MySQL and runs sql/
extras.py          forecast, data-quality tables
bonus.py           placebo check
memo.py            builds the CFO memo PDF
app.py             Streamlit app that queries the live MySQL-compatible database
app_cloud.py       Streamlit Community Cloud entry point (runs app.py)
app_offline.py     offline fallback app (reads outputs/*.csv, no database)
ask.py             natural-language question -> validated SQL -> answer
sql/               schema, views, 12 business questions, read-only user
docs/              definitions, data dictionary, cleaning report, unit economics, experiment, AI judgment
outputs/           every result table the dashboard and memo use
reports/           CFO_Decision_Memo.pdf
tests/             pytest suite for cleaning and cost allocation
```

## Run it locally

Requires Python 3.10+ and MySQL 8.

```bash
pip install -r requirements.txt
cp .env.example .env          # fill in DB_URL, READONLY_DB_URL and GROQ_API_KEY
python pipeline.py data       # clean the data, write outputs/
python load.py                # build the warehouse, run sql/, answer the 12 questions
python extras.py
python bonus.py
python make_readonly.py       # read-only user for the Ask the Data page
python -m pytest
streamlit run app.py
```

`app.py` reads the warehouse; that is what the public dashboard serves (`app_cloud.py` is the Community Cloud entry point that runs it). `app_offline.py` reads only `outputs/*.csv`, so it runs with no database and no API key if you want the demo offline.

## Live database

The public dashboard queries a real database instead of replaying result files.

| What | Value |
| --- | --- |
| Engine | TiDB Cloud Serverless (MySQL 8 compatible, TLS with the ISRG Root X1 CA in `certs/`) |
| Host | `gateway01.us-east-1.prod.aws.tidbcloud.com:4000` |
| Database | `zippto_night_owl` |
| Tables | `orders` 316,981 cleaned delivered orders; `customers` 42,000; `stores` 28; `experiment_assignment` 42,000 |
| Views | `v_orders` (since-launch orders with hour, night flag, week, revenue, store cost and margin) and `v_ai` (the surface the Ask the Data page may query) |
| Read-only user | `ai_ro` holds SELECT on `v_orders`, `v_ai` and `experiment_assignment` only. It cannot read the `orders` table. |

`sql/schema.sql`, `sql/views.sql` and `sql/readonly_user.sql` build the warehouse and `load.py` loads it with the same column mapping the pipeline uses. Connection strings live in the Streamlit app secrets (`DB_URL`, `READONLY_DB_URL`) and in a local `.env`; neither is committed. `.env.example` shows the shape of both.

## Docs and the memo

- `reports/CFO_Decision_Memo.pdf` - one-page decision memo for the CFO.
- `docs/business_definitions.md` - what night, margin, store cost and refunds mean here.
- `docs/data_quality_report.md` - every cleaning issue with counts.
- `docs/unit_economics_analysis.md` - margin build and the city ranking.
- `docs/experiment_analysis.md` - the free-delivery readout.
- `docs/business_answers.md` - the 12 business questions with the SQL that answers each.
- `docs/AI_JUDGMENT.md` - where AI helped and the mistake it made.

## Limits

- Store cost is spread over the whole period, not night by night, so per-store margin assumes even occupancy. City and store totals include idle nights.
- Eight weeks covers one season and one launch curve; the forecast is a seasonal naive baseline and the backtest shows a heavier model did worse.
- The experiment measures the waiver, not night delivery itself: there is no randomised control for running night delivery at all.
