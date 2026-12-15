import plistlib
from pathlib import Path

import pandas as pd
import streamlit as st


@st.cache_data(show_spinner=False)
def load_itunes_df(
    xml_path: str | Path,
    artists_path: str | Path,
    past_path: str | Path,
    use_cols: list[str],
) -> pd.DataFrame:
    """Load iTunes XML and related CSVs, merge, clean, and return a single DataFrame."""
    with open(xml_path, "rb") as f:
        plist = plistlib.load(f)

    tracks = plist.get("Tracks", {})
    df = pd.DataFrame(tracks).T

    # Clean invisible unicode characters in Album names
    if "Album" in df.columns:
        df["Album"] = df["Album"].astype(str).str.replace("\u202c", "", regex=False)

    # Merge artist master (adds Sub Genre 1/2, Country)
    artists_df = pd.read_csv(artists_path, dtype=object)
    if {"Artist", "Genre"}.issubset(df.columns) & {"Artist", "Genre"}.issubset(artists_df.columns):
        df = pd.merge(df, artists_df, on=["Artist", "Genre"], how="left")

    # Merge past play counts
    past_df = pd.read_csv(past_path, dtype=object)
    if {"Name", "Artist", "Album"}.issubset(df.columns) & {"Name", "Artist", "Album"}.issubset(past_df.columns):
        df = pd.merge(df, past_df, on=["Name", "Artist", "Album"], how="left")

    # Fill missing counts
    df = df.fillna({"Play Count": 0, "Past Play Count": 0}).infer_objects(copy=False)

    # Combine current + past play counts
    df["Play Count"] = pd.to_numeric(df.get("Play Count", pd.Series(0)), errors="coerce").fillna(0)
    if "Past Play Count" in df.columns:
        df["Past Play Count"] = pd.to_numeric(df["Past Play Count"], errors="coerce").fillna(0)
        df["Play Count"] = df["Play Count"] + df["Past Play Count"]

    # Rating: convert 0-100 scale to 0-5
    if "Rating" in df.columns:
        df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce") / 20.0

    # Total Time: ensure numeric (milliseconds)
    if "Total Time" in df.columns:
        df["Total Time"] = pd.to_numeric(df["Total Time"], errors="coerce").fillna(0)

    # Select only requested columns (skip missing)
    cols = [c for c in use_cols if c in df.columns]
    return df[cols]
