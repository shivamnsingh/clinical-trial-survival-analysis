"""Pull interventional trials from the AACT cloud database and build the survival dataset.

Usage (run on your own machine, where your AACT credentials live):
    export AACT_USER=...   AACT_PASSWORD=...
    python build_dataset.py --check     # inspect value counts and missing dates, writes nothing
    python build_dataset.py             # writes data/raw_trials.csv and data/trials_survival.csv

Connection details are on https://aact.ctti-clinicaltrials.org/settings/database_access
Override the defaults below with AACT_HOST / AACT_PORT / AACT_DB if that page differs.
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]   # repo root, assuming this file lives in src/data_pipeline/
SQL = (HERE / "extract_cohort.sql").read_text()

# Event codes for the competing-risks setup
STOP = {"TERMINATED": 1, "COMPLETED": 2}
ONGOING = {"RECRUITING", "ACTIVE_NOT_RECRUITING", "ENROLLING_BY_INVITATION", "SUSPENDED"}
UNKNOWN = "UNKNOWN"   # AACT label; not verified for 2+ years: censored at last verification date


def get_engine():
    user, pw = os.environ.get("AACT_USER"), os.environ.get("AACT_PASSWORD")
    if not user or not pw:
        sys.exit("Set AACT_USER and AACT_PASSWORD first (never paste them into code or chat).")
    url = URL.create(
        "postgresql+psycopg2",
        username=user,
        password=pw,
        host=os.environ.get("AACT_HOST", "aact-db.ctti-clinicaltrials.org"),
        port=int(os.environ.get("AACT_PORT", "5432")),
        database=os.environ.get("AACT_DB", "aact"),
    )
    return create_engine(url)


def norm(series):
    """'Active, not recruiting' -> 'ACTIVE_NOT_RECRUITING'."""
    return (
        series.fillna("UNKNOWN").astype(str).str.upper()
        .str.replace(r"[^A-Z0-9]+", "_", regex=True).str.strip("_")
    )


def check(raw):
    print(f"rows: {len(raw):,}  unique nct_id: {raw.nct_id.nunique():,}\n")
    for col in ["overall_status", "start_date_type", "completion_date_type", "enrollment_type", "phase"]:
        print(f"--- {col}")
        print(raw[col].value_counts(dropna=False).head(15), "\n")
    status = norm(raw.overall_status)
    for s in ["TERMINATED", "COMPLETED"]:
        sub = raw[status == s]
        print(f"{s}: n={len(sub):,}  missing completion_date={sub.completion_date.isna().mean():.1%}  "
              f"completion_date_type=ACTUAL: {(sub.completion_date_type.fillna('').str.upper() == 'ACTUAL').mean():.1%}")
    print("\nnlm_download_date range:", raw.nlm_download_date.min(), "->", raw.nlm_download_date.max())


def build_survival(raw):
    df = raw.drop_duplicates("nct_id").copy()
    for c in ["start_date", "completion_date", "verification_date",
              "nlm_download_date", "study_first_submitted_date"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")

    df["status"] = norm(df.overall_status)
    keep = set(STOP) | ONGOING | {UNKNOWN}
    df = df[df.status.isin(keep)].copy()

    # Stop events need an actual (not estimated) completion date
    is_stop = df.status.isin(STOP)
    actual_end = df.completion_date_type.fillna("").str.upper().eq("ACTUAL")
    df = df[~is_stop | actual_end].copy()

    snapshot = df.nlm_download_date.dropna().max()
    if pd.isna(snapshot):
        snapshot = pd.Timestamp.today().normalize()

    end = pd.Series(snapshot, index=df.index)
    end = end.where(~df.status.eq(UNKNOWN), df.verification_date)
    end = end.where(~df.status.isin(STOP), df.completion_date)

    df["event"] = df.status.map(STOP).fillna(0).astype(int)   # 0 censored, 1 terminated, 2 completed
    df["duration_days"] = (end - df.start_date).dt.days
    df = df[df.duration_days > 0].copy()
    df["duration_months"] = df.duration_days / 30.4375
    df["start_year"] = df.start_date.dt.year

    for c in ["phase", "lead_sponsor_class", "masking", "allocation",
              "intervention_model", "primary_purpose"]:
        df[c] = norm(df[c])
    # AACT uses the literal text "NA" for "Not Applicable". pandas read_csv would turn it
    # into a missing value, so rename it here.
    # This also covers allocation (single-group trials) and any other categorical column.
    for c in ["phase", "lead_sponsor_class", "masking", "allocation",
              "intervention_model", "primary_purpose"]:
        df[c] = df[c].replace({"NA": "NOT_APPLICABLE"})
    df["oncology"] = df.mesh_conditions.fillna("").str.contains("neoplasm", case=False).astype(int)

    cols = ["nct_id", "status", "event", "duration_days", "duration_months", "start_year",
            "phase", "lead_sponsor_class", "masking", "allocation", "intervention_model",
            "primary_purpose", "number_of_arms", "oncology", "n_countries",
            # end-state fields: the registry overwrites planned values with actual ones,
            # so these can leak the outcome. Kept for sensitivity analysis only.
            "enrollment", "enrollment_type", "number_of_facilities"]
    return df[cols].reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="print diagnostics only")
    args = ap.parse_args()

    raw = pd.read_sql(SQL, get_engine())
    if args.check:
        check(raw)
        return

    raw_dir, proc_dir = ROOT / "data" / "raw", ROOT / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    proc_dir.mkdir(parents=True, exist_ok=True)
    raw.to_csv(raw_dir / "raw_trials.csv", index=False)
    surv = build_survival(raw)
    surv.to_csv(proc_dir / "trials_survival.csv", index=False)
    print(f"raw: {len(raw):,} rows -> survival dataset: {len(surv):,} rows")
    print(surv.event.map({0: "censored", 1: "terminated", 2: "completed"}).value_counts())


if __name__ == "__main__":
    main()