# P14 — Social Media Analytics Lakehouse (Digital Marketing)

**Problem.** Platform APIs return **cumulative** post metrics every hour. API glitches sometimes make counters go backwards.
Comments arrive as nested JSON with emojis. Marketing wants post performance, the best time to post, hashtag and content-type insights,
comment sentiment and toxicity (from a lexicon stored as **reference data**), and campaign ROI.

## Architecture

```
 accounts.json ───────────┐      SILVER                                                    GOLD
 campaigns.xlsx ──────────┤      campaigns (end ≥ start, budget > 0)                       post_performance (final metrics, ER %,
 sentiment_lexicon.xml ───┤      sentiment_lexicon (polarity ±1, weight 0..1)                virality, hours_to_50pct)
 posts.parquet ───────────┼─▶ B ─▶ posts (platform std, hashtags extracted)       ──────▶ best_time_to_post (weekday × hour)
 post_metrics.csv   70% ──┤   R    post_metrics ── flag_non_monotonic():                   hashtag_performance · content_type_summary
 comments.jsonl     30% ──┘   O      counters must not drop below running max            comment_sentiment_by_post
   nested author.*            N    comments ── score_comments(): tokens + emoji   ──────▶ campaign_roi (cost/engagement, CPM)
                              Z      join lexicon → mean weighted polarity                 moderation_queue (toxic / very negative)
```

## Input files

| Source | Format | Share | Injected issues |
|---|---|---|---|
| accounts | JSON | tiny | — |
| campaigns | XLSX (sample: CSV) | tiny | (sample: end date before start) |
| sentiment_lexicon | XML | tiny | (sample: polarity 0) |
| posts | Parquet (sample: CSV) | ~2 MB | `IG`/`insta`/`Twitter`/`YT` platform aliases, unknown account |
| post_metrics | CSV (72 hourly snapshots per post) | ~70% | likes reset to `0`/`-1`, `NaN` views, duplicates |
| comments | JSONL nested `author` | ~30% | missing text, unknown post, toxic words, emojis |

## Project files

| File | Responsibility |
|---|---|
| `generate_data.py` | Generates >= 100 MB of realistic dirty landing data across all 6 sources. |
| `pipeline.py` | Implements `bronze()`, `silver()`, and `gold()` layers using `common.medallion`. |
| `dashboard.py` | Generates 4 Gold-layer PNG charts into `reports/charts/`. |
| `run_pipeline.py` | CLI entry point (`--sample`, `--generate`, `--target-mb`, `--skip-charts`). |
| `tests/test_pipeline.py` | Unit tests, golden tests on `sample_data/`, and end-to-end test on generated data. |
| `DECISIONS.md` | Records design choices, trade-offs, and constraints followed in this implementation. |

## Silver quality rules

- **accounts**: valid `account_id`, standardized `platform` (`Instagram`, `X`, `LinkedIn`, `YouTube`), `followers >= 0`.
- **campaigns**: `end_date >= start_date`, `budget_inr > 0`, lowercased `hashtag`.
- **sentiment_lexicon**: `polarity` in `{-1, 1}`, `weight` in `[0, 1]`.
- **posts**: standardized `platform`, extracted unique lowercase `hashtags`, valid `post_type`, `account_id` exists in Silver `accounts`.
- **post_metrics**: deduplicated on `(post_id, hours_since_post)`, `post_id` exists in Silver `posts`, non-null and non-negative metrics, monotonic cumulative counters (`flag_non_monotonic`).
- **comments**: `post_id` exists in Silver `posts`, non-empty `text`, scored via `score_comments()` (`sentiment_score`, `is_toxic`).

## Gold tables

1. `post_performance` — final views/likes/comments/shares, `total_engagements`, `engagement_rate_pct`, `virality_pct`, `hours_to_50pct`.
2. `best_time_to_post` — `post_count`, `avg_views`, `avg_engagements`, `avg_engagement_rate_pct` grouped by `weekday` × `hour`.
3. `hashtag_performance` — `post_count`, `total_views`, `total_engagements`, `avg_engagement_rate_pct` per hashtag.
4. `content_type_summary` — performance metrics grouped by `post_type`.
5. `comment_sentiment_by_post` — comment counts, `mean_sentiment`, positive/negative/toxic counts, `toxic_rate_pct`.
6. `campaign_roi` — campaign budget joined with post outcomes to compute `cost_per_engagement_inr` and `cpm_inr`.
7. `moderation_queue` — comments flagged as `is_toxic` or very negative (`sentiment_score <= -0.5`).

## Run

```bash
# Quick sample run + unit/golden/E2E tests
python p14_social_media/run_pipeline.py --sample && pytest p14_social_media -v

# Full 100 MB run
python p14_social_media/run_pipeline.py
```

## Extensions
Negation handling in sentiment ("not good"), influencer detection from comment authors, and engagement-decay curve fitting with `np.polyfit` on log values.
