import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config.setting import ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS, DATA_DIR
from utils.loader import load_itunes_df
from utils.aggregations import aggregate_metrics
from utils.snapshot import should_snapshot, save_snapshot

st.set_page_config(page_title="iTunes Music Explorer", layout="wide")
st.title("iTunes Music Explorer")

# --- Auto snapshot on startup ---
SNAPSHOT_DIR = DATA_DIR / "snapshots"
if should_snapshot(ITUNES_XML_PATH, SNAPSHOT_DIR):
    saved = save_snapshot(ITUNES_XML_PATH, SNAPSHOT_DIR)
    st.toast(f"New snapshot saved: {saved.name}")

df = load_itunes_df(ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS)

# --- Ensure numeric columns ---
df["Play Count"] = pd.to_numeric(df.get("Play Count", pd.Series(dtype="float64")), errors="coerce").fillna(0)
df["Rating"] = pd.to_numeric(df.get("Rating", pd.Series(dtype="float64")), errors="coerce")
if "Total Time" in df.columns:
    df["Total Time"] = pd.to_numeric(df["Total Time"], errors="coerce").fillna(0)

tracks = df.drop_duplicates(subset=["Artist", "Album", "Name"]) if {"Artist", "Album", "Name"}.issubset(df.columns) else df

# =====================================================================
# 1. Basic KPIs
# =====================================================================
st.subheader("Library Overview")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Tracks", f"{len(tracks):,}")
c2.metric("Albums", f"{tracks[['Artist', 'Album']].drop_duplicates().shape[0]:,}" if {"Artist", "Album"}.issubset(tracks.columns) else "—")
c3.metric("Artists", f"{tracks['Artist'].nunique():,}" if "Artist" in tracks.columns else "—")
c4.metric("Total Plays", f"{int(tracks['Play Count'].sum()):,}")

# =====================================================================
# 2. Rating KPIs
# =====================================================================
rated = tracks[tracks["Rating"].notna()]
unrated_count = len(tracks) - len(rated)
unrated_pct = unrated_count / len(tracks) * 100 if len(tracks) > 0 else 0

# Overall Rating TWM
total_time = rated["Total Time"].sum() if "Total Time" in rated.columns else 0
overall_twm = (rated["Rating"] * rated["Total Time"]).sum() / total_time if total_time > 0 else float("nan")

# Best album by Rating TWM
album_metrics = aggregate_metrics(rated, "Album")
best_album_label = "—"
if not album_metrics.empty and "Rating Time-Weighted Mean" in album_metrics.columns:
    best = album_metrics.loc[album_metrics["Rating Time-Weighted Mean"].idxmax()]
    best_album_label = f"{best['Artist']} - {best['Album']}"

r1, r2, r3 = st.columns(3)
r1.metric("Rating TWM (overall)", f"{overall_twm:.2f}" if pd.notna(overall_twm) else "—")
r2.metric("Unrated Tracks", f"{unrated_count:,} ({unrated_pct:.0f}%)")
r3.metric("Highest Rated Album", best_album_label)

# =====================================================================
# 3. Most Played
# =====================================================================
m1, m2, m3 = st.columns(3)

if "Artist" in tracks.columns:
    top_artist = tracks.groupby("Artist")["Play Count"].sum().idxmax()
    top_artist_plays = int(tracks.groupby("Artist")["Play Count"].sum().max())
    m1.metric("Most Played Artist", top_artist, f"{top_artist_plays:,} plays")

if {"Artist", "Album"}.issubset(tracks.columns):
    album_plays = tracks.groupby(["Artist", "Album"])["Play Count"].sum()
    top_album_idx = album_plays.idxmax()
    m2.metric("Most Played Album", f"{top_album_idx[0]} - {top_album_idx[1]}", f"{int(album_plays.max()):,} plays")

if "Name" in tracks.columns:
    top_track_idx = tracks["Play Count"].idxmax()
    top_track = tracks.loc[top_track_idx]
    m3.metric("Most Played Track", f"{top_track.get('Artist', '')} - {top_track['Name']}", f"{int(top_track['Play Count']):,} plays")

st.divider()

# =====================================================================
# 4. Genre Breakdown (donut chart)
# =====================================================================
if "Genre" in tracks.columns:
    st.subheader("Genre Breakdown")
    genre_counts = tracks.groupby("Genre").size().reset_index(name="Count").sort_values("Count", ascending=False)
    donut = alt.Chart(genre_counts).mark_arc(innerRadius=60).encode(
        theta=alt.Theta("Count:Q"),
        color=alt.Color("Genre:N", legend=alt.Legend(columns=2)),
        tooltip=["Genre", "Count"],
    ).properties(height=400)
    st.altair_chart(donut, use_container_width=True)

# =====================================================================
# 5. Rating Distribution (table)
# =====================================================================
st.subheader("Rating Distribution")

star_counts = {}
for star in range(1, 6):
    star_counts[star] = int(((rated["Rating"] >= star - 0.5) & (rated["Rating"] < star + 0.5)).sum())
# fix 5-star to include exactly 5.0
star_counts[5] = int((rated["Rating"] >= 4.5).sum())

total_rated = len(rated)
rows = []
for star in range(5, 0, -1):
    count = star_counts[star]
    pct = count / total_rated * 100 if total_rated > 0 else 0
    label = "\u2605" * star + "\u2606" * (5 - star)
    rows.append({"Rating": label, "Tracks": count, "Percentage": f"{pct:.1f}%"})

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
