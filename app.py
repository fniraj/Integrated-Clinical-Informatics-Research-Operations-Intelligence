from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, LongTable
)
from xml.sax.saxutils import escape

st.set_page_config(
    page_title="Clinical Informatics Intelligence Platform",
    page_icon="🏥",
    layout="wide"
)
def generate_pdf(title, summary, tables):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(
        "Integrated Clinical Informatics Platform",
        styles["Title"]
    ))

    story.append(Paragraph(
        escape(title), styles["Heading1"]
    ))

    story.append(Spacer(1, 12))

    for item in summary:
        story.append(Paragraph(
            escape(str(item)), styles["Normal"]
        ))
        story.append(Spacer(1, 5))

    for heading, dataframe in tables:

        story.append(Spacer(1, 15))
        story.append(Paragraph(
            escape(heading), styles["Heading2"]
        ))

        if dataframe.empty:
            story.append(Paragraph(
                "No records available.", styles["Normal"]
            ))
            continue

        rows = [
            [Paragraph(escape(str(c)), styles["Normal"])
             for c in dataframe.columns]
        ]

        for row in dataframe.fillna("").values:
            rows.append([
                Paragraph(escape(str(value)), styles["Normal"])
                for value in row
            ])

        table = LongTable(
            rows,
            repeatRows=1,
            colWidths=[doc.width / len(dataframe.columns)]
                      * len(dataframe.columns)
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.whitesmoke])
        ]))

        story.append(table)

    story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Synthea-generated sample clinical records. "
        "For research and demonstration only. "
        "Not clinically validated for patient care.",
        styles["Italic"]
    ))

    doc.build(story)

    buffer.seek(0)

    return buffer.getvalue()
data_path = Path(__file__).resolve().parent / "data" / "cleaned"

@st.cache_data
def load_data(filename):
    return pd.read_csv(data_path / filename, low_memory=False)

patients = load_data("patients.csv")
encounters = load_data("encounters.csv")
conditions = load_data("conditions.csv")
medications = load_data("medications.csv")
observations = load_data("observations.csv")
allergies = load_data("allergies.csv")
procedures = load_data("procedures.csv")
careplans = load_data("careplans.csv")
providers = load_data("providers.csv")
organizations = load_data("organizations.csv")
claims = load_data("claims.csv")
payers = load_data("payers.csv")
immunizations = load_data("immunizations.csv")

st.title("Integrated Clinical Informatics & Research Operations Intelligence Platform")

st.caption("Synthea-generated sample clinical records | Research and demonstration")


st.sidebar.title("Clinical Intelligence Platform")

module = st.sidebar.radio(
    "Select Module",
    [
        "Healthcare Intelligence Overview",
        "EMR Clinical Documentation Analytics",
        "Clinical Workflow Intelligence",
        "Clinical Trial Feasibility",
        "Clinical Decision Support",
        "Patient Safety & Medication Intelligence",
        "Healthcare Operations & Financial Analytics"
    ]
)
if module == "EMR Clinical Documentation Analytics":

    st.header("EMR Clinical Documentation Analytics")

    datasets = {
        "Patients": patients,
        "Encounters": encounters,
        "Conditions": conditions,
        "Medications": medications,
        "Observations": observations,
        "Allergies": allergies,
        "Procedures": procedures,
        "Care Plans": careplans
    }

    selected = st.selectbox("Select Clinical Dataset", list(datasets.keys()))
    df = datasets[selected]

    completeness = (1 - df.isnull().mean()) * 100

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Records", f"{len(df):,}")
    c2.metric("Field Completeness", f"{completeness.mean():.2f}%")
    c3.metric("Duplicate Records", int(df.duplicated().sum()))

    quality = pd.DataFrame({
        "Field": df.columns,
        "Missing Values": df.isnull().sum().values,
        "Completeness (%)": completeness.values.round(2)
    })

    fig = px.bar(
        quality,
        x="Field",
        y="Completeness (%)",
        color="Completeness (%)",
        color_continuous_scale="RdYlGn",
        range_y=[0, 100],
        title="Clinical Documentation Completeness"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Documentation Quality Report")
    st.dataframe(quality, width="stretch")

    st.caption(
        "Missing fields are not necessarily documentation errors. "
        "Some fields are optional or clinically inapplicable."
    )

    st.subheader("Clinical Records Preview")
    st.dataframe(df.head(100), width="stretch")

    st.stop()
if module == "Clinical Workflow Intelligence":

    st.header("Clinical Workflow Intelligence")

    workflow = encounters.copy()

    workflow["START"] = pd.to_datetime(
        workflow["START"], errors="coerce", utc=True
    )

    workflow["STOP"] = pd.to_datetime(
        workflow["STOP"], errors="coerce", utc=True
    )

    workflow["Duration_Hours"] = (
        workflow["STOP"] - workflow["START"]
    ).dt.total_seconds() / 3600

    encounter_types = ["All"] + sorted(
        workflow["ENCOUNTERCLASS"].dropna().unique().tolist()
    )

    selected_type = st.selectbox(
        "Select Encounter Type", encounter_types
    )

    if selected_type != "All":
        workflow = workflow[
            workflow["ENCOUNTERCLASS"] == selected_type
        ]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Encounters", f"{len(workflow):,}")
    c2.metric("Unique Patients", f"{workflow['PATIENT'].nunique():,}")
    c3.metric("Average Duration (Hours)",
              f"{workflow['Duration_Hours'].mean():.2f}")
    c4.metric("Active Providers",
              f"{workflow['PROVIDER'].nunique():,}")

    left, right = st.columns(2)

    with left:
        counts = workflow["ENCOUNTERCLASS"].value_counts().reset_index()
        counts.columns = ["Encounter Type", "Records"]

        fig = px.pie(
            counts,
            names="Encounter Type",
            values="Records",
            title="Encounter Type Distribution",
            hole=0.4
        )

        st.plotly_chart(fig, width="stretch")

    with right:
        duration = workflow.groupby(
            "ENCOUNTERCLASS"
        )["Duration_Hours"].mean().reset_index()

        fig = px.bar(
            duration,
            x="ENCOUNTERCLASS",
            y="Duration_Hours",
            title="Average Encounter Duration by Type",
            color="ENCOUNTERCLASS"
        )

        st.plotly_chart(fig, width="stretch")

    workflow["Year"] = workflow["START"].dt.year

    yearly = workflow.groupby("Year").size().reset_index(
        name="Encounters"
    )

    fig = px.line(
        yearly,
        x="Year",
        y="Encounters",
        markers=True,
        title="Annual Clinical Encounter Trends"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Provider Workload")

    workload = workflow.groupby("PROVIDER").size().reset_index(
        name="Encounters"
    )

    workload = workload.merge(
        providers[["Id", "NAME", "SPECIALITY"]],
        left_on="PROVIDER",
        right_on="Id",
        how="left"
    )

    workload = workload.sort_values(
        "Encounters", ascending=False
    )

    st.dataframe(
        workload[["NAME", "SPECIALITY", "Encounters"]],
        width="stretch"
    )

    st.caption(
        "Encounter duration represents recorded start-to-stop time, "
        "not patient waiting time or direct clinician contact time."
    )

    st.stop()
if module == "Clinical Trial Feasibility":

    st.header("Clinical Trial Feasibility")

    st.caption(
        "Preliminary patient cohort screening using "
        "configurable research eligibility criteria."
    )

    cohort = patients.copy()

    reference_date = pd.to_datetime(
        encounters["START"], errors="coerce", utc=True
    ).max()

    cohort["BIRTHDATE"] = pd.to_datetime(
        cohort["BIRTHDATE"], errors="coerce", utc=True
    )

    cohort["DEATHDATE"] = pd.to_datetime(
        cohort["DEATHDATE"], errors="coerce", utc=True
    )

    cohort["Age"] = (
        (reference_date - cohort["BIRTHDATE"]).dt.days // 365.25
    ).astype("Int64")

    st.subheader("Trial Eligibility Criteria")

    c1, c2 = st.columns(2)

    with c1:
        age_range = st.slider(
            "Eligible Age Range", 0, 120, (18, 75)
        )

    with c2:
        gender = st.selectbox(
            "Gender", ["All", "M", "F"]
        )

    disease_list = sorted(
        conditions["DESCRIPTION"].dropna().unique().tolist()
    )

    selected_disease = st.selectbox(
        "Target Clinical Condition",
        disease_list
    )

    exclude_deceased = st.checkbox(
        "Exclude patients deceased by reference date",
        value=True
    )

    disease_patients = conditions.loc[
        conditions["DESCRIPTION"] == selected_disease,
        "PATIENT"
    ].unique()

    disease_cohort = cohort[
        cohort["Id"].isin(disease_patients)
    ].copy()

    eligible = disease_cohort[
        disease_cohort["Age"].between(
            age_range[0], age_range[1]
        )
    ].copy()

    if gender != "All":
        eligible = eligible[
            eligible["GENDER"] == gender
        ]

    if exclude_deceased:
        eligible = eligible[
            eligible["DEATHDATE"].isna() |
            (eligible["DEATHDATE"] > reference_date)
        ]

    total = cohort["Id"].nunique()
    matched = disease_cohort["Id"].nunique()
    qualified = eligible["Id"].nunique()

    eligibility_rate = (
        qualified / matched * 100 if matched else 0
    )

    st.divider()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Patient Population", f"{total:,}")
    c2.metric("Condition-Matched Patients", f"{matched:,}")
    c3.metric("Potentially Eligible", f"{qualified:,}")
    c4.metric("Eligibility Rate", f"{eligibility_rate:.2f}%")

    funnel = pd.DataFrame({
        "Screening Stage": [
            "Total Population",
            "Condition Matched",
            "Potentially Eligible"
        ],
        "Patients": [total, matched, qualified]
    })

    fig = px.funnel(
        funnel,
        x="Patients",
        y="Screening Stage",
        title="Clinical Trial Recruitment Funnel"
    )

    st.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)

    with left:
        fig = px.histogram(
            eligible,
            x="Age",
            nbins=15,
            title="Eligible Patient Age Distribution"
        )

        st.plotly_chart(fig, width="stretch")

    with right:
        fig = px.pie(
            eligible,
            names="GENDER",
            title="Eligible Patient Gender Distribution",
            hole=0.4
        )

        st.plotly_chart(fig, width="stretch")

    st.subheader("Potential Recruitment Cohort")

    recruitment = eligible[
        ["Id", "Age", "GENDER", "RACE",
         "ETHNICITY", "CITY", "STATE"]
    ]

    st.dataframe(
        recruitment,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Potential Recruitment Cohort",
        recruitment.to_csv(index=False),
        file_name="trial_feasibility_cohort.csv",
        mime="text/csv"
    )
    st.download_button(
        "Download PDF Report",
        data=generate_pdf(
            "Clinical Trial Feasibility Report",
            [
                f"Target Condition: {selected_disease}",
                f"Eligible Age Range: {age_range}",
                f"Gender: {gender}",
                f"Reference Date: {reference_date.date()}",
                f"Exclude Deceased: {exclude_deceased}",
                f"Total Population: {total}",
                f"Condition-Matched Patients: {matched}",
                f"Potentially Eligible Patients: {qualified}",
                f"Eligibility Rate: {eligibility_rate:.2f}%",
                "Preliminary screening, not confirmed trial eligibility."
            ],
            [
                ("Potential Recruitment Cohort", recruitment)
            ]
        ),
        file_name="trial_feasibility_report.pdf",
        mime="application/pdf"
    )

    st.caption("Open the downloaded PDF and press Ctrl + P to print.")
    st.caption(
        f"Screening reference date: {reference_date.date()}. "
        "Results represent preliminary screening based on "
        "recorded condition history and selected demographic "
        "criteria, not confirmed clinical trial eligibility."
    )

    st.stop()
if module == "Clinical Decision Support":

    st.header("Clinical Decision Support")

    st.caption(
        "Patient-specific clinical review and rule-based screening."
    )

    patient_id = st.selectbox(
        "Select Patient ID",
        patients["Id"].unique()
    )

    patient = patients[
        patients["Id"] == patient_id
    ].iloc[0]

    patient_conditions = conditions[
        conditions["PATIENT"] == patient_id
    ].copy()

    patient_medications = medications[
        medications["PATIENT"] == patient_id
    ].copy()

    patient_observations = observations[
        observations["PATIENT"] == patient_id
    ].copy()

    patient_allergies = allergies[
        allergies["PATIENT"] == patient_id
    ].copy()

    patient_encounters = encounters[
        encounters["PATIENT"] == patient_id
    ].copy()

    reference_date = pd.to_datetime(
        encounters["START"], errors="coerce", utc=True
    ).max()

    birthdate = pd.to_datetime(
        patient["BIRTHDATE"], errors="coerce", utc=True
    )

    age = reference_date.year - birthdate.year - (
        (reference_date.month, reference_date.day)
        < (birthdate.month, birthdate.day)
    )

    st.subheader("Patient Clinical Profile")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Age at Reference Date", age)
    c2.metric("Gender", patient["GENDER"])
    c3.metric("Clinical Encounters", len(patient_encounters))
    c4.metric("Recorded Conditions", 
              patient_conditions["CODE"].nunique())

    c5, c6, c7 = st.columns(3)

    c5.metric("Medication Records", len(patient_medications))
    c6.metric("Allergy Records", len(patient_allergies))
    c7.metric("Clinical Observations", len(patient_observations))

    st.divider()

    st.subheader("Clinical History")

    st.dataframe(
        patient_conditions[
            ["START", "STOP", "DESCRIPTION"]
        ],
        width="stretch",
        hide_index=True
    )

    st.subheader("Medication History")

    st.dataframe(
        patient_medications[
            ["START", "STOP", "DESCRIPTION"]
        ],
        width="stretch",
        hide_index=True
    )

    st.subheader("Recorded Allergies")

    if patient_allergies.empty:
        st.info("No allergy records found. Allergy status is not confirmed.")
    else:
        st.dataframe(
            patient_allergies[
                ["DESCRIPTION", "TYPE", "CATEGORY"]
            ],
            width="stretch",
            hide_index=True
        )

    st.subheader("Latest Clinical Observations")

    patient_observations["DATE"] = pd.to_datetime(
        patient_observations["DATE"],
        errors="coerce",
        utc=True
    )

    latest = (
        patient_observations.dropna(subset=["DATE"])
        .sort_values("DATE", ascending=False)
        .drop_duplicates(subset=["CODE"])
    )

    st.dataframe(
        latest[
            ["DATE", "DESCRIPTION", "VALUE", "UNITS"]
        ],
        width="stretch",
        hide_index=True
    )

    st.subheader("Rule-Based Clinical Screening Alerts")

    alerts = []

    if pd.notna(patient["DEATHDATE"]):
        st.warning(
            "Death date recorded. Historical record review only."
        )

    if age >= 18 and pd.isna(patient["DEATHDATE"]):

        for _, record in latest.iterrows():

            code = str(record["CODE"])
            unit = str(record["UNITS"]).strip()

            value = pd.to_numeric(
                record["VALUE"], errors="coerce"
            )

            if pd.isna(value):
                continue

            if code == "8480-6" and unit == "mm[Hg]":
                if value >= 140:
                    alerts.append({
                        "Observation": "Systolic Blood Pressure",
                        "Value": value,
                        "Unit": unit,
                        "Review": "Elevated reading; clinical review"
                    })

            if code == "8462-4" and unit == "mm[Hg]":
                if value >= 90:
                    alerts.append({
                        "Observation": "Diastolic Blood Pressure",
                        "Value": value,
                        "Unit": unit,
                        "Review": "Elevated reading; clinical review"
                    })

            if code == "4548-4" and unit == "%":
                if value >= 6.5:
                    alerts.append({
                        "Observation": "HbA1c",
                        "Value": value,
                        "Unit": unit,
                        "Review": "Elevated HbA1c; clinical review"
                    })

            if code == "39156-5" and unit == "kg/m2":
                if value >= 30:
                    alerts.append({
                        "Observation": "Body Mass Index",
                        "Value": value,
                        "Unit": unit,
                        "Review": "Elevated BMI; clinical review"
                    })

    st.metric("Clinical Screening Alerts", len(alerts))

    if alerts:
        st.warning("Recorded observations flagged for clinical review.")

        st.dataframe(
            pd.DataFrame(alerts),
            width="stretch",
            hide_index=True
        )
    else:
        st.info(
            "No alerts generated by the implemented rules. "
            "This does not establish normal clinical status."
        )

    st.caption(
        "Screening rules use selected adult thresholds and matching "
        "LOINC codes and units. Historical measurements may not "
        "represent current clinical status. This prototype does not "
        "provide diagnoses or treatment recommendations."
    )
    st.download_button(
        "Download Patient Clinical PDF Report",
        data=generate_pdf(
            "Patient Clinical Decision Support Report",
            [
                f"Patient ID: {patient_id}",
                f"Age at Reference Date: {age}",
                f"Gender: {patient['GENDER']}",
                f"Reference Date: {reference_date.date()}",
                f"Clinical Encounters: {len(patient_encounters)}",
                f"Recorded Conditions: {patient_conditions['CODE'].nunique()}",
                f"Medication Records: {len(patient_medications)}",
                f"Allergy Records: {len(patient_allergies)}",
                f"Clinical Observations: {len(patient_observations)}",
                f"Clinical Screening Alerts: {len(alerts)}",
                f"Death Date Recorded: {pd.notna(patient['DEATHDATE'])}",
                "No recorded allergies does not confirm absence of allergies.",
                "No screening alerts does not establish normal clinical status.",
                "Historical observations may not reflect current clinical status."
            ],
            [
                ("Clinical History",
                 patient_conditions[["START", "STOP", "DESCRIPTION"]]),

                ("Medication History",
                 patient_medications[["START", "STOP", "DESCRIPTION"]]),

                ("Recorded Allergies",
                 patient_allergies[["DESCRIPTION", "TYPE", "CATEGORY"]]),

                ("Latest Clinical Observations",
                 latest[["DATE", "DESCRIPTION", "VALUE", "UNITS"]]),

                ("Clinical Screening Alerts",
                 pd.DataFrame(alerts))
            ]
        ),
        file_name="patient_clinical_report.pdf",
        mime="application/pdf"
    )

    st.caption("Open the downloaded PDF and press Ctrl + P to print.")
    st.stop()

if module == "Patient Safety & Medication Intelligence":

    st.header("Patient Safety & Medication Intelligence")

    st.caption(
        "Medication utilization, allergy surveillance "
        "and preliminary patient safety screening."
    )

    meds = medications.copy()
    allergy_data = allergies.copy()

    meds["START"] = pd.to_datetime(
        meds["START"], errors="coerce", utc=True
    )

    meds["STOP"] = pd.to_datetime(
        meds["STOP"], errors="coerce", utc=True
    )

    reference_date = pd.to_datetime(
        encounters["START"], errors="coerce", utc=True
    ).max()

    active_meds = meds[
        (meds["START"] <= reference_date) &
        (
            meds["STOP"].isna() |
            (meds["STOP"] > reference_date)
        )
    ].copy()

    medication_counts = active_meds.groupby(
        "PATIENT"
    )["CODE"].nunique().reset_index(
        name="Active Medication Count"
    )

    polypharmacy = medication_counts[
        medication_counts["Active Medication Count"] >= 5
    ].copy()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Medication Records",
        f"{len(meds):,}"
    )

    c2.metric(
        "Patients with Active Medication Records",
        f"{active_meds['PATIENT'].nunique():,}"
    )

    c3.metric(
        "Polypharmacy Screening Flags",
        f"{len(polypharmacy):,}"
    )

    c4.metric(
        "Patients with Recorded Allergies",
        f"{allergy_data['PATIENT'].nunique():,}"
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        top_meds = meds["DESCRIPTION"].value_counts(
        ).head(10).reset_index()

        top_meds.columns = [
            "Medication", "Records"
        ]

        fig = px.bar(
            top_meds,
            x="Records",
            y="Medication",
            orientation="h",
            title="Top 10 Recorded Medications",
            color="Records",
            color_continuous_scale="Blues"
        )

        fig.update_layout(
            yaxis_autorange="reversed"
        )

        st.plotly_chart(fig, width="stretch")

    with right:

        allergy_counts = allergy_data[
            "CATEGORY"
        ].fillna("Unknown").value_counts().reset_index()

        allergy_counts.columns = [
            "Allergy Category", "Records"
        ]

        fig = px.pie(
            allergy_counts,
            names="Allergy Category",
            values="Records",
            title="Recorded Allergy Distribution",
            hole=0.4
        )

        st.plotly_chart(fig, width="stretch")

    meds["Year"] = meds["START"].dt.year

    yearly = meds.groupby("Year").size().reset_index(
        name="Medication Records"
    )

    fig = px.line(
        yearly,
        x="Year",
        y="Medication Records",
        markers=True,
        title="Annual Medication Prescribing Record Trends"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Polypharmacy Screening")

    st.caption(
        "Screening threshold: five or more distinct medication "
        "codes with overlapping recorded treatment periods "
        "at the dataset reference date."
    )

    safety_report = polypharmacy.merge(
        patients[["Id", "GENDER", "RACE", "ETHNICITY"]],
        left_on="PATIENT",
        right_on="Id",
        how="left"
    )

    safety_report = safety_report[
        [
            "PATIENT",
            "GENDER",
            "RACE",
            "ETHNICITY",
            "Active Medication Count"
        ]
    ].sort_values(
        "Active Medication Count",
        ascending=False
    )

    st.dataframe(
        safety_report,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Patient Safety Screening Report",
        safety_report.to_csv(index=False),
        file_name="patient_safety_report.csv",
        mime="text/csv"
    )

    st.divider()

    st.subheader("Patient-Level Medication Safety Review")

    selected_patient = st.selectbox(
        "Select Patient ID",
        sorted(patients["Id"].dropna().unique().tolist())
    )

    patient_meds = active_meds[
        active_meds["PATIENT"] == selected_patient
    ]

    patient_allergies = allergy_data[
        allergy_data["PATIENT"] == selected_patient
    ]

    active_count = patient_meds["CODE"].nunique()

    c1, c2 = st.columns(2)

    c1.metric(
        "Distinct Active Medication Codes",
        active_count
    )

    c2.metric(
        "Recorded Allergies",
        len(patient_allergies)
    )

    if active_count >= 5:

        st.warning(
            "Polypharmacy screening flag: medication "
            "reconciliation and clinical review suggested."
        )

    else:

        st.info(
            "The implemented polypharmacy threshold "
            "has not been reached."
        )

    st.subheader("Active Medication Records")

    st.dataframe(
        patient_meds[
            ["START", "STOP", "CODE", "DESCRIPTION"]
        ],
        width="stretch",
        hide_index=True
    )

    st.subheader("Patient Allergy Profile")

    st.dataframe(
        patient_allergies[
            ["DESCRIPTION", "TYPE", "CATEGORY",
             "DESCRIPTION1", "SEVERITY1"]
        ],
        width="stretch",
        hide_index=True
    )

    if not patient_allergies.empty:

        st.warning(
            "Recorded allergies identified. Review allergy "
            "history during medication reconciliation."
        )

    st.caption(
        f"Screening reference date: {reference_date.date()}. "
        "Medication activity is estimated from recorded dates. "
        "Screening flags do not establish inappropriate prescribing, "
        "drug interactions or adverse drug reactions. "
        "This prototype requires clinical validation."
    )
    st.download_button(
        "Download Medication Safety PDF Report",
        data=generate_pdf(
            "Patient Medication Safety Report",
            [
                f"Patient ID: {selected_patient}",
                f"Reference Date: {reference_date.date()}",
                f"Total Medication Records in Dataset: {len(meds):,}",
                f"Patients with Active Medications: {active_meds['PATIENT'].nunique():,}",
                f"Population Polypharmacy Flags: {len(polypharmacy):,}",
                f"Distinct Active Patient Medications: {active_count}",
                f"Recorded Patient Allergies: {len(patient_allergies)}",
                f"Polypharmacy Screening Flag: {'Yes' if active_count >= 5 else 'No'}",
                "Screening threshold: five or more distinct active medication codes.",
                "Medication activity is estimated from recorded dates.",
                "Absence of allergy records does not confirm absence of allergies.",
                "Screening flags do not establish drug interactions or adverse drug reactions."
            ],
            [
                ("Active Medication Records",
                 patient_meds[["START", "STOP", "CODE", "DESCRIPTION"]]),

                ("Patient Allergy Profile",
                 patient_allergies[["DESCRIPTION", "TYPE", "CATEGORY",
                                    "DESCRIPTION1", "SEVERITY1"]])
            ]
        ),
        file_name="patient_medication_safety_report.pdf",
        mime="application/pdf"
    )

    st.caption("Open the downloaded PDF and press Ctrl + P to print.")
    st.stop()

if module == "Healthcare Operations & Financial Analytics":

    st.header("Healthcare Operations & Financial Analytics")

    st.caption(
        "Healthcare expenditure, payer coverage, "
        "service utilization and operational cost intelligence."
    )

    finance = encounters.copy()

    finance["START"] = pd.to_datetime(
        finance["START"], errors="coerce", utc=True
    )

    finance["Year"] = finance["START"].dt.year

    for col in [
        "BASE_ENCOUNTER_COST",
        "TOTAL_CLAIM_COST",
        "PAYER_COVERAGE"
    ]:
        finance[col] = pd.to_numeric(
            finance[col], errors="coerce"
        )

    finance["Uncovered_Cost"] = (
        finance["TOTAL_CLAIM_COST"]
        - finance["PAYER_COVERAGE"]
    )

    st.subheader("Financial Analysis Filters")

    years = sorted(
        finance["Year"].dropna().astype(int).unique()
    )

    selected_year = st.selectbox(
        "Select Year",
        ["All Years"] + list(years)
    )

    encounter_types = sorted(
        finance["ENCOUNTERCLASS"].dropna().unique()
    )

    selected_type = st.selectbox(
        "Select Encounter Type",
        ["All Types"] + encounter_types
    )

    filtered = finance.copy()

    if selected_year != "All Years":
        filtered = filtered[
            filtered["Year"] == selected_year
        ]

    if selected_type != "All Types":
        filtered = filtered[
            filtered["ENCOUNTERCLASS"] == selected_type
        ]

    total_cost = filtered["TOTAL_CLAIM_COST"].sum()
    payer_coverage = filtered["PAYER_COVERAGE"].sum()
    uncovered_cost = filtered["Uncovered_Cost"].sum()

    coverage_rate = (
        payer_coverage / total_cost * 100
        if total_cost > 0 else 0
    )

    average_cost = filtered["TOTAL_CLAIM_COST"].mean()

    st.divider()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Encounter Claim Cost",
        f"${total_cost:,.2f}"
    )

    c2.metric(
        "Total Payer Coverage",
        f"${payer_coverage:,.2f}"
    )

    c3.metric(
        "Estimated Uncovered Cost",
        f"${uncovered_cost:,.2f}"
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Clinical Encounters",
        f"{len(filtered):,}"
    )

    c5.metric(
        "Average Cost per Encounter",
        f"${average_cost:,.2f}"
        if pd.notna(average_cost) else "N/A"
    )

    c6.metric(
        "Payer Coverage Rate",
        f"{coverage_rate:.2f}%"
    )

    st.divider()

    annual = (
        filtered.groupby("Year")[
            ["TOTAL_CLAIM_COST", "PAYER_COVERAGE"]
        ]
        .sum()
        .reset_index()
    )

    fig = px.line(
        annual,
        x="Year",
        y=["TOTAL_CLAIM_COST", "PAYER_COVERAGE"],
        markers=True,
        title="Annual Healthcare Cost and Payer Coverage",
        labels={"value": "Amount (USD)"}
    )

    st.plotly_chart(fig, width="stretch")

    cost_by_type = (
        filtered.groupby("ENCOUNTERCLASS")
        .agg(
            Encounters=("Id", "count"),
            Total_Cost=("TOTAL_CLAIM_COST", "sum"),
            Payer_Coverage=("PAYER_COVERAGE", "sum"),
            Average_Cost=("TOTAL_CLAIM_COST", "mean")
        )
        .reset_index()
    )

    c1, c2 = st.columns(2)

    with c1:

        fig = px.bar(
            cost_by_type.sort_values(
                "Total_Cost", ascending=False
            ),
            x="ENCOUNTERCLASS",
            y="Total_Cost",
            color="Total_Cost",
            color_continuous_scale="Blues",
            title="Healthcare Cost by Encounter Type",
            labels={
                "ENCOUNTERCLASS": "Encounter Type",
                "Total_Cost": "Cost (USD)"
            }
        )

        st.plotly_chart(fig, width="stretch")

    with c2:

        fig = px.pie(
            cost_by_type,
            names="ENCOUNTERCLASS",
            values="Encounters",
            hole=0.45,
            title="Healthcare Service Utilization"
        )

        st.plotly_chart(fig, width="stretch")

    st.subheader("Encounter-Level Financial Summary")

    st.dataframe(
        cost_by_type.round(2),
        width="stretch",
        hide_index=True
    )

    st.divider()

    st.subheader("Healthcare Organization Analytics")

    organization_summary = (
        filtered.groupby("ORGANIZATION")
        .agg(
            Encounters=("Id", "count"),
            Total_Claim_Cost=("TOTAL_CLAIM_COST", "sum"),
            Payer_Coverage=("PAYER_COVERAGE", "sum"),
            Average_Encounter_Cost=("TOTAL_CLAIM_COST", "mean")
        )
        .reset_index()
        .sort_values("Encounters", ascending=False)
    )

    fig = px.bar(
        organization_summary.head(10),
        x="Encounters",
        y="ORGANIZATION",
        orientation="h",
        color="Encounters",
        color_continuous_scale="Blues",
        title="Top 10 Organizations by Encounter Volume"
    )

    fig.update_layout(
        height=500,
        yaxis={
            "categoryorder": "total ascending"
        }
    )

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        organization_summary.round(2),
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Organization Financial Report",
        organization_summary.to_csv(index=False),
        file_name="healthcare_financial_report.csv",
        mime="text/csv"
    )

    st.caption(
        "Financial analytics are based on recorded encounter "
        "claim costs and payer coverage in the sample dataset. "
        "Uncovered costs do not necessarily represent actual "
        "patient payments. These results do not establish "
        "hospital revenue, profitability or quality of care."
    )
    st.download_button(
        "Download Financial PDF Report",
        data=generate_pdf(
            "Healthcare Operations & Financial Report",
            [
                f"Selected Year: {selected_year}",
                f"Encounter Type: {selected_type}",
                f"Total Encounter Claim Cost: ${total_cost:,.2f}",
                f"Total Payer Coverage: ${payer_coverage:,.2f}",
                f"Estimated Uncovered Cost: ${uncovered_cost:,.2f}",
                f"Total Clinical Encounters: {len(filtered):,}",
                f"Average Encounter Cost: ${average_cost:,.2f}" if pd.notna(average_cost) else "Average Encounter Cost: N/A",
                f"Payer Coverage Rate: {coverage_rate:.2f}%",
                "Financial amounts are expressed in USD.",
                "Uncovered costs do not necessarily represent actual patient payments.",
                "Results do not establish hospital revenue or profitability."
            ],
            [
                ("Encounter-Level Financial Summary",
                 cost_by_type.round(2)),

                ("Top 20 Organizations by Encounter Volume",
                 organization_summary.head(20).round(2))
            ]
        ),
        file_name="healthcare_financial_report.pdf",
        mime="application/pdf"
    )

    st.caption("Open the downloaded PDF and press Ctrl + P to print.")
    st.stop()
if module != "Healthcare Intelligence Overview":
    st.header(module)
    st.info("Module under development")
    st.stop()
st.header("Healthcare Intelligence Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Patients", f"{patients['Id'].nunique():,}")
c2.metric("Encounters", f"{len(encounters):,}")
c3.metric("Clinical Observations", f"{len(observations):,}")
c4.metric("Medication Records", f"{len(medications):,}")

c5, c6, c7, c8 = st.columns(4)

c5.metric("Providers", f"{len(providers):,}")
c6.metric("Organizations", f"{len(organizations):,}")
c7.metric("Insurance Claims", f"{len(claims):,}")
c8.metric("Immunizations", f"{len(immunizations):,}")

st.divider()

left, right = st.columns(2)

with left:
    gender = patients["GENDER"].value_counts().reset_index()
    gender.columns = ["Gender", "Patients"]

    fig = px.pie(
        gender,
        names="Gender",
        values="Patients",
        title="Patient Gender Distribution",
        hole=0.4
    )

    st.plotly_chart(fig, use_container_width=True)

with right:
    diseases = conditions["DESCRIPTION"].value_counts().head(10).reset_index()
    diseases.columns = ["Condition", "Records"]

    fig = px.bar(
        diseases,
        x="Records",
        y="Condition",
        orientation="h",
        title="Top 10 Recorded Conditions"
    )

    fig.update_layout(yaxis_autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

st.success("All 13 datasets loaded successfully.")