import sys
from pathlib import Path

import altair as alt
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.setting import ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS
from utils.loader import load_itunes_df
from utils.aggregations import filter_df, aggregate_metrics
from utils.recommend import recommend_albums

st.set_page_config(page_title="Recommend", layout="wide")
st.title("Recommendations")

df = load_itunes_df(ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS)

# --- Sidebar: global filters only ---
st.sidebar.header("Filters")
rating_choice = st.sidebar.selectbox("Rating NULL filter", ["Exclude NULL Rating", "Include NULL Rating"])
exclude_null = rating_choice.startswith("Exclude")


def _unique_sorted(col: str) -> list:
    return sorted(df[col].dropna().unique().tolist()) if col in df.columns else []


filter_kwargs: dict = {}
for col, kwarg in {"Country": "countries", "Genre": "genres", "Sub Genre 1": "sub_genre1", "Sub Genre 2": "sub_genre2", "Year": "years"}.items():
    options = ["All"] + _unique_sorted(col)
    selected = st.sidebar.selectbox(f"Filter by {col}", options, index=0)
    filter_kwargs[kwarg] = None if selected == "All" else [selected]

df_filtered = filter_df(df, exclude_null_rating=exclude_null, **filter_kwargs)

# =====================================================================
# 1. Album Recommendations (scored)
# =====================================================================
st.subheader("Album Recommendations")
st.caption("Albums scored by recency, rating, and play frequency. High-rated albums you haven't listened to recently rank higher.")

st.write("**Weights**")
w_col1, w_col2, w_col3, w_col4 = st.columns([1, 1, 1, 1])
oldness_w = w_col1.slider("Oldness", 0.0, 1.0, 0.25, 0.01)
rating_w = w_col2.slider("Rating", 0.0, 1.0, 0.45, 0.01)
play_w = w_col3.slider("Play freq (inv)", 0.0, 1.0, 0.30, 0.01)
top_n = w_col4.number_input("Show top N", min_value=10, max_value=500, value=100, step=10)

total_w = oldness_w + rating_w + play_w
if abs(total_w - 1.0) > 0.01:
    st.warning(f"Weights sum to {total_w:.2f} (not 1.00). Scores may not be properly normalized.")

result = recommend_albums(
    df_filtered,
    oldness_weight=oldness_w,
    rating_weight=rating_w,
    play_weight=play_w,
    top_n=top_n,
)

if result.empty:
    st.info("No data available for recommendation.")
else:
    result["Recommendation Score"] = result["Recommendation Score"].round(3)
    result["Rating Time-Weighted Mean"] = result["Rating Time-Weighted Mean"].round(2)
    result["Play Count Mean"] = result["Play Count Mean"].round(2)
    st.dataframe(result, use_container_width=True)

# =====================================================================
# 2. Hidden Gems
# =====================================================================
st.divider()
st.subheader("Hidden Gems")
st.caption("High-rated albums you haven't listened to much yet.")

album_metrics = aggregate_metrics(df_filtered, "Album")
if not album_metrics.empty and {"Rating Time-Weighted Mean", "Play Count Mean"}.issubset(album_metrics.columns):
    album_metrics["label"] = album_metrics["Artist"].astype(str) + " - " + album_metrics["Album"].astype(str)
    gems = album_metrics.dropna(subset=["Rating Time-Weighted Mean", "Play Count Mean"]).copy()

    col1, col2 = st.columns(2)
    rating_threshold = col1.slider("Min Rating TWM", 0.0, 5.0, 3.5, 0.1, key="gem_rating")
    play_threshold = col2.slider("Max Play Count Mean", 0, int(gems["Play Count Mean"].max()) + 1, 20, key="gem_play")

    gems = gems[
        (gems["Rating Time-Weighted Mean"] >= rating_threshold)
        & (gems["Play Count Mean"] <= play_threshold)
    ].sort_values("Rating Time-Weighted Mean", ascending=False)

    if not gems.empty:
        scatter = alt.Chart(gems).mark_circle(size=80).encode(
            x=alt.X("Play Count Mean:Q", title="Play Count Mean (lower = less played)"),
            y=alt.Y("Rating Time-Weighted Mean:Q", scale=alt.Scale(domain=[max(rating_threshold - 0.5, 0), 5])),
            color=alt.Color("Genre:N") if "Genre" in gems.columns else alt.value("#FF6B6B"),
            tooltip=[
                alt.Tooltip("label:N", title="Album"),
                alt.Tooltip("Rating Time-Weighted Mean:Q", format=".2f"),
                alt.Tooltip("Play Count Mean:Q", format=".1f"),
            ],
        ).properties(height=400)
        st.altair_chart(scatter.interactive(), use_container_width=True)

        display_cols = ["label", "Rating Time-Weighted Mean", "Play Count Mean"]
        st.dataframe(gems[display_cols].round(2).head(30), use_container_width=True)
    else:
        st.info("No albums match the criteria. Try adjusting the thresholds.")
else:
    st.info("Not enough data for Hidden Gems.")
