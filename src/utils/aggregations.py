import pandas as pd
import numpy as np

GROUP_MAP: dict[str, list[str]] = {
    "Track": ["Artist", "Album", "Name"],
    "Album": ["Artist", "Album"],
    "Artist": ["Artist"],
    "Country": ["Country"],
    "Genre": ["Genre"],
    "Sub Genre 1": ["Sub Genre 1"],
    "Sub Genre 2": ["Sub Genre 2"],
    "Year": ["Year"],
}


def filter_df(
    df: pd.DataFrame,
    *,
    exclude_null_rating: bool = True,
    countries: list[str] | None = None,
    genres: list[str] | None = None,
    sub_genre1: list[str] | None = None,
    sub_genre2: list[str] | None = None,
    years: list | None = None,
) -> pd.DataFrame:
    """Apply rating / country / genre / sub-genre / year filters."""
    out = df.copy()

    if exclude_null_rating and "Rating" in out.columns:
        out = out[out["Rating"].notna()]

    _filters = {
        "Country": countries,
        "Genre": genres,
        "Sub Genre 1": sub_genre1,
        "Sub Genre 2": sub_genre2,
        "Year": years,
    }
    for col, values in _filters.items():
        if values and col in out.columns:
            out = out[out[col].isin(values)]

    return out


def aggregate_metrics(df: pd.DataFrame, group_level: str) -> pd.DataFrame:
    """Aggregate metrics by the given group level.

    Returns a DataFrame with columns:
      Track Count, Album Count, Artist Count,
      Play Count Total, Play Count Mean,
      Rating Mean, Rating Time-Weighted Mean
    """
    if group_level not in GROUP_MAP:
        raise ValueError(f"Unknown group_level: {group_level}")

    key_track = ["Artist", "Album", "Name"]
    base = df.copy()
    for c in key_track + ["Play Count", "Rating", "Total Time"]:
        if c not in base.columns:
            base[c] = np.nan

    tracks = base.drop_duplicates(subset=key_track)

    group_cols = [c for c in GROUP_MAP[group_level] if c in tracks.columns]
    if not group_cols:
        tracks["_ALL"] = "ALL"
        group_cols = ["_ALL"]

    agg_results = []
    for keys, g in tracks.groupby(group_cols):
        if not isinstance(keys, tuple):
            keys = (keys,)

        total_time = g["Total Time"].sum()
        if total_time and total_time > 0:
            rating_weighted = (g["Rating"] * g["Total Time"]).sum() / total_time
        else:
            rating_weighted = np.nan

        row = dict(zip(group_cols, keys))
        row.update({
            "Track Count": len(g),
            "Album Count": g[["Artist", "Album"]].drop_duplicates().shape[0] if {"Artist", "Album"}.issubset(g.columns) else 0,
            "Artist Count": g["Artist"].nunique() if "Artist" in g.columns else 0,
            "Play Count Total": g["Play Count"].sum(min_count=1),
            "Play Count Mean": g["Play Count"].mean(),
            "Rating Mean": g["Rating"].mean(),
            "Rating Time-Weighted Mean": rating_weighted,
        })

        # Carry forward categorical columns for downstream use (e.g. color-by in charts)
        for extra in ["Genre", "Sub Genre 1", "Sub Genre 2", "Country"]:
            if extra not in row and extra in g.columns:
                vals = g[extra].dropna().unique()
                row[extra] = vals[0] if len(vals) == 1 else ", ".join(sorted(vals.astype(str)))

        agg_results.append(row)

    return pd.DataFrame(agg_results)
