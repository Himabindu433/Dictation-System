from flask import Flask, render_template, jsonify
import glob
import os

app = Flask(__name__)

def read_latest_transcript():
    """Return the text of the most recently modified transcript file found in
    the same directory as this app. Searches for both `my_dictation*.txt` and
    `transcript*.txt` patterns.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    patterns = ["my_dictation*.txt", "transcript*.txt"]
    files = []
    for p in patterns:
        files.extend(glob.glob(os.path.join(base_dir, p)))

    if not files:
        return "No transcript file found."

    latest = max(files, key=os.path.getmtime)

    with open(latest, "r", encoding="utf-8") as f:
        return f.read()


def get_latest_transcript_info():
    """Return a dict with keys: path, text, mtime for the latest transcript file.
    If none found, returns {'path': None, 'text': 'No transcript file found.', 'mtime': None}
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    patterns = ["my_dictation*.txt", "transcript*.txt"]
    files = []
    for p in patterns:
        files.extend(glob.glob(os.path.join(base_dir, p)))

    if not files:
        return {"path": None, "text": "No transcript file found.", "mtime": None}

    latest = max(files, key=os.path.getmtime)
    mtime = os.path.getmtime(latest)
    with open(latest, "r", encoding="utf-8") as f:
        text = f.read()

    return {"path": latest, "text": text, "mtime": mtime}

@app.route("/")
def index():
    info = get_latest_transcript_info()
    # Derive a friendly filename and human-readable mtime if available
    filename = os.path.basename(info["path"]) if info.get("path") else None
    mtime = None
    if info.get("mtime"):
        import datetime as _dt
        mtime = _dt.datetime.fromtimestamp(info["mtime"]).strftime("%Y-%m-%d %H:%M:%S")
    return render_template("index.html", text=info.get("text"), filename=filename, mtime=mtime)

@app.route("/api/transcript")
def api_transcript():
    info = get_latest_transcript_info()
    filename = os.path.basename(info["path"]) if info.get("path") else None
    return jsonify({"transcript": info.get("text"), "filename": filename, "mtime": info.get("mtime")})

if __name__ == "__main__":
    app.run(debug=True, port=5000, host="0.0.0.0")
