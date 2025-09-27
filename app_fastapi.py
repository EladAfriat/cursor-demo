from pathlib import Path
import io
import sqlite3
from typing import Optional

import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse

from src.lib.cleaning import clean_dataframe, get_project_root, ensure_data_dir, load_into_sqlite

app = FastAPI(title="CSV → Clean → SQLite (FastAPI)")

root = get_project_root()
data_dir = ensure_data_dir(root)
default_csv = root / "archive" / "financial_news_events.csv"
db_path = data_dir / "financial_news.db"


@app.get("/", response_class=HTMLResponse)
def home():
	return """
	<h1>CSV → Clean → SQLite (FastAPI)</h1>
	<p>Use <code>/docs</code> for interactive API.</p>
	<ul>
		<li>POST /upload_csv</li>
		<li>POST /use_default_csv</li>
		<li>POST /run_sql</li>
	</ul>
	"""


@app.post("/upload_csv")
async def upload_csv(file: UploadFile = File(...)):
	content = await file.read()
	df = pd.read_csv(io.BytesIO(content))
	df_clean = clean_dataframe(df)
	clean_csv = data_dir / "cleaned_financial_news_events.csv"
	df_clean.to_csv(clean_csv, index=False)
	load_into_sqlite(df_clean, db_path)
	return {"rows": int(len(df_clean)), "clean_csv": str(clean_csv), "db_path": str(db_path)}


@app.post("/use_default_csv")
def use_default_csv():
	if not default_csv.exists():
		raise HTTPException(status_code=404, detail="Default CSV not found")
	df = pd.read_csv(default_csv)
	df_clean = clean_dataframe(df)
	clean_csv = data_dir / "cleaned_financial_news_events.csv"
	df_clean.to_csv(clean_csv, index=False)
	load_into_sqlite(df_clean, db_path)
	return {"rows": int(len(df_clean)), "clean_csv": str(clean_csv), "db_path": str(db_path)}


@app.post("/run_sql")
def run_sql(query: str = Query(..., description="SQL to execute")):
	if not db_path.exists():
		raise HTTPException(status_code=404, detail="DB not found")
	try:
		with sqlite3.connect(db_path) as conn:
			cur = conn.execute(query)
			rows = cur.fetchall()
			headers = [d[0] for d in cur.description] if cur.description else []
		return JSONResponse({"columns": headers, "rows": rows})
	except Exception as e:
		raise HTTPException(status_code=400, detail=str(e))


if __name__ == "__main__":
	import uvicorn
	uvicorn.run(app, host="127.0.0.1", port=8001, reload=True)

