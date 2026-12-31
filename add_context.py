import ast
import warnings
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

from build_dataset import fetch, quote

warnings.filterwarnings("ignore", category=SyntaxWarning)
SETUP = ("setup", "teardown")


def context(url):
    source = fetch(url)
    if not source:
        return ""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return ""
    nodes = list(tree.body)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            nodes += node.body
    parts = []
    for node in nodes:
        shared = isinstance(node, (ast.Import, ast.ImportFrom,
                                   ast.Assign, ast.AnnAssign))
        setup = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
            node.name.lower().startswith(SETUP)
            or any("fixture" in ast.unparse(d) for d in node.decorator_list))
        if shared or setup:
            parts.append(ast.get_source_segment(source, node) or "")
    return "\n".join(parts)[:20000]


def main():
    df = pd.read_csv("dataset.csv").dropna(subset=["code"])
    df = df.drop_duplicates(subset=["code"])
    info = pd.read_csv("TestsOverview.csv", usecols=[
        "Project_Name", "Test_filename", "Project_URL", "Project_Hash"])
    info = info.drop_duplicates(["Project_Name", "Test_filename"])
    df = df.merge(info, left_on=["project", "file"],
                  right_on=["Project_Name", "Test_filename"])

    repos = (df["Project_URL"].str.rstrip("/").str.removesuffix(".git")
             .str.split("github.com/").str[-1])
    df["url"] = ("https://raw.githubusercontent.com/" + repos + "/"
                 + df["Project_Hash"] + "/" + df["file"].map(quote))

    urls = df["url"].unique()
    print(f"Fetching {len(urls)} files...")
    with ThreadPoolExecutor(8) as pool:
        found = dict(zip(urls, pool.map(context, urls)))
    df["context"] = df["url"].map(found)
    df[["project", "file", "test", "code", "context", "label"]].to_csv(
        "dataset_context.csv", index=False)

    for name, text in [("function only", df["code"]),
                       ("with file context", df["code"] + "\n" + df["context"])]:
        model = make_pipeline(
            TfidfVectorizer(token_pattern=r"[A-Za-z_]{2,}", min_df=3,
                            max_features=30000, sublinear_tf=True),
            LogisticRegression(class_weight="balanced", max_iter=2000))
        probs = cross_val_predict(model, text.to_numpy(), df["label"], groups=df["project"],
                                  cv=GroupKFold(5), method="predict_proba")[:, 1]
        print(f"{name}: {average_precision_score(df['label'], probs):.3f}")


if __name__ == "__main__":
    main()