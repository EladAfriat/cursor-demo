from pathlib import Path
import pandas as pd


def get_project_root() -> Path:
	return Path(__file__).resolve().parents[1]


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
	# Normalize columns
	df.columns = [c.strip() for c in df.columns]
	# Trim whitespace in object columns only (avoids applymap deprecation warnings)
	for col in df.columns:
		if pd.api.types.is_object_dtype(df[col]):
			df[col] = df[col].astype("string").str.strip()
	# Parse types
	df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
	for num_col in ["Index_Change_Percent", "Trading_Volume"]:
		if num_col in df.columns:
			df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
	# Fill simple missing values
	if "Sentiment" in df.columns:
		df["Sentiment"] = df["Sentiment"].fillna("Unknown")
	# Drop rows missing key fields
	df = df.dropna(subset=["Date", "Headline"])  # require date and headline
	# Deduplicate
	df = df.drop_duplicates(subset=["Date", "Headline"])
	# Format date to string for CSV output
	df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
	return df


def main() -> None:
	root = get_project_root()
	csv_path = root / "archive" / "financial_news_events.csv"
	if not csv_path.exists():
		raise FileNotFoundError(f"CSV not found at {csv_path}")

	print(f"Reading: {csv_path}")
	df = pd.read_csv(csv_path)
	df_clean = clean_dataframe(df)
	print(f"Rows after cleaning: {len(df_clean):,}")

	data_dir = root / "data"
	data_dir.mkdir(parents=True, exist_ok=True)
	clean_path = data_dir / "cleaned_financial_news_events.csv"
	df_clean.to_csv(clean_path, index=False)
	print(f"Wrote cleaned CSV: {clean_path}")


if __name__ == "__main__":
	main()
