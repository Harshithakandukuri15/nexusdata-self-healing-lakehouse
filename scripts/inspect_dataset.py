import pandas as pd
from pathlib import Path

file_path = Path("data/raw/online_retail_II.xlsx")

print("=" * 60)
print("NEXUSDATA - DATASET INSPECTION")
print("=" * 60)

if not file_path.exists():
    raise FileNotFoundError(f"Dataset not found: {file_path}")

print("\nDataset:", file_path)
print("File size (MB):", round(file_path.stat().st_size / 1024**2, 2))

with pd.ExcelFile(file_path, engine="openpyxl") as workbook:

    print("\nAvailable Excel sheets:")
    for sheet in workbook.sheet_names:
        print("-", sheet)

    for sheet in workbook.sheet_names:

        print("\n" + "=" * 60)
        print("SHEET:", sheet)
        print("=" * 60)

        df = pd.read_excel(workbook, sheet_name=sheet, nrows=1000)

        print("\nColumn names:")
        print(df.columns.tolist())

        print("\nSample dimensions:")
        print(df.shape)

        print("\nFirst 5 transactions:")
        print(df.head().to_string(index=False))

        print("\nData types:")
        print(df.dtypes)

        print("\nMissing values in sample:")
        print(df.isnull().sum())

print("\nSUCCESS: Dataset inspection completed.")
