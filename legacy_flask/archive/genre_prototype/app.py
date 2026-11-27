from flask import Flask, render_template, request
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)

# Load and process dataset
DATASET_PATH = Path(__file__).resolve().parents[2] / 'data' / 'Netflix dataset.csv'
df = pd.read_csv(DATASET_PATH, encoding='ISO-8859-1')
for col in df.columns:
    if df[col].dtype == 'object':
        df[col].fillna("Not Available", inplace=True)

genre_col = next((col for col in df.columns if col.lower() == "genre"), None)
if genre_col is None:
    raise ValueError("Genre column not found in the dataset.")
df['Genre_clean'] = df[genre_col].str.lower()

vectorizer = TfidfVectorizer(stop_words='english')
tfidf_matrix = vectorizer.fit_transform(df['Genre_clean'])
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

def get_index_from_title(title):
    matches = df[df['Title'].str.lower() == title.lower()]
    return matches.index[0] if not matches.empty else None

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    similar = []
    if request.method == "POST":
        action = request.form.get("action")
        query = request.form.get("query")

        if action == "title":
            idx = get_index_from_title(query)
            if idx is not None:
                result = df.iloc[idx].to_dict()
            else:
                result = "Title not found."

        elif action == "director":
            matches = df[df['Director'].str.lower() == query.lower()]
            result = matches.to_dict(orient="records") if not matches.empty else "No director found."

        elif action == "genre":
            matches = df[df[genre_col].str.lower().str.contains(query.lower())]
            result = matches.to_dict(orient="records") if not matches.empty else "No genre match found."

        elif action == "similar":
            idx = get_index_from_title(query)
            if idx is not None:
                scores = list(enumerate(cosine_sim[idx]))
                scores = sorted(scores, key=lambda x: x[1], reverse=True)[1:6]
                similar = [(df.iloc[i]['Title'], df.iloc[i]['Series or Movie'], df.iloc[i][genre_col]) for i, _ in scores]
            else:
                result = "Title not found for similarity."

    return render_template("index.html", result=result, similar=similar)

if __name__ == "__main__":
    app.run(debug=False)
