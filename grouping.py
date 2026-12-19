"""Groups complaints that describe the same problem in the same place.

How it works:
1. Find the place named in the complaint (from a fixed list).
2. Remove words that don't describe the problem (greetings, place, dates, amounts).
3. Turn the remaining text into numbers with TF-IDF and cluster similar texts
   within each department. Each cluster is an "issue".
4. Same issue + same place = one incident.
"""
import re

import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import TfidfVectorizer

PLACES = [
    "Napier Town", "Wright Town", "Madan Mahal", "Civil Lines", "Shastri Colony",
    "Gandhi Nagar", "Model Town", "Kotwali", "Adhartal", "Sector 7", "Ward 12",
    "Varanasi", "Patna", "Jabalpur", "Gwalior", "Raipur", "Nagpur", "Kanpur",
    "Indore", "Ranchi", "Bhopal", "Jaipur", "Lucknow",
]

# Same list as in sql/setup.sql. Used only in offline mode.
SAFETY_WORDS = [
    "accident",
    "दुर्घटना",
    "khatra",
    "khatar",
    "खतर",
    "danger",
    "unsafe",
    "blast",
    "shock",
    "emergency",
    "bimari",
    "बीमारी",
    "संक्रमण",
    "महामारी",
    "सीवर के पानी",
    "wire loose",
    "injur",
    "eve teasing",
    "snatching",
    "आतंक",
]

# Polite openings and endings that appear in every kind of complaint.
FILLER = [
    "respected sir", "dear officer", "namaste sir", "sir/madam", "महोदय",
    "please take urgent action", "kripya jald samadhan karein", "sadar naman",
    "bahut pareshaan hain hum log", "otherwise we will protest", "thank you",
    "कृपया जल्द कार्रवाई करें",
]

DURATION = re.compile(
    r"\b(\d+|a|one|two|three)\s*(din|days?|hafte|hafta|weeks?|mahine|mahina|months?)\b"
)

DEFAULT_THRESHOLD = 0.6


def find_place(text):
    lowered = text.lower()
    for place in PLACES:
        if place.lower() in lowered:
            return place
    return "Not mentioned"


def mentions_safety(text):
    lowered = text.lower()
    return any(word in lowered for word in SAFETY_WORDS)


def clean(text):
    text = text.lower()
    for phrase in FILLER + [p.lower() for p in PLACES]:
        text = text.replace(phrase, " ")
    text = DURATION.sub(" ", text)
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"[,.।!?/]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def group_complaints(df, threshold=DEFAULT_THRESHOLD):
    """Takes columns text and category. Adds place, issue and incident."""
    df = df.reset_index(drop=True).copy()
    df["place"] = df["text"].map(find_place)
    df["clean_text"] = df["text"].map(clean)
    df["issue"] = ""

    for category, rows in df.groupby("category"):
        if len(rows) == 1:
            labels = [0]
        else:
            vectors = TfidfVectorizer(
                analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
            ).fit_transform(rows["clean_text"])
            labels = AgglomerativeClustering(
                n_clusters=None,
                distance_threshold=threshold,
                metric="cosine",
                linkage="average",
            ).fit_predict(vectors.toarray())
        df.loc[rows.index, "issue"] = [f"{category} #{n + 1}" for n in labels]

    df["incident"] = df["issue"] + " @ " + df["place"]
    return df


def load_csv(path):
    return pd.read_csv(path, encoding="utf-8")
