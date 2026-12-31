import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, classification_report
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

df = pd.read_csv("dataset.csv").dropna(subset=["code"])
df = df.drop_duplicates(subset=["code"])  # copied tests would inflate scores
y = df["label"]
print(f"{len(df)} unique tests, {y.mean():.1%} flaky")

model = make_pipeline(
    TfidfVectorizer(token_pattern=r"[A-Za-z_]{2,}", min_df=3,
                    max_features=20000, sublinear_tf=True),
    LogisticRegression(class_weight="balanced", max_iter=2000),
)

# Each project is entirely in training or entirely in testing
probs = cross_val_predict(model, df["code"].to_numpy(), y, groups=df["project"],
                          cv=GroupKFold(5), method="predict_proba")[:, 1]

print(classification_report(y, probs >= 0.5, target_names=["stable", "flaky"]))
print(f"Average precision: {average_precision_score(y, probs):.3f} "
      f"(random guessing: {y.mean():.3f})")

model.fit(df["code"], y)
joblib.dump(model, "model.joblib")

words = model[0].get_feature_names_out()
weights = model[1].coef_[0]
top = weights.argsort()[::-1][:20]
print("\nWords pointing to flaky:", ", ".join(words[i] for i in top))