import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.setting import ITUNES_XML_PATH, ARTISTS_MASTER_PATH, PAST_DATA_PATH, USE_COLS
from utils.loader import load_itunes_df
from utils.aggregations import GROUP_MAP, filter_df, aggregate_metrics

st.set_page_config(page_title="Visualizations", layout="wide")
st.title("Visualizations")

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
# 1. Scatter: Play Count Mean vs Rating TWM (top, with unit selector)
# =====================================================================
st.subheader("Play Count Mean vs Rating TWM")

col_unit, col_color = st.columns(2)
group_keys = list(GROUP_MAP.keys())
scatter_unit = col_unit.selectbox("Aggregation unit", group_keys, index=group_keys.index("Album"), key="scatter_unit")

scatter_metrics = aggregate_metrics(df_filtered, scatter_unit)

if not scatter_metrics.empty and {"Play Count Mean", "Rating Time-Weighted Mean"}.issubset(scatter_metrics.columns):
    label_cols = [c for c in GROUP_MAP[scatter_unit] if c in scatter_metrics.columns]
    scatter_metrics["label"] = scatter_metrics[label_cols].astype(str).agg(" - ".join, axis=1)

    color_options = ["None"] + [c for c in ["Genre", "Sub Genre 1", "Sub Genre 2", "Country"] if c in scatter_metrics.columns]
    color_by = col_color.selectbox("Color by", color_options, index=0, key="scatter_color")

    scatter = alt.Chart(scatter_metrics).mark_circle(size=60).encode(
        x=alt.X("Play Count Mean:Q"),
        y=alt.Y("Rating Time-Weighted Mean:Q"),
        tooltip=[alt.Tooltip("label:N", title=scatter_unit),
                 alt.Tooltip("Play Count Mean:Q", format=".1f"),
                 alt.Tooltip("Rating Time-Weighted Mean:Q", format=".2f")],
    )
    if color_by != "None":
        scatter = scatter.encode(color=alt.Color(f"{color_by}:N"))
    st.altair_chart(scatter.interactive(), use_container_width=True)
else:
    st.info("Not enough data for the scatter plot.")

# =====================================================================
# 2. Rating TWM Distribution by Genre (Box Plot)
# =====================================================================
st.subheader("Rating TWM Distribution by Genre")

album_metrics = aggregate_metrics(df_filtered, "Album")
if not album_metrics.empty and "Rating Time-Weighted Mean" in album_metrics.columns:
    box_dimension = st.radio("Group by", ["Genre", "Sub Genre 1"], horizontal=True, key="box_dim")
    if box_dimension in album_metrics.columns:
        box_data = album_metrics.dropna(subset=["Rating Time-Weighted Mean", box_dimension])
        box = alt.Chart(box_data).mark_boxplot(extent="min-max").encode(
            x=alt.X("Rating Time-Weighted Mean:Q", scale=alt.Scale(domain=[0, 5])),
            y=alt.Y(f"{box_dimension}:N", sort="-x"),
        ).properties(height=max(box_data[box_dimension].nunique() * 30, 300))
        st.altair_chart(box, use_container_width=True)
else:
    st.info("Not enough data for box plot.")

# =====================================================================
# 3. Rating TWM Over Time (by Year)
# =====================================================================
st.subheader("Rating TWM Over Time")

year_metrics = aggregate_metrics(df_filtered, "Year")
if not year_metrics.empty and "Rating Time-Weighted Mean" in year_metrics.columns and "Year" in year_metrics.columns:
    year_metrics["Year"] = pd.to_numeric(year_metrics["Year"], errors="coerce")
    year_data = year_metrics.dropna(subset=["Year", "Rating Time-Weighted Mean"]).sort_values("Year")
    year_data = year_data[year_data["Year"] > 0]

    line = alt.Chart(year_data).mark_line(point=True).encode(
        x=alt.X("Year:O", title="Release Year"),
        y=alt.Y("Rating Time-Weighted Mean:Q", scale=alt.Scale(domain=[0, 5])),
        tooltip=["Year", alt.Tooltip("Rating Time-Weighted Mean:Q", format=".2f"), "Track Count"],
    ).properties(height=350)

    bar = alt.Chart(year_data).mark_bar(opacity=0.2).encode(
        x=alt.X("Year:O"),
        y=alt.Y("Track Count:Q", title="Track Count"),
    )

    st.altair_chart(alt.layer(bar, line).resolve_scale(y="independent"), use_container_width=True)
else:
    st.info("Year data not available.")
