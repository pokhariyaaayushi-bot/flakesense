# FlakeSense

Ranks the Python tests in a GitHub repository by how much they resemble known flaky tests, so you know which ones to check first.

![FlakeSense dashboard](screenshot.png)

**Stack:** React (Vite), FastAPI, scikit-learn, PostgreSQL

## How it works

1. The API downloads a public repository and extracts its test functions.
2. A TF-IDF and logistic regression model scores each function's source code.
3. The ranking is saved in PostgreSQL and shown in the dashboard.

## Results

Evaluated with 5-fold cross-validation, grouped by project, on 11,974 unique tests (34.1% flaky).

| Model | Average precision |
|---|---|
| Random guessing | 0.341 |
| Behaviour features + random forest | 0.406 |
| TF-IDF + logistic regression (used in the app) | 0.447 |
| TF-IDF with file context | 0.454 |

For the flaky class at a 0.5 threshold, the app's model has precision 0.46 and recall 0.38.

## Limitations

- The model is weak. Treat the output as a ranking, not a verdict.
- Scores are not probabilities.
- The evaluation data has far more flaky tests than real projects, so real precision would likely be much lower.
- Many flaky tests depend on test order, which one function's code often does not show.

## Run it locally

Requires Python, Node.js and Docker.

### 1. Build the model

Download `TestsOverview.csv` from the [dataset](https://zenodo.org/records/4450435) into the project folder, then:

```
pip install pandas requests scikit-learn joblib fastapi uvicorn "psycopg[binary]"
python build_dataset.py
python train.py
```

Downloading the test code takes a long time.

### 2. Start the database and API

```
docker run --name flaky-db -e POSTGRES_PASSWORD=devpass -p 5432:5432 -d postgres:17
python -m uvicorn app:app --reload
```

### 3. Start the dashboard

```
cd dashboard
npm install
npm run dev
```

Open http://localhost:5173.

## Data

Gruber et al., [An Empirical Study of Flaky Tests in Python](https://arxiv.org/abs/2101.09077).