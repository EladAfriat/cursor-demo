import sqlite3
from pathlib import Path
import pandas as pd


def get_project_root() -> Path:
	return Path(__file__).resolve().parents[1]


def load_csv(csv_path: Path) -> pd.DataFrame:
	df = pd.read_csv(csv_path)
	# Standardize headers
	df.columns = [c.strip() for c in df.columns]
	# Trim whitespace in object columns only
	for col in df.columns:
		if pd.api.types.is_object_dtype(df[col]):
			df[col] = df[col].astype("string").str.strip()
	# Parse and clean types
	df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
	for num_col in ["Index_Change_Percent", "Trading_Volume"]:
		df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
	# Fill common text fields
	if "Sentiment" in df.columns:
		df["Sentiment"] = df["Sentiment"].fillna("Unknown")
	# Basic quality filters
	df = df.dropna(subset=["Date", "Headline"])  # require date and headline
	df = df.drop_duplicates(subset=["Date", "Headline"])
	# Format date strings for SQLite storage
	df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
	return df


def ensure_data_dir(root: Path) -> Path:
	data_dir = root / "data"
	data_dir.mkdir(parents=True, exist_ok=True)
	return data_dir


def write_cleaned_csv(df: pd.DataFrame, output_path: Path) -> None:
	df.to_csv(output_path, index=False)


def load_into_sqlite(df: pd.DataFrame, db_path: Path, table_name: str = "financial_news_events") -> None:
	with sqlite3.connect(db_path) as conn:
		# Create/replace table directly via pandas
		df.to_sql(table_name, conn, if_exists="replace", index=False)
		# Useful indexes for faster querying
		conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table_name}_date ON {table_name}(Date);")
		conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table_name}_sector ON {table_name}(Sector);")


def main() -> None:
	root = get_project_root()
	csv_path = root / "archive" / "financial_news_events.csv"
	if not csv_path.exists():
		raise FileNotFoundError(f"CSV not found at {csv_path}")

	print(f"Reading CSV: {csv_path}")
	df = load_csv(csv_path)
	print(f"Rows after cleaning: {len(df):,}")

	data_dir = ensure_data_dir(root)
	clean_csv_path = data_dir / "cleaned_financial_news_events.csv"
	write_cleaned_csv(df, clean_csv_path)
	print(f"Wrote cleaned CSV: {clean_csv_path}")

	db_path = data_dir / "financial_news.db"
	load_into_sqlite(df, db_path)
	print(f"Loaded into SQLite: {db_path}")


if __name__ == "__main__":
	main()

