import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.setting import ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS
from utils.loader import load_itunes_df

st.set_page_config(page_title="Artist Profile", layout="wide")
st.title("Artist Profile")

df = load_itunes_df(ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS)

# Ensure types
df["Play Count"] = pd.to_numeric(df.get("Play Count", pd.Series(dtype="float64")), errors="coerce").fillna(0)
df["Rating"] = pd.to_numeric(df.get("Rating", pd.Series(dtype="float64")), errors="coerce")
if "Total Time" in df.columns:
    df["Total Time"] = pd.to_numeric(df["Total Time"], errors="coerce").fillna(0)
if "Year" in df.columns:
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")

# --- Sidebar filter ---
st.sidebar.header("Filters")
rating_choice = st.sidebar.selectbox("Rating NULL filter", ["Exclude NULL Rating", "Include NULL Rating"])
if rating_choice.startswith("Exclude") and "Rating" in df.columns:
    df = df[df["Rating"].notna()]

# --- Artist selector ---
artist_list = sorted(df["Artist"].dropna().unique().tolist()) if "Artist" in df.columns else []
selected = st.selectbox("Select an artist", artist_list)

if not selected:
    st.stop()

artist_df = df[df["Artist"] == selected].copy()
tracks = artist_df.drop_duplicates(subset=["Artist", "Album", "Name"]) if {"Artist", "Album", "Name"}.issubset(artist_df.columns) else artist_df

# =====================================================================
# 1. KPIs
# =====================================================================
n_albums = tracks[["Artist", "Album"]].drop_duplicates().shape[0] if "Album" in tracks.columns else 0
n_tracks = len(tracks)
total_plays = int(tracks["Play Count"].sum())
rated = tracks[tracks["Rating"].notna()]
total_time = rated["Total Time"].sum() if "Total Time" in rated.columns else 0
overall_twm = (rated["Rating"] * rated["Total Time"]).sum() / total_time if total_time > 0 else float("nan")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Albums", n_albums)
c2.metric("Tracks", n_tracks)
c3.metric("Total Plays", f"{total_plays:,}")
c4.metric("Rating TWM", f"{overall_twm:.2f}" if pd.notna(overall_twm) else "—")

# Artist info (genre, country etc.)
info_cols = ["Genre", "Sub Genre 1", "Sub Genre 2", "Country"]
info_vals = {c: tracks[c].dropna().mode().iloc[0] for c in info_cols if c in tracks.columns and not tracks[c].dropna().empty}
if info_vals:
    st.caption(" / ".join(f"**{k}**: {v}" for k, v in info_vals.items()), unsafe_allow_html=True)

st.divider()

# =====================================================================
# 2. Album list with metrics
# =====================================================================
st.subheader("Albums")

if "Album" in tracks.columns:
    album_rows = []
    for album, g in tracks.groupby("Album"):
        t_time = g["Total Time"].sum() if "Total Time" in g.columns else 0
        g_rated = g[g["Rating"].notna()]
        rt = g_rated["Total Time"].sum() if "Total Time" in g_rated.columns else 0
        twm = (g_rated["Rating"] * g_rated["Total Time"]).sum() / rt if rt > 0 else float("nan")
        year = int(g["Year"].dropna().mode().iloc[0]) if "Year" in g.columns and not g["Year"].dropna().empty else None

        album_rows.append({
            "Year": year,
            "Album": album,
            "Tracks": len(g),
            "Rating TWM": round(twm, 2) if pd.notna(twm) else None,
            "Play Count Total": int(g["Play Count"].sum()),
            "Play Count Mean": round(g["Play Count"].mean(), 1),
        })

    album_table = pd.DataFrame(album_rows)
    if not album_table.empty:
        album_table = album_table.sort_values("Year", ascending=True, na_position="last")
        st.dataframe(album_table, use_container_width=True, hide_index=True)

# =====================================================================
# 3. Rating TWM by Album (bar chart)
# =====================================================================
st.subheader("Rating TWM by Album")

if not album_table.empty and album_table["Rating TWM"].notna().any():
    chart_data = album_table.dropna(subset=["Rating TWM"]).copy()
    chart_data["label"] = chart_data["Year"].fillna(0).astype(int).astype(str).replace("0", "?") + " - " + chart_data["Album"]
    year_order = chart_data.sort_values("Year", ascending=True, na_position="last")["label"].tolist()
    chart = alt.Chart(chart_data).mark_bar().encode(
        x=alt.X("Rating TWM:Q", scale=alt.Scale(domain=[0, 5])),
        y=alt.Y("label:N", sort=year_order, title="Album"),
        color=alt.Color("Rating TWM:Q", scale=alt.Scale(scheme="redyellowgreen", domain=[0, 5]), legend=None),
        tooltip=["Album", "Year", alt.Tooltip("Rating TWM:Q", format=".2f"), "Play Count Total"],
    ).properties(height=max(len(chart_data) * 25, 200))
    st.altair_chart(chart, use_container_width=True)

# =====================================================================
# 4. Play Count by Album (bar chart)
# =====================================================================
st.subheader("Play Count by Album")

if not album_table.empty:
    play_data = album_table.copy()
    play_data["label"] = play_data["Year"].fillna(0).astype(int).astype(str).replace("0", "?") + " - " + play_data["Album"]
    year_order = play_data.sort_values("Year", ascending=True, na_position="last")["label"].tolist()
    chart = alt.Chart(play_data).mark_bar().encode(
        x=alt.X("Play Count Total:Q"),
        y=alt.Y("label:N", sort=year_order, title="Album"),
        tooltip=["Album", "Year", "Play Count Total", "Play Count Mean"],
    ).properties(height=max(len(play_data) * 25, 200))
    st.altair_chart(chart, use_container_width=True)

# =====================================================================
# 5. Track listing
# =====================================================================
st.subheader("All Tracks")

display_cols = ["Year", "Album", "Name", "Play Count", "Rating", "Play Date UTC",
                "Track Number", "Disc Number"]
available = [c for c in display_cols if c in tracks.columns]
track_display = tracks[available].copy()

for c in ["Track Number", "Disc Number", "Play Count"]:
    if c in track_display.columns:
        track_display[c] = pd.to_numeric(track_display[c], errors="coerce")
if "Play Count" in track_display.columns:
    track_display["Play Count"] = track_display["Play Count"].fillna(0).astype(int)

if "Rating" in track_display.columns:
    track_display["Rating"] = pd.to_numeric(track_display["Rating"], errors="coerce").apply(
        lambda r: "" if pd.isna(r) else ("★" * int(round(r)) + "☆" * (5 - int(round(r))))
    )

sort_cols = [c for c in ["Year", "Album", "Disc Number", "Track Number"] if c in track_display.columns]
if sort_cols:
    track_display = track_display.sort_values(sort_cols, na_position="last")

st.dataframe(track_display, use_container_width=True, hide_index=True)
