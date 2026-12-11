from __future__ import absolute_import

import hashlib
from pathlib import Path
from statistics import fmean, pvariance

import openpyxl
import pandas as pd


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "01_Experimental_Data" / "01_Experimental_Data.xlsx"
OUTPUT_DIR = ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_COLUMNS = [
    "Voltage",
    "Wire Feed Speed",
    "Travel Speed (mm/min)",
    "CTWD (mm)",
]


def parse_number(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if "," in text:
            parts = text.split(",")
            if len(parts) == 2 and all(part.isdigit() for part in parts):
                text = ".".join(parts)
        try:
            return float(text)
        except ValueError:
            return None
    return None


def complete(values):
    parsed = [parse_number(value) for value in values]
    return parsed if all(value is not None for value in parsed) else None


def format_experiment_id(value):
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def process_key(row):
    inputs = tuple(parse_number(row.get(column)) for column in INPUT_COLUMNS)
    if any(value is None for value in inputs):
        return None
    return tuple(round(value, 10) for value in inputs)


def partition_for_group(group):
    digest = hashlib.sha256("|".join(f"{value:.10f}" for value in group).encode("utf-8")).digest()
    return "held_out" if int.from_bytes(digest[:4], "big") % 5 == 0 else "train"


def width_profile_columns():
    # Seven PH/P1/P2/P3/P4/P5/PL positions, each with five W0-W4 readings.
    position_columns = [
        list(range(19, 24)),
        list(range(25, 30)),
        list(range(31, 36)),
        list(range(37, 42)),
        list(range(43, 48)),
        list(range(49, 54)),
        list(range(55, 60)),
    ]
    return [column for position in position_columns for column in position]


def make_record(sheet_name, source_row, row, workbook):
    experiment_id = format_experiment_id(row[0])
    inputs = {
        "Voltage": parse_number(row[1]),
        "Wire Feed Speed": parse_number(row[2]),
        "Travel Speed (mm/min)": parse_number(row[3]),
        "CTWD (mm)": parse_number(row[4]),
    }
    key = process_key(inputs)
    if key is None:
        return None

    height_values = complete([row[column] for column in range(6, 13)])
    width_columns = width_profile_columns()
    width_values = complete([row[column] for column in width_columns])

    record = {
        "experiment_id": experiment_id,
        "source_sheet": sheet_name,
        "source_row": source_row,
        "source_workbook": SOURCE.name,
        "Voltage": inputs["Voltage"],
        "Wire Feed Speed": inputs["Wire Feed Speed"],
        "Travel Speed (mm/min)": inputs["Travel Speed (mm/min)"],
        "CTWD (mm)": inputs["CTWD (mm)"],
        "process_group": " | ".join(f"{value:.10f}" for value in key),
    }

    if height_values is not None:
        record["AvH_mm"] = fmean(height_values)
        record["VarH_mm2"] = pvariance(height_values)
        record["height_profile_count"] = len(height_values)
        for name, value in zip(
            ["PH", "P1", "P2", "P3", "P4", "P5", "PL"], height_values
        ):
            record[f"height_{name}_mm"] = value

    if width_values is not None:
        record["AvW_mm"] = fmean(width_values)
        record["VarW_mm2"] = pvariance(width_values)
        record["width_profile_count"] = len(width_values)
        names = [
            f"W{i}_at_{position}"
            for position in ["PH", "P1", "P2", "P3", "P4", "P5", "PL"]
            for i in range(5)
        ]
        for name, value in zip(names, width_values):
            record[f"width_{name}_mm"] = value

    record["partition"] = partition_for_group(key)
    record["_height_profile"] = tuple(height_values) if height_values is not None else None
    record["_width_profile"] = tuple(width_values) if width_values is not None else None
    record["_process_key"] = key
    return record


def deduplicate(records):
    unique = []
    seen = set()
    for record in records:
        duplicate_key = (
            record["_process_key"],
            record["_height_profile"],
            record["_width_profile"],
        )
        if duplicate_key in seen:
            continue
        seen.add(duplicate_key)
        unique.append(record)
    return unique


def validate_dataset(data, name, target_columns):
    required_inputs = [
        "Voltage",
        "Wire Feed Speed",
        "Travel Speed (mm/min)",
        "CTWD (mm)",
    ]
    if data[required_inputs].isna().any().any():
        raise RuntimeError(f"{name}: missing model inputs")
    if data[target_columns].isna().any().any():
        raise RuntimeError(f"{name}: missing target values")
    if data.duplicated().any():
        raise RuntimeError(f"{name}: exact duplicate rows")

    for column in target_columns:
        if not pd.api.types.is_numeric_dtype(data[column]):
            raise RuntimeError(f"{name}: non-numeric target {column}")
        if (data[column] <= 0).any():
            raise RuntimeError(f"{name}: non-positive target {column}")

    train_groups = set(data.loc[data["partition"] == "train", "process_group"])
    held_out_groups = set(data.loc[data["partition"] == "held_out", "process_group"])
    overlap = train_groups.intersection(held_out_groups)
    if overlap:
        raise RuntimeError(f"{name}: process groups overlap train and held-out partitions")


def main():
    workbook = openpyxl.load_workbook(SOURCE, data_only=True, read_only=True)
    records = []

    # Duplicate worksheets STUDY-2 and STUDY-3 are intentionally excluded.
    for sheet_name in ["L1", "L2", "STUDY-1"]:
        sheet = workbook[sheet_name]
        for source_row, row in enumerate(
            sheet.iter_rows(min_row=3, max_col=79, values_only=True), start=3
        ):
            record = make_record(sheet_name, source_row, row, workbook)
            if record is not None:
                records.append(record)

    records = deduplicate(records)

    height_records = [record for record in records if "AvH_mm" in record]
    width_records = [record for record in records if "AvW_mm" in record]
    combined_records = [
        record
        for record in records
        if "AvH_mm" in record and "AvW_mm" in record
    ]

    def public(record):
        return {key: value for key, value in record.items() if not key.startswith("_")}

    base_columns = [
        "experiment_id",
        "source_sheet",
        "source_row",
        "source_workbook",
        "Voltage",
        "Wire Feed Speed",
        "Travel Speed (mm/min)",
        "CTWD (mm)",
        "process_group",
        "partition",
    ]
    height_columns = base_columns + [
        "AvH_mm",
        "VarH_mm2",
        "height_profile_count",
        "height_PH_mm",
        "height_P1_mm",
        "height_P2_mm",
        "height_P3_mm",
        "height_P4_mm",
        "height_P5_mm",
        "height_PL_mm",
    ]
    width_columns = base_columns + [
        "AvW_mm",
        "VarW_mm2",
        "width_profile_count",
    ] + [
        key
        for key in public(width_records[0])
        if key.startswith("width_W")
    ]

    height_data = pd.DataFrame([public(record) for record in height_records])[height_columns]
    width_data = pd.DataFrame([public(record) for record in width_records])[width_columns]
    combined_data = pd.DataFrame([public(record) for record in combined_records])[height_columns + width_columns[10:]]

    validate_dataset(height_data, "height_prediction", ["AvH_mm", "VarH_mm2"])
    validate_dataset(width_data, "width_prediction", ["AvW_mm", "VarW_mm2"])
    validate_dataset(combined_data, "combined_height_width", ["AvH_mm", "VarH_mm2", "AvW_mm", "VarW_mm2"])

    height_data.to_csv(OUTPUT_DIR / "height_prediction.csv", index=False)
    width_data.to_csv(OUTPUT_DIR / "width_prediction.csv", index=False)
    combined_data.to_csv(OUTPUT_DIR / "combined_height_width.csv", index=False)

    print(
        pd.DataFrame([public(record) for record in records])[
            ["source_sheet", "source_row"]
        ].groupby("source_sheet").size().to_string()
    )
    print("height", len(height_records))
    print("width", len(width_records))
    print("combined", len(combined_records))


if __name__ == "__main__":
    main()
