"""Free AI that suggests which department a complaint belongs to.

It learns from the labelled Kaggle complaints. No paid service is used.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from grouping import clean


def train(texts, categories):
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
        LogisticRegression(alpha=0.1, max_iter=2000, class_weight="balanced"),
    )
    return model.fit([clean(t) for t in texts], categories)


def ranked_departments(model, text):
    """Departments ordered from most to least likely."""
    scores = model.predict_proba([clean(text)])[0]
    return [str(model.classes_[i]) for i in scores.argsort()[::-1]]
