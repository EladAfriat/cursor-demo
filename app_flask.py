from pathlib import Path
import io
import sqlite3

from flask import Flask, request, render_template_string
import pandas as pd

from src.lib.cleaning import clean_dataframe, get_project_root, ensure_data_dir, load_into_sqlite

app = Flask(__name__)

TEMPLATE = """
<!doctype html>
<title>CSV → Clean → SQLite (Flask)</title>
<h1>Upload CSV or use default</h1>
<form method="POST" enctype="multipart/form-data">
  <input type="file" name="file" accept=".csv">
  <label><input type="checkbox" name="use_default" value="1"> Use default CSV</label>
  <button type="submit">Upload</button>
</form>

{% if message %}<p><b>{{ message }}</b></p>{% endif %}

{% if preview %}
<h2>Preview</h2>
{{ preview|safe }}
<form method="POST" action="/clean">
  <input type="hidden" name="use_default" value="{{ use_default }}">
  <button type="submit">Clean & Save/Load</button>
</form>
{% endif %}

<hr/>
<h2>Run SQL</h2>
<form method="POST" action="/sql">
  <textarea name="query" rows="6" cols="80">SELECT COUNT(*) AS total_rows FROM financial_news_events;</textarea><br>
  <button type="submit">Run</button>
</form>
{% if sql_result %}
<h3>Result</h3>
{{ sql_result|safe }}
{% endif %}
"""

root = get_project_root()
data_dir = ensure_data_dir(root)
default_csv = root / "archive" / "financial_news_events.csv"
db_path = data_dir / "financial_news.db"

@app.route('/', methods=['GET', 'POST'])
def index():
	message = None
	preview_html = None
	use_default = False
	if request.method == 'POST':
		if request.form.get('use_default') == '1' and default_csv.exists():
			use_default = True
			df = pd.read_csv(default_csv)
			preview_html = df.head(20).to_html(index=False)
			message = f"Using default: {default_csv}"
		elif 'file' in request.files and request.files['file']:
			file = request.files['file']
			df = pd.read_csv(io.BytesIO(file.read()))
			preview_html = df.head(20).to_html(index=False)
			message = f"Uploaded: {file.filename}"

	return render_template_string(TEMPLATE, message=message, preview=preview_html, sql_result=None, use_default='1' if use_default else '')

@app.route('/clean', methods=['POST'])
def clean():
	use_default = request.form.get('use_default') == '1'
	if use_default and default_csv.exists():
		df_raw = pd.read_csv(default_csv)
	else:
		return render_template_string(TEMPLATE, message="Provide CSV on home page first.", preview=None, sql_result=None, use_default='')

	df_clean = clean_dataframe(df_raw)
	clean_csv = data_dir / "cleaned_financial_news_events.csv"
	df_clean.to_csv(clean_csv, index=False)
	load_into_sqlite(df_clean, db_path)
	msg = f"Cleaned rows: {len(df_clean):,}. Saved {clean_csv} and loaded to {db_path}."
	return render_template_string(TEMPLATE, message=msg, preview=df_clean.head(20).to_html(index=False), sql_result=None, use_default='1')

@app.route('/sql', methods=['POST'])
def sql():
	query = request.form.get('query', '')
	if not db_path.exists():
		return render_template_string(TEMPLATE, message="DB not found. Clean & load first.", preview=None, sql_result=None, use_default='')
	try:
		with sqlite3.connect(db_path) as conn:
			cur = conn.execute(query)
			rows = cur.fetchall()
			headers = [d[0] for d in cur.description] if cur.description else []
		df = pd.DataFrame(rows, columns=headers) if headers else pd.DataFrame()
		return render_template_string(TEMPLATE, message=None, preview=None, sql_result=df.to_html(index=False), use_default='')
	except Exception as e:
		return render_template_string(TEMPLATE, message=str(e), preview=None, sql_result=None, use_default='')


if __name__ == '__main__':
	app.run(host='127.0.0.1', port=8000, debug=True)

