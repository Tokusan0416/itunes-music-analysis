from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

ITUNES_XML_PATH = DATA_DIR / "ライブラリ.xml"
ARTISTS_MASTER_PATH = DATA_DIR / "artists_master.csv"
PAST_DATA_PATH = DATA_DIR / "past_itunes.csv"

USE_COLS = [
    "Track ID", "Name", "Artist", "Album", "Genre",
    "Total Time", "Disc Number", "Disc Count",
    "Track Number", "Track Count", "Year",
    "Date Modified", "Date Added", "Composer",
    "Play Count", "Play Date UTC", "Rating",
    "Sort Name", "Sort Album", "Sort Artist", "Sort Composer",
    "Artist ID", "Sub Genre 1", "Sub Genre 2", "Country",
    "Recording Date",
]
