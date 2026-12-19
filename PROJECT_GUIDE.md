# Social Media Analytics Lakehouse — Complete Team Guide

This document explains the P14 Social Media Analytics project so teammates can paste it into ChatGPT and ask questions, review code, or continue development without having to reconstruct the system first.

## 1. Project Summary

P14 is a local Python data engineering/lakehouse project for digital marketing analytics. It takes messy social-media data from several source formats, processes it through Bronze, Silver, and Gold medallion layers, builds business-ready analytical tables, and creates PNG dashboard charts.

The project answers questions such as:

- Which post type gets the most views or engagement?
- At which weekday and hour does a post perform best?
- Which hashtags are associated with the most engagement?
- What is the sentiment of comments for a post?
- Which comments need moderation?
- What did a campaign cost per engagement or per 1,000 views?
- How quickly did a post reach 50% of its final views?

The implementation is intentionally based on Python, NumPy, Pandas, Matplotlib/Seaborn concepts, Pytest, and shared helpers in `common/`. It is not a cloud/Spark platform. It is a small, reproducible lakehouse that runs locally.

## 2. Repository Layout

```text
social-media-analytics-lakehouse/
├── common/
│   ├── datagen.py       # Data-generation utilities
│   ├── io.py            # Format-aware readers
│   ├── medallion.py     # Layers, ingest/casting/deduplication/report helpers
│   ├── runner.py        # CLI orchestration
│   └── charts.py        # Plot/save helpers
├── p14_social_media/
│   ├── bronze.py        # Bronze entry point
│   ├── silver.py        # Cleaning, validation, sentiment, quarantine
│   ├── gold.py          # Business KPIs and Gold tables
│   ├── pipeline.py      # Compatibility exports for the three modular layers
│   ├── run_pipeline.py  # Main project CLI
│   ├── generate_data.py # Synthetic dirty-data generator
│   ├── dashboard.py     # Gold-table charts
│   ├── README.md        # Short project description
│   ├── DECISIONS.md     # Engineering decisions and trade-offs
│   ├── sample_data/     # Small committed sample inputs
│   └── tests/           # Unit, golden, and end-to-end tests
├── pytest.ini
├── requirements.txt
└── PROJECT_GUIDE.md
```

The P14 implementation is split across `bronze.py`, `silver.py`, and `gold.py`. `pipeline.py` re-exports their functions and constants for compatibility, so both modular imports and older imports can work.

## 3. Business Scenario

Marketing teams publish posts across Instagram, X, LinkedIn, and YouTube. The project combines:

1. Account/dimension data.
2. Campaign/budget data.
3. Sentiment-reference data.
4. Post metadata.
5. Hourly cumulative post metrics.
6. User comments.

Platform metric APIs are not assumed to be perfect. A counter can reset or move backwards because of an API glitch. Cumulative metrics are therefore validated in Silver before they are used.

Comments are nested JSONL records. The shared I/O code flattens relevant nested `author` fields into columns such as `author_handle` and `author_verified`.

## 4. Input Sources

| Source | Expected format | Purpose | Main data issues represented |
|---|---|---|---|
| `accounts` | JSON | Brand accounts and audience attributes | Platform aliases and bad reference data |
| `campaigns` | XLSX/CSV | Campaign dates, budget, and hashtag | Invalid date ranges |
| `sentiment_lexicon` | XML | Terms, polarity, weight, and toxic classification | Invalid polarity/weight |
| `posts` | Parquet/CSV | Post metadata and captions | Platform aliases, unknown accounts, invalid types |
| `post_metrics` | CSV | Hourly cumulative views, likes, comments, and shares | Reset counters, negatives, missing values, duplicates |
| `comments` | JSONL | Nested comment text and author data | Missing text, unknown posts, toxic words, emojis |

### 4.1 Generated data

`generate_data.py` creates synthetic landing data for a requested size. The default project run generates approximately 100 MB unless the landing data already exists.

The generator is based on `common.datagen` and uses NumPy/Pandas to create accounts, campaigns, posts, hourly metrics, and comments. It also inserts dirty values so downstream validation is exercised.

Important: generation is meant to create realistic test data, not real marketing facts.

## 5. Medallion Architecture

```text
Landing (raw inputs)
        |
        v
Bronze (raw values, normalized names, lineage/audit columns)
        |
        v
Silver (typed, standardized, deduplicated, referentially checked)
        |
        +-- quarantine (rejected rows and reject reasons)
        |
        v
Gold (business tables and KPIs)
        |
        v
Dashboard PNG charts
```

### 5.1 Landing

For normal runs, landing files are under `p14_social_media/data/landing/<source>/`.

For sample runs, `Layers(..., landing_dir=p14_social_media/sample_data)` uses `p14_social_media/sample_data/<source>/` instead.

### 5.2 Bronze

`bronze.py` calls `ingest_bronze(layers, SOURCES)`, where sources are:

- `accounts`
- `campaigns`
- `sentiment_lexicon`
- `posts`
- `post_metrics`
- `comments`

The shared Bronze ingestion:

- Finds supported files under each source directory.
- Reads them in supported formats.
- Converts every data column to string to preserve a raw, loss-minimized representation.
- Normalizes column names.
- Adds `_source_file`, `_ingested_at`, and `_batch_id`.
- Writes Parquet parts under `data/bronze/<source>/` or `data_sample/bronze/<source>/`.
- Writes a Bronze manifest in `reports/bronze_manifest.json`.

Bronze is not intended to contain final typed business values.

### 5.3 Silver

`silver.py` processes tables in dependency order:

1. Accounts
2. Campaigns
3. Sentiment lexicon
4. Posts
5. Post metrics
6. Comments

Posts depend on accounts. Metrics and comments depend on posts.

`common.medallion.build_silver()` is responsible for type casting, key deduplication, valid-row selection, and quarantine output. P14 supplies schemas, transformations, and validation rules.

Silver outputs:

- `data/silver/<table>.parquet`
- `data/quarantine/<table>.parquet`
- `data/reports/silver_dq_report.json`

Some paths may not exist if a table has no rejected rows or no separate quarantine output.

## 6. Silver Schemas and Rules

The exact schemas are defined in `silver.py`.

### 6.1 Accounts

Schema:

- `account_id`: string
- `handle`: string
- `platform`: string
- `followers`: integer
- `category`: string
- `country`: string

Rules:

- Account ID is present.
- Platform standardizes to one of Instagram, X, LinkedIn, or YouTube.
- Followers is present and at least zero.

### 6.2 Campaigns

Schema:

- `campaign_id`
- `campaign_name`
- `start_date`
- `end_date`
- `budget_inr`
- `hashtag`

Rules:

- Campaign ID is present.
- Dates are present and `end_date >= start_date`.
- Budget is present and greater than zero.
- Hashtag is stripped and converted to lowercase.

### 6.3 Sentiment lexicon

Schema:

- `term`
- `polarity`
- `weight`
- `is_toxic`

Rules:

- Term is present.
- Polarity is -1 or 1.
- Weight is from 0 through 1.
- Term is lowercased.

### 6.4 Posts

Schema:

- `post_id`
- `account_id`
- `platform`
- `posted_at`
- `post_type`
- `caption`
- `campaign_id`

Rules:

- Post ID is present.
- Account ID exists in valid Silver accounts.
- Platform is recognized after standardization.
- Posted timestamp is present.
- Post type is one of Reel, Video, Image, Carousel, or Text.
- Unique lowercase hashtags are extracted from the caption.

Platform aliases are mapped in `PLATFORM_MAP`, including `IG`, `insta`, `Twitter`, `YT`, and LinkedIn/YouTube variants.

`extract_hashtags(text)`:

- Splits text on whitespace.
- Removes surrounding punctuation.
- Keeps words beginning with `#`.
- Lowercases and removes duplicates while preserving order.
- Returns a space-separated string.

For example, `Festive #Festive #tech` becomes `#festive #tech`.

### 6.5 Post metrics

Schema:

- `post_id`
- `snapshot_ts`
- `hours_since_post`
- `views`
- `likes`
- `comments`
- `shares`

Rules:

- Post ID exists in valid Silver posts.
- Hours since posting is present and at least 1.
- All four metrics are non-null.
- All four metrics are non-negative.
- Counter sequences are monotonic.

Deduplication key: `post_id, hours_since_post`.

`flag_non_monotonic(df)` sorts snapshots by post, hour, and timestamp, calculates the running maximum for each metric, and marks values that never drop below that running maximum as valid.

This is still counter validation, not “fixing” bad values. Invalid rows are quarantined rather than repaired.

### 6.6 Comments

Schema:

- `comment_id`
- `post_id`
- `created_at`
- `author_handle`
- `author_verified`
- `text`
- `like_count`
- `language`

Rules:

- Comment ID is present.
- Post ID exists in valid Silver posts.
- Text is present and not whitespace.

Silver comments are enriched with:

- `sentiment_score`
- `is_toxic`

Custom comment timestamp formats include trailing `Z` and timezone-less ISO/space formats.

## 7. Sentiment and Toxicity Logic

`score_comments(df, lexicon_df)`:

1. Builds a lexicon dictionary of lowercased terms to `polarity * weight`.
2. Builds a set of toxic terms.
3. Splits comment text on whitespace.
4. Removes punctuation attached to tokens.
5. Matches lexicon terms.
6. Computes sentiment as the mean of matched contributions.
7. Uses zero if no lexicon terms match.
8. Marks the comment toxic if any toxic lexicon token is matched.

Example:

```text
great launch but delivery was terrible
```

The matched contributions can include `great = +0.8` and `terrible = -1.0`, producing `(-0.2 / 2) = -0.1`.

Limitations:

- Negation is not handled.
- Word order and context are not modeled.
- Emojis are supported only if they are represented in the lexicon.
- Multiple-word phrases are not a supported advanced-NLP feature.
- Scores are averages of matched terms, not a general-purpose sentiment model.

## 8. Gold Tables

Gold is built by `gold.py` from valid Silver tables and published by `common.medallion.publish_gold()`. Gold tables are written as both Parquet and CSV.

### 8.1 `post_performance`

Uses the latest valid snapshot per post, based on the maximum `hours_since_post`.

Fields include:

- Post/account/campaign metadata
- `max_hours_tracked`
- `final_views`
- `final_likes`
- `final_comments`
- `final_shares`
- `total_engagements`
- `engagement_rate_pct`
- `virality_pct`
- `hours_to_50pct`

Formulas:

```text
total_engagements = final_likes + final_comments + final_shares

engagement_rate_pct =
    total_engagements / final_views * 100
    (0 if final_views is 0)

virality_pct =
    final_shares / final_views * 100
    (0 if final_views is 0)
```

`hours_to_50pct` is the minimum tracked hour at which cumulative views are at least 50% of the post's latest/final views.

### 8.2 `best_time_to_post`

Aggregates `post_performance` by posted weekday and hour.

Fields:

- `weekday`
- `hour`
- `post_count`
- `avg_views`
- `avg_engagements`
- `avg_engagement_rate_pct`

This is the main table for “best time to post” analysis. The implementation intentionally sorts by average engagement rate and average views, rather than mutating or relying on a weekday categorical sort in the dashboard.

### 8.3 `hashtag_performance`

Expands each post's space-separated `hashtags` field into one row per hashtag and aggregates:

- `post_count`
- `total_views`
- `total_engagements`
- `avg_engagement_rate_pct`

It is built with Python loops rather than Pandas `explode()` to keep the implementation aligned with beginner-taught concepts and avoid an intermediate row explosion.

### 8.4 `content_type_summary`

Aggregates `post_performance` by `post_type`.

Fields include:

- `post_count`
- `avg_views`
- `avg_engagements`
- `avg_engagement_rate_pct`
- `avg_virality_pct`
- `avg_hours_to_50pct`

### 8.5 `comment_sentiment_by_post`

Aggregates Silver comments by post:

- `comment_count`
- `mean_sentiment`
- `positive_comments`
- `negative_comments`
- `toxic_comments`
- `toxic_rate_pct`
- Post platform and type

Positive means sentiment greater than zero. Negative means sentiment less than zero.

### 8.6 `campaign_roi`

Joins valid campaigns to campaign-linked posts.

Fields include:

- Campaign metadata
- `post_count`
- `total_views`
- `total_engagements`
- `avg_engagement_rate_pct`
- `cost_per_engagement_inr`
- `cpm_inr`

Formulas:

```text
cost_per_engagement_inr =
    campaign budget / total engagements

cpm_inr =
    campaign budget / total views * 1000
```

The result is `NaN` when the relevant denominator is zero.

### 8.7 `moderation_queue`

Contains comments where:

- `is_toxic` is true, or
- `sentiment_score <= -0.5`

Fields include comment/post metadata, text, sentiment, toxicity, and `flag_reason`. Reasons can be `toxic`, `very_negative`, or both separated by `;`.

## 9. Dashboard

`dashboard.py` reads only Gold tables and creates four PNG charts under `data/reports/charts/` or `data_sample/reports/charts/`:

1. Average views by content type: `content_type_views.png`
2. Average engagement rate by hour: `best_time_heatmap.png`
3. Top 10 hashtags by engagements: `hashtag_performance.png`
4. Campaign cost distribution and box plot: `campaign_roi.png`

The “heatmap” chart name is retained, but the current implementation plots average engagement rate over hour with Matplotlib, not a seaborn heatmap.

The dashboard is designed to be resilient to empty cost data by using `[0]` for the campaign cost plot if no valid campaign costs exist.

## 10. Setup and Run

Run commands from the repository root.

### 10.1 Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 10.2 Run sample data

```bash
python p14_social_media/run_pipeline.py --sample
```

This uses committed `sample_data/` and writes to `p14_social_media/data_sample/`.

### 10.3 Run normal/generated data

```bash
python p14_social_media/run_pipeline.py
```

The runner generates landing data if data is missing or `--generate` is passed.

### 10.4 Explicit generation

```bash
python p14_social_media/run_pipeline.py --generate --target-mb 100
```

Only use `--generate --target-mb` appropriate to your disk/time capacity. Generated data can be large.

### 10.5 Skip charts

```bash
python p14_social_media/run_pipeline.py --sample --skip-charts
```

### 10.6 Run tests

From the repository root:

```bash
python -m pytest p14_social_media/tests -q
```

Or for verbose P14 tests:

```bash
python -m pytest p14_social_media -v
```

Some test environments may require activating a virtual environment before running this command.

## 11. Test Strategy

The P14 tests cover:

- Bronze source ingestion and audit columns.
- Silver data-quality counts.
- Quarantine reasons.
- Platform and hashtag transformations.
- Monotonic metric validation.
- Comment scoring and toxicity.
- Gold table names and KPI values.
- Campaign ROI.
- Hashtag aggregation.
- Moderation output.
- Dashboard chart creation.
- Generated end-to-end execution.

The test suite includes unit tests, a sample-data golden test, and a small generated-data end-to-end test.

For an exact test list, inspect:

- `p14_social_media/tests/bronze_test.py`
- `p14_social_media/tests/silver_test.py`
- `p14_social_media/tests/gold_test.py`
- `p14_social_media/tests/run_pipeline_test.py`
- `p14_social_media/tests/test_pipeline.py`

## 12. Common Workflow for Teammates

To investigate or change the project:

1. Start with `p14_social_media/README.md` for the short overview.
2. Read this guide for full context.
3. Read `DECISIONS.md` for why implementation choices were made.
4. Inspect `bronze.py` for the source contract.
5. Inspect `silver.py` for quality rules and transformations.
6. Inspect `gold.py` for KPI formulas.
7. Inspect `dashboard.py` for presentation.
8. Inspect tests before changing behavior.
9. Run the smallest relevant test file.
10. Run the P14 suite.

Examples:

- Changing a validation rule: edit `silver.py`, update or add a test in `silver_test.py`, run that test file.
- Changing a KPI: edit `gold.py`, update `gold_test.py` or `test_pipeline.py`, run it.
- Changing a chart: edit `dashboard.py`, update/run `run_pipeline_test.py`.
- Changing input generation: edit `generate_data.py`, consider test runtime and end-to-end coverage.

## 13. Typical Outputs

After a sample or full run, inspect:

```text
p14_social_media/data_sample/       # sample run output
p14_social_media/data/              # normal run output
```

or the root selected by `Layers`.

Typical subdirectories:

```text
landing/
bronze/
silver/
quarantine/
gold/
reports/
  bronze_manifest.json
  silver_dq_report.json
  charts/
```

Gold is consumable through both `.parquet` and `.csv` files.

## 14. Common Failure Scenarios

### Missing pytest

Install/activate the environment:

```bash
python -m pip install pytest
```

### Missing dependencies

```bash
python -m pip install -r requirements.txt
```

### Missing landing source

Bronze raises `FileNotFoundError` if a source directory has no supported file.

Check:

- The source directory exists.
- It contains a supported extension.
- The filename is not filtered by pytest or placed in an unexpected directory.

Supported formats are defined in `common/io.py`.

### Wrong working directory

Run from the repository root or a location where imports can resolve. P14 scripts insert the repository root into `sys.path`, but relative commands and test discovery are clearer from the root.

### Stale generated output

Normal Bronze ingestion resets source Bronze directories, but investigate the selected `data_root` if old output appears. Remove or regenerate only the target project output directory that you intentionally own.

### Charts are empty

Check that Gold tables exist and contain rows. The dashboard reads Gold from the selected layers object.

### Module import errors

Confirm you are in the repository and that `common` and `p14_social_media` are importable. Activate the correct virtual environment.

## 15. Design Decisions and Constraints

Key choices are documented in `DECISIONS.md`, including:

- Reuse of shared `common/` helpers instead of custom I/O.
- Simple Python string and dictionary/set logic instead of regex/explode-heavy transformations.
- Weighted lexicon sentiment.
- Quarantine instead of repairing invalid metric rows.
- Explicit comment datetime formats.
- Silver dependency/referential-integrity ordering.
- KPI definitions.
- Minimal charts compatible with shared class helpers.

Important constraints:

- The project is local and file-based.
- Bronze, Silver, and Gold use Parquet/CSV rather than a database or distributed engine.
- It follows the course/shared framework rather than a production cloud architecture.
- Sentiment is lexicon-based and intentionally simple.
- Campaign ROI attribution is limited to posts with a campaign ID and valid joined campaign.

## 16. How to Explain the Project in an Interview or Presentation

A concise explanation:

> P14 is a local medallion lakehouse for social-media analytics. I ingest accounts, campaigns, posts, cumulative metric snapshots, comments, and a sentiment lexicon in multiple formats into Bronze. In Silver, I cast and standardize data, enforce referential integrity and business rules, deduplicate snapshots, quarantine bad rows, and score comments using a lexicon. In Gold, I aggregate post performance, best posting times, hashtags, content types, comment sentiment, campaign ROI, and moderation candidates. The pipeline publishes Parquet and CSV outputs and generates dashboard charts.

Useful follow-up points:

- Bronze preserves raw values and lineage.
- Silver protects downstream tables through validation and quarantine.
- Gold metrics are reproducible formulas over Silver data.
- Cumulative counters require monotonic validation.
- The project uses shared file and format abstractions.
- Tests cover each layer and a full end-to-end run.

## 17. Suggested ChatGPT Prompt

Paste this guide and use prompts such as:

```text
Using this project guide as the source of truth:

1. Explain the P14 project as a 5-minute technical presentation.
2. Draw a data-flow diagram and identify dependencies between tables.
3. Describe the Bronze, Silver, and Gold responsibilities.
4. Explain the sentiment_score formula and its limitations.
5. Trace one post through every layer.
6. Identify files that should be changed for a proposed feature.
7. Write a test plan for [feature or bug].
8. Point out any inconsistencies between the guide and the code.
9. Suggest improvements that preserve the project's beginner-friendly scope.
10. Do not invent facts that are not in the guide or repository.
```

## 18. Questions for ChatGPT to Answer Carefully

- "Which file owns each Silver validation rule?"
- "How would I add a new source safely?"
- "How would I add negation handling to sentiment?"
- "How would I add a new Gold table?"
- "What is the end-to-end data lineage for `post_performance`?"
- "What happens to invalid rows?"
- "How should I interpret campaign ROI?"
- "What would need to change to move this from local files to a database or cloud platform?"
- "How should teammates divide work without changing shared contracts?"

## 19. Known Ambiguities / Areas for Future Work

- Negation-aware sentiment.
- Phrases and emoji context.
- More robust null/invalid data handling.
- A production-style author/influencer dimension.
- Engagement-decay modeling.
- Configuration for source-specific schemas.
- More complete orchestration and run metadata.
- Incremental/streaming ingestion rather than full reruns.
- Database or object-store-backed lakehouse support.
- A real BI or web dashboard instead of PNG files.

## 20. Source-of-Truth Checklist

When guide and code disagree, check in this order:

1. The relevant P14 module.
2. Shared `common/` implementation.
3. P14 tests.
4. `DECISIONS.md`.
5. Short `p14_social_media/README.md`.
6. This guide.

Code and tests are authoritative for exact behavior; this guide is designed to make that behavior understandable.
