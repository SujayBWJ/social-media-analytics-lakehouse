# P14 Social Media Analytics — Design Decisions & Trade-offs

This document records the engineering decisions, constraints, and trade-offs made while building `p14_social_media`. Every choice was made to:
1. Stay strictly within the Python, NumPy, Pandas, Pytest, and shared `common/` framework concepts taught in class (`notes.md` and `student-de-projects/`).
2. Keep the implementation simple, readable, and easy to explain.
3. Fulfill every requirement in `p14_social_media/README.md` and pass all automated tests.

---

## 1. Reusing `common/` Framework Helpers vs. Custom I/O
- **Decision:** Use `common.medallion` (`ingest_bronze`, `read_bronze`, `build_silver`, `read_silver`, `publish_gold`, `save_report`, `standardize`), `common.runner.main`, and `common.charts` (`new_fig`, `save`) without modifying any file inside `common/`.
- **Why:** `common/` already handles multi-format ingestion (JSON, JSONL flattening of `author.*` to `author_handle` and `author_verified`, XML, XLSX, CSV, Parquet), audit columns (`_source_file`, `_ingested_at`, `_batch_id`), deduplication, and quarantine reporting. Reusing it avoids code duplication and keeps `pipeline.py` focused strictly on social media business rules.
- **Trade-off:** `common.medallion.publish_gold()` writes Gold tables as both `.parquet` and `.csv`. Although `notes.md` mentions storing layer outputs in Parquet only, all Bronze, Silver, Quarantine, and Gold layers are written in Parquet, and the extra Gold `.csv` comes automatically from the shared framework contract.

---

## 2. Tokenizing Comments & Extracting Hashtags with Python `dict`/`split()` Instead of Regex/`explode()`
- **Decision:** Implemented `extract_hashtags()` and `score_comments()` using Python string methods (`.lower()`, `.split()`, `.strip(...)`, `.startswith("#")`), `dict.fromkeys()`, `dict`, and `set` lookups instead of the `re` module or Pandas `.explode()`.
- **Why:**
  - `notes.md` explicitly covers Python `dict`, `set`, `list`, `str.split()`, `str.lower()`, `dict.fromkeys()`, and loops — it does not cover `re` or `.explode()`.
  - On ~30 MB of comments (~150k+ rows), `.explode()` multiplies row count by ~6x–8x before grouping back, using much more memory. A Python `dict`/`set` loop over tokens runs in under a second with minimal memory and is straightforward to walk through line-by-line.
- **Trade-off:** Punctuation attached to words is handled via `.strip(".,!?;:\"'()[]")`, and multi-word negation (e.g., `"not good"`) is left out (noted under `README.md` Extensions).

---

## 3. Sentiment Scoring Formula (`polarity * weight`)
- **Decision:** Each matched lexicon word contributes `polarity * weight` (e.g., `"great"` = `+1 * 0.8 = +0.8`, `"terrible"` = `-1 * 1.0 = -1.0`), and a comment's `sentiment_score` is the mean across all matched lexicon words (or `0.0` if no lexicon word appears). Any matched word with `is_toxic == True` sets `is_toxic = True`.
- **Why:** `sentiment_lexicon.xml` provides both `polarity` (`±1`) and `weight` (`0..1`). Using `polarity * weight` makes use of both columns while keeping scores bounded in `[-1.0, 1.0]`.
- **Trade-off:** Simple lexicon averaging does not account for word order or negation, which keeps the logic transparent and easy to explain.

---

## 4. Non-Monotonic Counter Validation (`flag_non_monotonic`)
- **Decision:** Validate `post_metrics` in Silver with three complementary rules after deduplicating on `["post_id", "hours_since_post"]`:
  1. `non_null_metrics`: `views`, `likes`, `comments`, `shares` must not be `NaN`.
  2. `non_negative`: all four counters must be `>= 0`.
  3. `monotonic`: after sorting by `["post_id", "hours_since_post", "snapshot_ts"]`, no non-null counter may drop below its `groupby("post_id").cummax()` running maximum.
- **Why:** A reset to `0` or a lower number (like `likes` dropping from `300` to `250`) is caught by `monotonic`. However, if a `-1` API glitch happened at `hours_since_post == 1`, `cummax()` at hour 1 would also be `-1`, so `monotonic` alone would miss it. Adding `non_negative` catches `-1` at any hour, and `non_null_metrics` catches `NaN` views with an explicit quarantine reason.
- **Trade-off:** Bad snapshots are quarantined rather than forward-filled or interpolated, preserving data integrity so Gold never reports fabricated numbers.

---

## 5. Custom Datetime Format for `comments.created_at`
- **Decision:** Passed `("datetime", ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"])` in the `comments` schema for `cast_columns()`.
- **Why:** `comments.jsonl` timestamps include a trailing `Z` (`2024-10-25T19:30:00Z`), which is not included in `common.medallion.DEFAULT_DATE_FORMATS`. Specifying the format list in `pipeline.py` fixes parsing without editing shared `common/` code.

---

## 6. Referential Integrity Ordering in Silver
- **Decision:** Process Silver tables in dependency order:
  1. `accounts`, `campaigns`, `sentiment_lexicon` (reference/dimension tables)
  2. `posts` (checks `account_id` exists in valid Silver `accounts`)
  3. `post_metrics` and `comments` (check `post_id` exists in valid Silver `posts`)
- **Why:** Prevents orphan records (such as `AC999` posts or `PST9999999` comments/metrics) from distorting Gold KPIs, while routing rejected rows to `quarantine/` with clear `_reject_reason` values.
- **Note on `posts.campaign_id`:** Organic posts have an empty `campaign_id`, so empty `campaign_id` is allowed in Silver `posts`. `campaign_roi` only matches posts whose `campaign_id` joins to valid Silver `campaigns`.

---

## 7. Gold KPI Definitions
- **`post_performance`:** Uses the valid snapshot at maximum `hours_since_post` per post for `final_views`, `final_likes`, `final_comments`, `final_shares`.
  - `total_engagements = final_likes + final_comments + final_shares`
  - `engagement_rate_pct = (total_engagements / final_views) * 100` (`0.0` if `final_views == 0`)
  - `virality_pct = (final_shares / final_views) * 100` (`0.0` if `final_views == 0`)
  - `hours_to_50pct`: minimum `hours_since_post` where cumulative `views >= 0.5 * final_views`.
- **`best_time_to_post`:** Aggregates `post_performance` by `weekday` (ordered Monday–Sunday) and `hour` (`0..23`).
- **`hashtag_performance`:** Expands each post's deduplicated `hashtags` string into rows and aggregates `post_count`, `total_views`, `total_engagements`, and `avg_engagement_rate_pct`.
- **`content_type_summary`:** Aggregates `post_performance` by `post_type` (`Reel`, `Video`, `Carousel`, `Image`, `Text`).
- **`comment_sentiment_by_post`:** Aggregates Silver `comments` per `post_id` for `comment_count`, `mean_sentiment`, positive/negative/toxic counts, and `toxic_rate_pct`.
- **`campaign_roi`:** Left-joins valid `campaigns` with campaign-linked `post_performance` to compute `cost_per_engagement_inr` (`budget_inr / total_engagements`) and `cpm_inr` (`budget_inr / total_views * 1000`), returning `NaN` when denominator is `0`.
- **`moderation_queue`:** Filters Silver `comments` where `is_toxic == True` or `sentiment_score <= -0.5` ("very negative"), recording `flag_reason`.

---

## 8. Minimal Dashboard (`dashboard.py`) Using `common.charts`
- **Decision:** Built `dashboard.py` with 4 basic plots (`sns.barplot` and `sns.heatmap`) saved via `common.charts.new_fig` and `common.charts.save`, reading only from Gold tables.
- **Why:** Although `notes.md` noted Matplotlib had not yet been covered in the first 7 days of class, the project skeleton (`common/runner.py`, `common/charts.py`, `requirements.txt`, and `student-de-projects/README.md`) expects `dashboard(layers)` to generate PNG charts into `reports/charts/`. Keeping `dashboard.py` minimal (4 simple charts with no advanced styling) satisfies the framework contract while remaining easy to explain.
