"""Generate >=100 MB of raw landing data for the Social Media Analytics lakehouse.

landing/
  accounts/accounts.json                    JSON    - brand accounts across platforms
  campaigns/campaigns.xlsx                  Excel   - marketing campaigns with budget & hashtag
  sentiment_lexicon/sentiment_lexicon.xml   XML     - word/emoji polarity + toxicity lexicon (reference data)
  posts/posts.parquet                       Parquet - published posts with captions
  post_metrics/post_metrics.csv             CSV     - hourly CUMULATIVE metric snapshots from platform APIs (~70%)
  comments/comments.jsonl                   JSONL   - nested user comments (~30%)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common.datagen import MB, cli, dirty, fill_until, ids, variants, write_file  # noqa: E402

PLATFORMS = ["Instagram", "X", "LinkedIn", "YouTube"]
POST_TYPES = {"Reel": 2.0, "Video": 1.5, "Image": 1.0, "Carousel": 1.2, "Text": 0.5}
HASHTAGS = ["#tech", "#ai", "#travel", "#food", "#fitness", "#sale", "#music", "#python", "#launch", "#festive"]
POSITIVE = {"love": 1.0, "great": 0.8, "amazing": 1.0, "awesome": 0.9, "best": 0.8, "fantastic": 1.0, "nice": 0.5, "😍": 1.0, "🔥": 0.8, "👍": 0.6}
NEGATIVE = {"hate": 1.0, "bad": 0.7, "terrible": 1.0, "worst": 1.0, "boring": 0.6, "scam": 1.0, "disappointed": 0.8, "😡": 1.0, "👎": 0.7}
TOXIC = {"idiot": 1.0, "stupid": 0.9, "trash": 0.8}
NEUTRAL = ["the", "this", "product", "when", "launch", "price", "delivery", "today", "team", "update", "video", "new", "is", "so"]
HOURS_TRACKED = 72
BYTES_PER_METRIC_ROW = 62
START = pd.Timestamp("2024-01-01")


def lexicon():
    rows = [{"term": w, "polarity": 1, "weight": v, "is_toxic": False} for w, v in POSITIVE.items()]
    rows += [{"term": w, "polarity": -1, "weight": v, "is_toxic": False} for w, v in NEGATIVE.items()]
    rows += [{"term": w, "polarity": -1, "weight": v, "is_toxic": True} for w, v in TOXIC.items()]
    return pd.DataFrame(rows)


def generate(landing, target_mb=100, seed=42):
    landing = Path(landing)
    rng = np.random.default_rng(seed)
    n_acc, n_camp = 60, 25
    n_posts = max(50, math.ceil(target_mb * 0.7 * MB / BYTES_PER_METRIC_ROW / HOURS_TRACKED))
    acc_ids, camp_ids, post_ids = ids("AC", np.arange(1, n_acc + 1), 3), ids("CMP", np.arange(1, n_camp + 1), 3), ids("PST", np.arange(1, n_posts + 1), 7)
    acc_platform = rng.choice(PLATFORMS, n_acc)
    followers = rng.lognormal(10, 1.2, n_acc).astype(int) + 500
    write_file(pd.DataFrame({"account_id": acc_ids, "handle": [f"@brand_{i}" for i in range(1, n_acc + 1)], "platform": acc_platform,
                             "followers": followers, "category": rng.choice(["Fashion", "Tech", "Food", "Travel", "Fitness"], n_acc),
                             "country": rng.choice(["IN", "US", "UK", "AE"], n_acc)}), landing / "accounts" / "accounts.json", "json")
    c_start = START + pd.to_timedelta(rng.integers(0, 300, n_camp), unit="D")
    camp_tag = rng.choice(HASHTAGS, n_camp)
    write_file(pd.DataFrame({"campaign_id": camp_ids, "campaign_name": [f"Campaign {i}" for i in range(1, n_camp + 1)],
                             "start_date": c_start.strftime("%Y-%m-%d"), "end_date": (c_start + pd.to_timedelta(rng.integers(7, 45, n_camp), unit="D")).strftime("%Y-%m-%d"),
                             "budget_inr": rng.integers(50_000, 2_000_000, n_camp), "hashtag": camp_tag}),
               landing / "campaigns" / "campaigns.xlsx", "xlsx")
    write_file(lexicon(), landing / "sentiment_lexicon" / "sentiment_lexicon.xml", "xml")

    pa = rng.integers(0, n_acc, n_posts)
    ptype = rng.choice(list(POST_TYPES), n_posts, p=[0.25, 0.15, 0.3, 0.15, 0.15])
    posted = START + pd.to_timedelta(rng.integers(0, 365 * 24, n_posts), unit="h") + pd.to_timedelta(rng.integers(0, 60, n_posts), unit="min")
    hour = posted.hour.to_numpy()
    in_camp = rng.random(n_posts) < 0.3
    camp = np.where(in_camp, rng.integers(0, n_camp, n_posts), -1)
    tags = [" ".join(rng.choice(HASHTAGS, rng.integers(1, 4), replace=False)) for _ in range(n_posts)]
    captions = np.array([f"New drop from our team {t}" + (f" {camp_tag[c]}" if c >= 0 else "") for t, c in zip(tags, camp)], dtype=object)
    write_file(dirty(pd.DataFrame({
        "post_id": post_ids, "account_id": acc_ids[pa], "platform": variants(acc_platform[pa], {"Instagram": ["Instagram", "IG", "insta"], "X": ["X", "Twitter"],
                                                                                                "LinkedIn": ["LinkedIn", "linkedin"], "YouTube": ["YouTube", "YT"]}, rng),
        "posted_at": posted.strftime("%Y-%m-%dT%H:%M:%S"), "post_type": ptype, "caption": captions,
        "campaign_id": np.where(camp >= 0, camp_ids[np.maximum(camp, 0)], ""),
    }), rng, rate=0.003, corrupt={"account_id": ["AC999"]}), landing / "posts" / "posts.parquet", "parquet")

    time_boost = 1 + 0.6 * np.exp(-((hour - 19) ** 2) / 8)
    reach = followers[pa] * rng.uniform(0.1, 0.6, n_posts) * np.array([POST_TYPES[t] for t in ptype]) * time_boost
    final = {"views": reach, "likes": reach * rng.uniform(0.02, 0.08, n_posts), "comments": reach * rng.uniform(0.001, 0.006, n_posts),
             "shares": reach * rng.uniform(0.001, 0.01, n_posts)}
    tau = rng.uniform(4, 18, n_posts)

    def metrics(rng, start, size):
        k = np.arange(start, start + size) % (n_posts * HOURS_TRACKED)
        p, h = k // HOURS_TRACKED, k % HOURS_TRACKED + 1
        frac = 1 - np.exp(-h / tau[p])
        df = pd.DataFrame({"post_id": post_ids[p], "snapshot_ts": (posted[p] + pd.to_timedelta(h, unit="h")).strftime("%Y-%m-%d %H:%M:%S"),
                           "hours_since_post": h, **{m: np.floor(v[p] * frac).astype(int) for m, v in final.items()}})
        return dirty(df, rng, rate=0.002, corrupt={"likes": ["0", "-1"], "views": ["NaN"]})

    pos_w, neg_w, tox_w = list(POSITIVE), list(NEGATIVE), list(TOXIC)
    post_p = reach / reach.sum()

    def comments(rng, start, size):
        p = rng.choice(n_posts, size, p=post_p)
        mood = rng.choice(3, size, p=[0.55, 0.3, 0.15])
        words = rng.choice(NEUTRAL, (size, 6))
        senti = np.where(mood == 0, rng.choice(pos_w, size), np.where(mood == 1, rng.choice(neg_w, size), ""))
        extra = np.where(rng.random(size) < 0.04, rng.choice(tox_w, size), "")
        text = [" ".join([*w[: rng.integers(3, 7)], s, x]).strip() for w, s, x in zip(words, senti, extra)]
        df = pd.DataFrame({
            "comment_id": ids("CM", np.arange(start + 1, start + size + 1), 9), "post_id": post_ids[p],
            "created_at": (posted[p] + pd.to_timedelta(rng.integers(1, HOURS_TRACKED * 60, size), unit="min")).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "author__handle": ids("@user", rng.integers(1, 200000, size), 6), "author__verified": rng.random(size) < 0.03,
            "text": text, "like_count": rng.poisson(2, size), "language": rng.choice(["en", "hi-en", "en"], size),
        })
        return dirty(df, rng, rate=0.003, nulls=["text"], corrupt={"post_id": ["PST9999999"]})

    fill_until(landing / "post_metrics" / "post_metrics.csv", metrics, target_mb * 0.7, "csv", chunk_rows=36_000, seed=seed + 1)
    fill_until(landing / "comments" / "comments.jsonl", comments, target_mb * 0.3, "jsonl", seed=seed + 2)


if __name__ == "__main__":
    cli(generate, Path(__file__).resolve().parent)
