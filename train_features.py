import re

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, cross_val_predict

PATTERNS = {
    "sleep": r"sleep\(", "random": r"random|shuffle|uuid",
    "time": r"datetime|time\.time|\.now\(|today\(",
    "network": r"http|requests\.|socket|url",
    "concurrency": r"thread|async|await|process|concurrent",
    "files": r"open\(|tmp|path|file", "database": r"db|sql|session|query",
    "global_state": r"global |environ|settings|config|cache",
    "mock": r"mock|patch|monkeypatch", "float_compare": r"==\s*\d+\.\d+",
    "unordered": r"set\(|\.keys\(|\.values\(|listdir|glob",
}

df = pd.read_csv("dataset.csv").dropna(subset=["code"])
df = df.drop_duplicates(subset=["code"])
code = df["code"].str.lower()

X = pd.DataFrame({name: code.str.count(p) for name, p in PATTERNS.items()})
X["lines"] = code.str.count("\n")
X["asserts"] = code.str.count("assert")
X["arguments"] = code.str.extract(r"def \w+\(([^)]*)\)")[0].str.count(r"\w+")
X = X.fillna(0)

model = RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                               class_weight="balanced", random_state=42)
probs = cross_val_predict(model, X, df["label"], groups=df["project"],
                          cv=GroupKFold(5), method="predict_proba")[:, 1]
print(f"Average precision: {average_precision_score(df['label'], probs):.3f} "
      "(TF-IDF baseline: 0.447)")

model.fit(X, df["label"])
print(pd.Series(model.feature_importances_, X.columns)
      .sort_values(ascending=False).round(3))