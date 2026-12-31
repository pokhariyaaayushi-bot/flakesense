import ast
import io
import re
import warnings
import zipfile
from contextlib import asynccontextmanager

import joblib
import requests
from fastapi import FastAPI, HTTPException

import db

warnings.filterwarnings("ignore", category=SyntaxWarning)


@asynccontextmanager
async def lifespan(app):
    db.init()
    yield


app = FastAPI(title="Flaky Test Detective", lifespan=lifespan)
model = joblib.load("model.joblib")


def tests_in(source):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return
    nodes = list(tree.body)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            nodes += node.body
    for node in nodes:
        if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name.startswith("test")):
            yield node.name, node.lineno, ast.get_source_segment(source, node)


@app.get("/scan")
def scan(repo: str, limit: int = 20, refresh: bool = False):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise HTTPException(400, "Use the form owner/name")
    repo = repo.lower()
    limit = max(1, min(limit, 100))
    saved = None if refresh else db.load(repo)
    if saved:
        return {"total": saved[0], "cached": True, "results": saved[1][:limit]}

    r = requests.get(f"https://api.github.com/repos/{repo}/zipball", timeout=60)
    if r.status_code != 200:
        raise HTTPException(502, f"GitHub returned {r.status_code}")

    found = []
    with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
        for path in archive.namelist():
            name = path.split("/")[-1]
            if not (name.endswith(".py") and
                    (name.startswith("test_") or name.endswith("_test.py"))):
                continue
            source = archive.read(path).decode("utf-8", errors="ignore")
            for test, line, code in tests_in(source):
                found.append({"file": path.split("/", 1)[1], "test": test,
                              "line": line, "code": code})
    if found:
        scores = model.predict_proba([t.pop("code") for t in found])[:, 1]
        for test, score in zip(found, scores):
            test["risk_score"] = round(float(score), 3)
        found.sort(key=lambda t: t["risk_score"], reverse=True)

    db.save(repo, len(found), found[:100])
    return {"total": len(found), "cached": False, "results": found[:limit]}