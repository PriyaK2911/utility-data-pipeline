"""
etl_clean.py

Cleans the Austin substations and transmission lines exports, runs basic
network-quality checks, and writes clean files plus a validation report.

Run from the repo root:   python etl_clean.py
Needs:                    pandas 2.0 or newer
"""
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------- settings
RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
SUBS_FILE = RAW_DIR / "Substations.csv"
LINES_FILE = RAW_DIR / "ElectricPower_Trans.csv"

# Columns we keep. The lines export also carries a copy of the substation
# columns (it looks like a join), so we drop those and match by name ourselves.
SUB_COLS = [
    "ID", "NAME", "CITY", "STATE", "ZIP", "TYPE", "STATUS", "COUNTY",
    "LATITUDE", "LONGITUDE", "LINES", "MAX_VOLT", "MIN_VOLT",
    "SOURCE", "VAL_METHOD", "SOURCEDATE", "VAL_DATE",
]
LINE_COLS = [
    "ID", "TYPE", "STATUS", "OWNER", "VOLTAGE", "VOLT_CLASS", "INFERRED",
    "SUB_1", "SUB_2", "SHAPE__Len", "SOURCE", "SOURCEDATE", "VAL_METHOD",
    "VAL_DATE", "GlobalID",
]
DATE_COLS = ["SOURCEDATE", "VAL_DATE"]

report = []


def log(text=""):
    print(text)
    report.append(text)


def section(title):
    log("")
    log(f"## {title}")


# ---------------------------------------------------------------- helpers
def clean_text(df):
    """Trim, collapse spaces and upper-case every text column."""
    for col in df.columns:
        if pd.api.types.is_string_dtype(df[col]):
            df[col] = (
                df[col].astype("string")
                .str.strip()
                .str.replace(r"\s+", " ", regex=True)
                .str.upper()
            )
    if "SOURCE" in df.columns:
        # "IMAGERY,OPENSTREETMAP" and "IMAGERY, OPENSTREETMAP" become the same
        df["SOURCE"] = df["SOURCE"].str.replace(r"\s*,\s*", ", ", regex=True)
    return df


def parse_dates(df, label):
    for col in DATE_COLS:
        if col in df.columns:
            before_missing = int(df[col].isna().sum())
            df[col] = pd.to_datetime(df[col], errors="coerce", format="mixed")
            failed = int(df[col].isna().sum()) - before_missing
            log(f"- {label}.{col}: {failed} value(s) could not be read as a date")


# ---------------------------------------------------------------- load
log("# Validation report")
subs = pd.read_csv(SUBS_FILE)
lines = pd.read_csv(LINES_FILE)
log(f"\nRaw rows: substations={len(subs)}, lines={len(lines)}")

subs = subs[[c for c in SUB_COLS if c in subs.columns]].copy()
lines = lines[[c for c in LINE_COLS if c in lines.columns]].copy()
log(f"Columns kept: substations={subs.shape[1]}, lines={lines.shape[1]}")

# ---------------------------------------------------------------- clean
section("Cleaning")
subs = clean_text(subs)
lines = clean_text(lines)

n = len(subs)
subs = subs.drop_duplicates()
log(f"- Substations: {n - len(subs)} fully duplicated row(s) removed")
n = len(lines)
lines = lines.drop_duplicates()
log(f"- Lines: {n - len(lines)} fully duplicated row(s) removed")

parse_dates(subs, "substations")
parse_dates(lines, "lines")
log("- Note: dates like 03-05-2017 are ambiguous (day-first or month-first). "
    "Confirm the source format before relying on them.")

# ---------------------------------------------------------------- checks
section("Checks: substations")
subs["FLAG_DUP_ID"] = subs.duplicated("ID", keep=False)
bad_coords = (
    subs["LATITUDE"].isna()
    | subs["LONGITUDE"].isna()
    | ~subs["LATITUDE"].between(-90, 90)
    | ~subs["LONGITUDE"].between(-180, 180)
    | ((subs["LATITUDE"] == 0) & (subs["LONGITUDE"] == 0))
)
subs["FLAG_BAD_COORDS"] = bad_coords
subs["FLAG_NOT_AVAILABLE"] = (subs["STATUS"] == "NOT AVAILABLE").fillna(False)
log(f"- Duplicate IDs: {int(subs['FLAG_DUP_ID'].sum())}")
log(f"- Missing or invalid coordinates: {int(bad_coords.sum())}")
log(f"- Status NOT AVAILABLE: {int(subs['FLAG_NOT_AVAILABLE'].sum())}")

section("Checks: transmission lines")
lines["FLAG_DUP_ID"] = lines.duplicated("ID", keep=False)
lines["FLAG_NOT_AVAILABLE"] = (lines["STATUS"] == "NOT AVAILABLE").fillna(False)
lines["FLAG_SELF_LOOP"] = (lines["SUB_1"] == lines["SUB_2"]).fillna(False)

sub_names = set(subs["NAME"].dropna())
lines["FLAG_SUB1_UNMATCHED"] = ~lines["SUB_1"].isin(sub_names)
lines["FLAG_SUB2_UNMATCHED"] = ~lines["SUB_2"].isin(sub_names)

log(f"- Rows sharing a duplicate ID (kept and flagged): {int(lines['FLAG_DUP_ID'].sum())}")
log(f"- Status NOT AVAILABLE (kept and flagged): {int(lines['FLAG_NOT_AVAILABLE'].sum())}")
log(f"- Lines starting and ending at the same substation: {int(lines['FLAG_SELF_LOOP'].sum())}")

section("Checks: network connectivity")
unmatched = pd.concat([
    lines.loc[lines["FLAG_SUB1_UNMATCHED"], "SUB_1"],
    lines.loc[lines["FLAG_SUB2_UNMATCHED"], "SUB_2"],
]).dropna()
log(f"- Line endpoints not found in the substation layer: {len(unmatched)} "
    f"({unmatched.nunique()} distinct names)")
log("  These may sit outside the study area, so treat them as flags to review, not errors.")
if len(unmatched):
    log("  Examples: " + ", ".join(sorted(unmatched.unique())[:10]))

ends = pd.concat([lines["SUB_1"], lines["SUB_2"]]).dropna()
found = ends.value_counts()
subs["LINES_FOUND"] = subs["NAME"].map(found).fillna(0).astype(int)
subs["FLAG_NO_LINES"] = subs["LINES_FOUND"] == 0
log(f"- Substations with no line attached: {int(subs['FLAG_NO_LINES'].sum())}")

if "LINES" in subs.columns:
    mismatch = (subs["LINES"].fillna(-1) != subs["LINES_FOUND"]).sum()
    log(f"- Substations whose LINES attribute differs from lines found here: {int(mismatch)} "
        "(informational, lines may be clipped to the study area)")

# ---------------------------------------------------------------- write
CLEAN_DIR.mkdir(parents=True, exist_ok=True)
subs.to_csv(CLEAN_DIR / "substations_clean.csv", index=False)
lines.to_csv(CLEAN_DIR / "lines_clean.csv", index=False)
(CLEAN_DIR / "validation_report.md").write_text("\n".join(report), encoding="utf-8")

section("Output")
log(f"- Substations: {len(subs)} rows -> {CLEAN_DIR / 'substations_clean.csv'}")
log(f"- Lines: {len(lines)} rows -> {CLEAN_DIR / 'lines_clean.csv'}")
(CLEAN_DIR / "validation_report.md").write_text("\n".join(report), encoding="utf-8")