import sqlite3
from pathlib import Path


def get_project_root() -> Path:
	return Path(__file__).resolve().parents[1]


def run_queries(db_path: Path, sql_file: Path) -> None:
	if not db_path.exists():
		raise FileNotFoundError(f"Database not found at {db_path}. Run src/clean_and_load.py first.")
	if not sql_file.exists():
		raise FileNotFoundError(f"SQL file not found at {sql_file}")

	with sqlite3.connect(db_path) as conn:
		with sql_file.open("r", encoding="utf-8") as f:
			content = f.read()

		# Split on semicolons while preserving simple formatting
		statements = [s.strip() for s in content.split(";") if s.strip()]
		for i, stmt in enumerate(statements, start=1):
			print(f"\n-- Query {i} --")
			cur = conn.execute(stmt)
			rows = cur.fetchall()
			# Print header then rows (truncate wide columns)
			headers = [d[0] for d in cur.description] if cur.description else []
			if headers:
				print(" | ".join(headers))
			for row in rows:
				cells = [str(v) if v is not None else "" for v in row]
				print(" | ".join(cells))


def main() -> None:
	root = get_project_root()
	db_path = root / "data" / "financial_news.db"
	sql_file = root / "queries" / "example_queries.sql"
	run_queries(db_path, sql_file)


if __name__ == "__main__":
	main()

