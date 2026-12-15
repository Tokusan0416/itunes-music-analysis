# iTunes Music Explorer

A Streamlit app for analyzing your iTunes music library. Explore your collection through dashboards, filters, visualizations, and album recommendations.

## Features

- **Dashboard** — KPI cards (tracks, albums, artists, total plays), genre/country breakdowns, rating distribution
- **Explorer** — Filter by rating, country, genre, sub-genre, year. Aggregate by track, album, artist, etc. View raw track listing
- **Visualizations** — Scatter plot (play count vs rating), top artists/albums rankings, sub-genre distribution
- **Recommend** — Album recommendations scored by recency, rating, and play frequency with adjustable weights

## Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (package manager)

### Install

```bash
git clone https://github.com/Tokusan0416/itunes-music-analysis.git
cd itunes-music-analysis
uv sync
```

### Data

Place your data files in the `data/` directory:

| File | Description |
|---|---|
| `ライブラリ.xml` | iTunes library XML export (File > Library > Export Library) |
| `artists_master.csv` | Artist master data with sub-genres and country |
| `past_itunes.csv` | Historical play counts (Name, Artist, Album, Past Play Count) |

See `data/sample/` for file format examples.

### Run

```bash
uv run streamlit run src/app.py
```

## Project Structure

```
├── src/
│   ├── app.py                 # Streamlit entry point
│   ├── pages/
│   │   ├── 1_Dashboard.py     # Library overview
│   │   ├── 2_Explorer.py      # Filter & aggregate
│   │   ├── 3_Visualizations.py # Charts & plots
│   │   └── 4_Recommend.py     # Album recommendations
│   ├── config/
│   │   └── setting.py         # Paths & column config
│   └── utils/
│       ├── loader.py          # iTunes XML + CSV loading
│       ├── aggregations.py    # Filtering & aggregation logic
│       └── recommend.py       # Recommendation scoring
├── data/                      # Your data files (gitignored)
│   └── sample/                # Format examples
├── pyproject.toml
└── .gitignore
```
