from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parent

data_path = root / "data" / "synthea_sample_data_csv_nov2021" / "csv"
output_path = root / "data" / "cleaned"

output_path.mkdir(parents=True, exist_ok=True)

files = [
    "patients.csv",
    "encounters.csv",
    "conditions.csv",
    "medications.csv",
    "observations.csv",
    "allergies.csv",
    "procedures.csv",
    "careplans.csv"
]

patients = pd.read_csv(data_path / "patients.csv")
encounters = pd.read_csv(data_path / "encounters.csv")

patient_ids = set(patients["Id"].dropna())
encounter_ids = set(encounters["Id"].dropna())

summary = []

for file in files:

    df = pd.read_csv(data_path / file, low_memory=False)

    original_rows = len(df)
    duplicates = df.duplicated().sum()

    # Standardize clinical codes
    for column in ["CODE", "REASONCODE", "REACTION1", "REACTION2"]:
        if column in df.columns:
            df[column] = (
                df[column].astype("string")
                .str.replace(r"\.0$", "", regex=True)
            )

    # Validate and convert dates
    invalid_dates = 0

    for column in ["START", "STOP", "DATE", "BIRTHDATE", "DEATHDATE"]:
        if column in df.columns:
            original = df[column].copy()

            converted = pd.to_datetime(
                original,
                errors="coerce",
                format="mixed",
                utc=True
            )

            invalid_dates += (
                original.notna() & converted.isna()
            ).sum()

            df[column] = converted

    # Validate patient references
    invalid_patients = 0

    if "PATIENT" in df.columns:
        invalid_patients = (
            df["PATIENT"].notna()
            & ~df["PATIENT"].isin(patient_ids)
        ).sum()

    # Validate encounter references
    invalid_encounters = 0

    if "ENCOUNTER" in df.columns:
        invalid_encounters = (
            df["ENCOUNTER"].notna()
            & ~df["ENCOUNTER"].isin(encounter_ids)
        ).sum()

    # Validate chronological consistency
    invalid_periods = 0

    if "START" in df.columns and "STOP" in df.columns:
        invalid_periods = (df["STOP"] < df["START"]).sum()

    # Exclude unnecessary personal identifiers
    if file == "patients.csv":
        df = df.drop(
            columns=[
                "SSN", "DRIVERS", "PASSPORT",
                "FIRST", "LAST", "MAIDEN",
                "PREFIX", "SUFFIX", "ADDRESS",
                "LAT", "LON"
            ],
            errors="ignore"
        )

    # Save processed dataset
    df.to_csv(output_path / file, index=False)

    summary.append({
        "Dataset": file,
        "Original records": original_rows,
        "Processed records": len(df),
        "Duplicate rows": duplicates,
        "Invalid dates": invalid_dates,
        "Invalid patient references": invalid_patients,
        "Invalid encounter references": invalid_encounters,
        "Invalid date periods": invalid_periods
    })

    print(f"Processed: {file}")

report = pd.DataFrame(summary)

report.to_csv(
    output_path / "data_quality_report.csv",
    index=False
)

print("\nDATA QUALITY REPORT\n")
print(report.to_string(index=False))

print("\nTotal records:", report["Processed records"].sum())
print("\nData processing completed.")
print("Output folder:", output_path)
print("\nDUPLICATE OBSERVATIONS")

observations = pd.read_csv(
    output_path / "observations.csv",
    low_memory=False
)

duplicates = observations[
    observations.duplicated(keep=False)
]

print(duplicates.head(20).to_string(index=False))

print("\nINVALID MEDICATION DATE PERIODS")

medications = pd.read_csv(
    output_path / "medications.csv"
)

start = pd.to_datetime(
    medications["START"], format="mixed", utc=True
)

stop = pd.to_datetime(
    medications["STOP"], format="mixed", utc=True
)

invalid = medications[stop < start]

print(invalid[
    ["START", "STOP", "CODE", "DESCRIPTION"]
].to_string(index=False))
# Final cleaning of observations

observations_clean = observations.drop_duplicates()

observations_clean.to_csv(
    output_path / "observations.csv",
    index=False
)

# Preserve invalid medication records for auditing

invalid.to_csv(
    output_path / "excluded_medications.csv",
    index=False
)

medications_clean = medications.loc[~(stop < start)]

medications_clean.to_csv(
    output_path / "medications.csv",
    index=False
)

# Update final data quality report

report["Excluded records"] = 0

report.loc[
    report["Dataset"] == "observations.csv",
    "Excluded records"
] = len(observations) - len(observations_clean)

report.loc[
    report["Dataset"] == "medications.csv",
    "Excluded records"
] = len(invalid)

report["Processed records"] = (
    report["Original records"] - report["Excluded records"]
)

report.to_csv(
    output_path / "data_quality_report.csv",
    index=False
)

print("\nFINAL CLEANING RESULTS")
print("Duplicate observations removed:",
      len(observations) - len(observations_clean))

print("Invalid medication records excluded:", len(invalid))

print("Final observation records:", len(observations_clean))
print("Final medication records:", len(medications_clean))
print("Total cleaned records:", report["Processed records"].sum())

print("\nFinal data cleaning completed.")
additional_files = [
    "providers.csv",
    "organizations.csv",
    "claims.csv",
    "payers.csv",
    "immunizations.csv"
]

additional_summary = []

for file in additional_files:

    df = pd.read_csv(
        data_path / file,
        dtype="string"
    )

    original_rows = len(df)
    df = df.drop_duplicates()

    invalid_dates = 0

    for column in df.columns:
        if "DATE" in column:
            converted = pd.to_datetime(
                df[column],
                errors="coerce",
                format="mixed",
                utc=True
            )

            invalid_dates += (
                df[column].notna() & converted.isna()
            ).sum()

            df[column] = converted

    df.to_csv(output_path / file, index=False)

    additional_summary.append({
        "Dataset": file,
        "Original records": original_rows,
        "Processed records": len(df),
        "Invalid dates": invalid_dates
    })

additional_report = pd.DataFrame(additional_summary)

additional_report.to_csv(
    output_path / "additional_quality_report.csv",
    index=False
)

print("\nADDITIONAL DATA QUALITY REPORT")
print(additional_report.to_string(index=False))

print("\nTOTAL INTEGRATED RECORDS:",
      report["Processed records"].sum() +
      additional_report["Processed records"].sum())
print("\nCROSS-TABLE VALIDATION")

providers = pd.read_csv(output_path / "providers.csv")
organizations = pd.read_csv(output_path / "organizations.csv")
claims = pd.read_csv(output_path / "claims.csv")
payers = pd.read_csv(output_path / "payers.csv")
immunizations = pd.read_csv(output_path / "immunizations.csv")

checks = [
    ("Provider-Organization", providers, "ORGANIZATION", organizations, "Id"),
    ("Encounter-Provider", encounters, "PROVIDER", providers, "Id"),
    ("Encounter-Organization", encounters, "ORGANIZATION", organizations, "Id"),
    ("Encounter-Payer", encounters, "PAYER", payers, "Id"),
    ("Claim-Patient", claims, "PATIENTID", patients, "Id"),
    ("Claim-Provider", claims, "PROVIDERID", providers, "Id"),
    ("Immunization-Patient", immunizations, "PATIENT", patients, "Id"),
    ("Immunization-Encounter", immunizations, "ENCOUNTER", encounters, "Id")
]

for name, source, column, target, key in checks:
    invalid_count = (
        source[column].notna() &
        ~source[column].isin(target[key])
    ).sum()

    print(f"{name}: {invalid_count} invalid references")

print("\nRelationship validation completed.")