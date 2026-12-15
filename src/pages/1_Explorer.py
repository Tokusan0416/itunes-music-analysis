import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.setting import ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS
from utils.loader import load_itunes_df
from utils.aggregations import GROUP_MAP, filter_df, aggregate_metrics

st.set_page_config(page_title="Explorer", layout="wide")
st.title("Explorer")

df = load_itunes_df(ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS)

# --- Sidebar: global filters only ---
st.sidebar.header("Filters")

rating_choice = st.sidebar.selectbox(
    "Rating NULL filter",
    ["Exclude NULL Rating", "Include NULL Rating"],
)
exclude_null = rating_choice.startswith("Exclude")


def _unique_sorted(col: str) -> list:
    return sorted(df[col].dropna().unique().tolist()) if col in df.columns else []


filter_kwargs: dict = {}
for col, kwarg in {"Country": "countries", "Genre": "genres", "Sub Genre 1": "sub_genre1", "Sub Genre 2": "sub_genre2", "Year": "years"}.items():
    options = ["All"] + _unique_sorted(col)
    selected = st.sidebar.selectbox(f"Filter by {col}", options, index=0)
    filter_kwargs[kwarg] = None if selected == "All" else [selected]

df_filtered = filter_df(df, exclude_null_rating=exclude_null, **filter_kwargs)

# --- Aggregated Metrics ---
st.subheader("Metrics")
group_keys = list(GROUP_MAP.keys())
group_choice = st.selectbox("Aggregation unit", group_keys, index=group_keys.index("Album"))

metrics_df = aggregate_metrics(df_filtered, group_choice)

label_cols = [c for c in GROUP_MAP[group_choice] if c in metrics_df.columns]
metrics_df["label"] = (
    metrics_df[label_cols].astype(str).agg(" - ".join, axis=1)
    if label_cols else "ALL"
)

if "Play Count Total" in metrics_df.columns:
    metrics_df = metrics_df.sort_values("Play Count Total", ascending=False)

formatted = metrics_df.copy()
for col in ["Track Count", "Album Count", "Artist Count"]:
    if col in formatted.columns:
        formatted[col] = pd.to_numeric(formatted[col], errors="coerce").fillna(0).astype(int)

num_cols = formatted.select_dtypes(include=["float", "int"]).columns.difference(
    ["Track Count", "Album Count", "Artist Count"]
)
formatted.loc[:, num_cols] = formatted.loc[:, num_cols].round(2)

display_order = [
    "label", "Rating Time-Weighted Mean",
    "Play Count Mean", "Play Count Total",
    "Track Count", "Album Count", "Artist Count",
]
cols_order = [c for c in display_order if c in formatted.columns]
st.dataframe(formatted[cols_order], use_container_width=True)

# --- Raw tracks table ---
st.subheader("Raw Tracks")

raw_cols = ["Artist", "Album", "Name", "Play Count", "Rating",
            "Play Date UTC", "Track Number", "Track Count", "Disc Number"]
available = [c for c in raw_cols if c in df_filtered.columns]

if available:
    raw = df_filtered[available].copy()
    for c in ["Disc Number", "Track Number", "Play Count"]:
        if c in raw.columns:
            raw[c] = pd.to_numeric(raw[c], errors="coerce")
    if "Play Count" in raw.columns:
        raw["Play Count"] = raw["Play Count"].fillna(0).astype(int)

    if "Rating" in raw.columns:
        raw["Rating"] = pd.to_numeric(raw["Rating"], errors="coerce").apply(
            lambda r: "" if pd.isna(r) else ("★" * int(round(r)) + "☆" * (5 - int(round(r))))
        )

    sort_cols = [c for c in ["Artist", "Album", "Disc Number", "Track Number"] if c in raw.columns]
    if sort_cols:
        raw = raw.sort_values(sort_cols, na_position="last")

    st.dataframe(raw[available], use_container_width=True)
