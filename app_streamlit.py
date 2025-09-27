import io
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st

from src.lib.cleaning import clean_dataframe, get_project_root, ensure_data_dir, load_into_sqlite


st.set_page_config(page_title="CSV -> Clean -> SQLite", layout="wide")
st.title("CSV → Clean → SQLite")

root = get_project_root()
data_dir = ensure_data_dir(root)
default_csv = root / "archive" / "financial_news_events.csv"
db_path = data_dir / "financial_news.db"

# Initialize session state for SQL text
if "sql_query" not in st.session_state:
	st.session_state["sql_query"] = "SELECT COUNT(*) AS total_rows FROM financial_news_events;"

EXAMPLE_QUERIES = {
	"Count rows": "SELECT COUNT(*) AS total_rows FROM financial_news_events;",
	"High-impact events (latest 10)": (
		"SELECT Date, Headline, Sector, Impact_Level, Index_Change_Percent\n"
		"FROM financial_news_events\n"
		"WHERE Impact_Level = 'High'\n"
		"ORDER BY Date DESC\n"
		"LIMIT 10;"
	),
	"Avg index change by sector": (
		"SELECT Sector, ROUND(AVG(Index_Change_Percent), 3) AS avg_change\n"
		"FROM financial_news_events\n"
		"WHERE Index_Change_Percent IS NOT NULL\n"
		"GROUP BY Sector\n"
		"ORDER BY avg_change DESC\n"
		"LIMIT 15;"
	),
	"Top sources last 60 days": (
		"SELECT Source, COUNT(*) AS articles\n"
		"FROM financial_news_events\n"
		"WHERE Date >= date('now','-60 day')\n"
		"GROUP BY Source\n"
		"ORDER BY articles DESC\n"
		"LIMIT 10;"
	),
	"Worst daily moves by index": (
		"SELECT Date, Market_Index, MIN(Index_Change_Percent) AS worst_move\n"
		"FROM financial_news_events\n"
		"WHERE Index_Change_Percent IS NOT NULL\n"
		"GROUP BY Date, Market_Index\n"
		"ORDER BY worst_move ASC\n"
		"LIMIT 20;"
	),
	"Sentiment distribution": (
		"SELECT Sentiment, COUNT(*) AS cnt\n"
		"FROM financial_news_events\n"
		"GROUP BY Sentiment\n"
		"ORDER BY cnt DESC;"
	),
}


tab1, tab2, tab3 = st.tabs(["Upload & Preview", "Clean & Save/Load", "Run SQL"])

with tab1:
	st.header("Upload or Use Existing CSV")
	uploaded = st.file_uploader("Upload CSV", type=["csv"])
	use_default = st.checkbox("Use existing archive/financial_news_events.csv", value=default_csv.exists())

	df_preview = None
	if uploaded is not None:
		df_preview = pd.read_csv(uploaded)
		st.write("Preview:")
		st.dataframe(df_preview.head(20), width="stretch")
	elif use_default and default_csv.exists():
		df_preview = pd.read_csv(default_csv)
		st.write("Preview:")
		st.dataframe(df_preview.head(20), width="stretch")
	else:
		st.info("Upload a CSV or check 'Use existing' to preview.")

with tab2:
	st.header("Clean and Save / Load to SQLite")
	if uploaded is not None:
		st.caption("Using the uploaded CSV")
		csv_bytes = uploaded.getvalue()
		df_raw = pd.read_csv(io.BytesIO(csv_bytes))
	elif use_default and default_csv.exists():
		st.caption(f"Using {default_csv}")
		df_raw = pd.read_csv(default_csv)
	else:
		df_raw = None

	if df_raw is not None:
		if st.button("Clean Data"):
			df_clean = clean_dataframe(df_raw.copy())
			st.success(f"Rows after cleaning: {len(df_clean):,}")
			st.dataframe(df_clean.head(20), width="stretch")
			st.session_state["df_clean"] = df_clean

		if "df_clean" in st.session_state:
			col1, col2 = st.columns(2)
			with col1:
				if st.button("Save Cleaned CSV"):
					clean_csv = data_dir / "cleaned_financial_news_events.csv"
					st.session_state["df_clean"].to_csv(clean_csv, index=False)
					st.success(f"Saved: {clean_csv}")
			with col2:
				if st.button("Load into SQLite"):
					load_into_sqlite(st.session_state["df_clean"], db_path)
					st.success(f"Loaded into SQLite: {db_path}")
	else:
		st.info("Provide a CSV in the first tab.")

with tab3:
	st.header("Run SQL against SQLite DB")
	if not db_path.exists():
		st.warning("Database not found. Load data first in the previous tab.")
	else:
		with st.expander("Examples", expanded=False):
			chosen = st.selectbox("Insert an example query:", list(EXAMPLE_QUERIES.keys()))
			if st.button("Use selected example"):
				st.session_state["sql_query"] = EXAMPLE_QUERIES[chosen]

		query = st.text_area("SQL", value=st.session_state["sql_query"], height=180, key="sql_query")
		st.caption("Preview (syntax highlighted):")
		st.code(st.session_state["sql_query"], language="sql")
		if st.button("Run Query"):
			with sqlite3.connect(db_path) as conn:
				try:
					cur = conn.execute(st.session_state["sql_query"]) 
					rows = cur.fetchall()
					headers = [d[0] for d in cur.description] if cur.description else []
					if headers:
						st.dataframe(pd.DataFrame(rows, columns=headers), width="stretch")
					else:
						st.write("Query executed.")
				except Exception as e:
					st.error(str(e))
