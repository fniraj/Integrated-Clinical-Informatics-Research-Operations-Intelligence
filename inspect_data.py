from pathlib import Path
import pandas as pd

data_path = Path(__file__).resolve().parent / "data" / "synthea_sample_data_csv_nov2021" / "csv"

files = [
    "providers.csv",
    "organizations.csv",
    "claims.csv",
    "payers.csv",
    "immunizations.csv"
]

for file in files:
    df = pd.read_csv(data_path / file, low_memory=False)

    print("\n" + "=" * 60)
    print("Dataset:", file)
    print("Total records:", len(df))
    print("Total columns:", len(df.columns))
    print("Duplicate rows:", df.duplicated().sum())

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nData types:")
    print(df.dtypes)