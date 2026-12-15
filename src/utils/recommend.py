import pandas as pd
from .aggregations import aggregate_metrics


def recommend_albums(
    df: pd.DataFrame,
    *,
    oldness_weight: float = 0.25,
    rating_weight: float = 0.45,
    play_weight: float = 0.30,
    top_n: int = 100,
) -> pd.DataFrame:
    """Score and rank albums for recommendation.

    Score = weighted sum of:
      - Oldness Score  : days since last play (older = higher, normalized 0-1)
      - Rating Score   : Rating Time-Weighted Mean / 5
      - Play Score     : inverse of Play Count Mean (less played = higher, normalized 0-1)
    """
    album_metrics = aggregate_metrics(df, "Album")
    if album_metrics.empty or not {"Artist", "Album"}.issubset(album_metrics.columns):
        return pd.DataFrame()

    if "Play Date UTC" not in df.columns:
        return pd.DataFrame()

    tracks = df.copy()
    tracks["Play Date UTC"] = pd.to_datetime(tracks["Play Date UTC"], errors="coerce")
    global_min_date = tracks["Play Date UTC"].min()

    # Last play date per album (use min = earliest play among tracks as "staleness" proxy)
    album_last_play = (
        tracks.groupby(["Artist", "Album"])["Play Date UTC"]
        .min()
        .fillna(global_min_date)
        .reset_index(name="Last Play Date")
    )
    album_metrics = pd.merge(album_metrics, album_last_play, on=["Artist", "Album"], how="left")

    today = pd.Timestamp.now()
    album_metrics["Days Since Last Play"] = (today - album_metrics["Last Play Date"]).dt.days

    # Oldness Score (normalized)
    max_days = album_metrics["Days Since Last Play"].max()
    album_metrics["Oldness Score"] = (
        album_metrics["Days Since Last Play"] / max_days if max_days > 0 else 0
    )

    # Rating Score
    album_metrics["Rating Score"] = (
        album_metrics["Rating Time-Weighted Mean"].fillna(0) / 5.0
        if "Rating Time-Weighted Mean" in album_metrics.columns
        else 0
    )

    # Play Score (inverse, normalized)
    if "Play Count Mean" in album_metrics.columns:
        album_metrics["Play Score"] = 1 / (album_metrics["Play Count Mean"].fillna(0) + 1)
        max_play = album_metrics["Play Score"].max()
        if max_play > 0:
            album_metrics["Play Score"] = album_metrics["Play Score"] / max_play
    else:
        album_metrics["Play Score"] = 0

    # Combined score
    album_metrics["Recommendation Score"] = (
        oldness_weight * album_metrics["Oldness Score"]
        + rating_weight * album_metrics["Rating Score"]
        + play_weight * album_metrics["Play Score"]
    )

    result = album_metrics.sort_values("Recommendation Score", ascending=False).head(top_n)
    return result[
        ["Artist", "Album", "Recommendation Score", "Days Since Last Play",
         "Rating Time-Weighted Mean", "Play Count Mean"]
    ]
