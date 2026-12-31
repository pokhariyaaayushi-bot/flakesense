"""Find CI jobs that failed, then passed on a rerun of the same commit.

Usage:
    pip install requests
    export GITHUB_TOKEN=your_token
    python find_flaky.py owner/repo
"""
import csv
import os
import sys

import requests

API = "https://api.github.com"
session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
    "Accept": "application/vnd.github+json",
})


def get(url, **params):
    response = session.get(url, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def jobs_for(repo, run_id, attempt):
    url = f"{API}/repos/{repo}/actions/runs/{run_id}/attempts/{attempt}/jobs"
    return get(url, per_page=100)["jobs"]


def main(repo, pages=10):
    rows, scanned = [], 0
    for page in range(1, pages + 1):
        runs = get(f"{API}/repos/{repo}/actions/runs",
                   status="success", per_page=100, page=page)["workflow_runs"]
        if not runs:
            break
        scanned += len(runs)
        for run in runs:
            if run["run_attempt"] < 2:
                continue  # never rerun
            last = run["run_attempt"]
            passed = {j["name"] for j in jobs_for(repo, run["id"], last)
                      if j["conclusion"] == "success"}
            seen = set()
            for attempt in range(1, last):
                for job in jobs_for(repo, run["id"], attempt):
                    name = job["name"]
                    if (job["conclusion"] == "failure"
                            and name in passed and name not in seen):
                        seen.add(name)
                        rows.append([run["id"], run["head_sha"], name,
                                     job["id"], job["html_url"]])

    output = repo.replace("/", "_") + "_flaky.csv"
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["run_id", "commit", "job_name", "job_id", "url"])
        writer.writerows(rows)
    print(f"Scanned {scanned} successful runs, found {len(rows)} "
          f"likely flaky job failures. Saved to {output}")


if __name__ == "__main__":
    main(sys.argv[1])