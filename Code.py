import pandas as pd

files = {
    "substations": "substations.csv",
    "lines": "transmission_lines.csv",
}

for name, path in files.items():
    df = pd.read_csv(path)
    print(f"\n===== {name} =====")
    print("Rows, columns:", df.shape)
    print("\nColumns and types:")
    print(df.dtypes)
    print("\nMissing values per column:")
    print(df.isna().sum())
    print("\nFully duplicated rows:", df.duplicated().sum())
    if "ID" in df.columns:
        print("Duplicate IDs:", df["ID"].duplicated().sum())
    for col in ["TYPE", "STATUS"]:
        if col in df.columns:
            print(f"\nValues in {col}:")
            print(df[col].value_counts(dropna=False))
    print("\nFirst 3 rows:")
    print(df.head(3).T)