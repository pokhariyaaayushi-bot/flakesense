"""Build dataset.csv: source code of flaky and stable tests.

Usage:
    python build_dataset.py 30    # trial run on 30 projects
    python build_dataset.py       # all projects
"""
import ast
import sys
import time
import warnings
from functools import lru_cache
from urllib.parse import quote

import pandas as pd
import requests

warnings.filterwarnings("ignore", category=SyntaxWarning)

FLAKY = ["Flaky_sameOrder_withinIteration", "Flaky_randomOrder_withinIteration",
         "Order-dependent"]
KEYS = ["Project_Name", "Test_filename", "Test_classname", "Test_funcname"]
USE = KEYS + FLAKY + ["Flaky_Infrastructure", "Project_URL", "Project_Hash",
                      "Verdict_sameOrder", "Verdict_randomOrder"]


def select_tests(limit):
    df = pd.read_csv("TestsOverview.csv", usecols=USE, low_memory=False)
    for col in FLAKY + ["Flaky_Infrastructure"]:
        df[col] = df[col].astype(str).str.lower() == "true"
    df["Test_classname"] = df["Test_classname"].fillna("")
    df["label"] = df[FLAKY].any(axis=1).astype(int)
    stable = ((df["label"] == 0) & ~df["Flaky_Infrastructure"]
              & (df["Verdict_sameOrder"] == "Passed")
              & (df["Verdict_randomOrder"] == "Passed"))
    # One row per function, keeping the flaky one if parametrized cases differ
    df = df[(df["label"] == 1) | stable].sort_values("label", ascending=False)
    df = df.drop_duplicates(KEYS)

    projects = df.loc[df["label"] == 1, "Project_Name"].drop_duplicates()
    if limit:
        projects = projects.sample(min(limit, len(projects)), random_state=42)
    picked = []
    for _, group in df[df["Project_Name"].isin(projects)].groupby("Project_Name"):
        bad = group[group["label"] == 1]
        good = group[group["label"] == 0]
        picked += [bad, good.sample(min(len(good), 3 * len(bad)), random_state=42)]
    return pd.concat(picked)


@lru_cache(maxsize=2000)
def fetch(url):
    for _ in range(3):
        try:
            r = requests.get(url, timeout=30)
        except requests.RequestException:
            time.sleep(5)
            continue
        if r.status_code == 200:
            return r.text
        if r.status_code == 404:
            return None
        time.sleep(30)  # rate limit or server error
    return None


def find_function(source, classname, funcname):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    scope = tree.body
    if classname:
        name = classname.split(".")[-1]
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == name:
                scope = node.body
    for node in scope:
        if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == funcname):
            return ast.get_source_segment(source, node)
    return None


def main(limit):
    tests = select_tests(limit)
    print(f"Fetching code for {len(tests)} tests...")
    rows = []
    for i, t in enumerate(tests.itertuples(), 1):
        repo = t.Project_URL.rstrip("/").removesuffix(".git").split("github.com/")[-1]
        url = (f"https://raw.githubusercontent.com/{repo}/{t.Project_Hash}/"
               f"{quote(str(t.Test_filename))}")
        source = fetch(url)
        code = source and find_function(source, t.Test_classname,
                                        str(t.Test_funcname))
        if code:
            rows.append([t.Project_Name, t.Test_filename, t.Test_funcname,
                         code, t.label])
        if i % 100 == 0:
            print(f"{i}/{len(tests)} done, {len(rows)} found")

    out = pd.DataFrame(rows, columns=["project", "file", "test", "code", "label"])
    out.to_csv("dataset.csv", index=False)
    print("Saved dataset.csv")
    print(out["label"].value_counts())


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)