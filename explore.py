import pandas as pd

FLAGS = ["Flaky_sameOrder_withinIteration", "Flaky_randomOrder_withinIteration",
         "Order-dependent", "Flaky_Infrastructure"]
COLUMNS = ["Project_Name", "Verdict_sameOrder", "Verdict_randomOrder"] + FLAGS

df = pd.read_csv("TestsOverview.csv", usecols=COLUMNS)
for flag in FLAGS:
    df[flag] = df[flag].astype(str).str.lower() == "true"

print("Total tests:", len(df))
print("Projects:", df["Project_Name"].nunique())
print("\nCount of each flaky type:")
print(df[FLAGS].sum())
print("\nVerdicts (same order):")
print(df["Verdict_sameOrder"].value_counts(dropna=False))
print("\nVerdicts (random order):")
print(df["Verdict_randomOrder"].value_counts(dropna=False))

flaky = df[FLAGS[:3]].any(axis=1)
print("\nFlaky, excluding infrastructure-only:", flaky.sum())
print("Projects containing them:", df.loc[flaky, "Project_Name"].nunique())