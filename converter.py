"""Build Pl1_metadata output from parsed rows and user mappings."""

from dataclasses import dataclass

import pandas as pd

from antibody_config import (
    UNSTAINED_ANTIBODY,
    UNSTAINED_NOTE,
    format_channels,
    get_channel,
)
from parser import KEY_BY_ROW, KEY_BY_SUFFIX, ParsedRow, is_bead_sample


OUTPUT_COLUMNS = ["FCSFile", "Sample/CellLine", "Antibody", "Channel", "Notes", "WellID"]
MAX_WELLS = 96


@dataclass
class ConversionConfig:
    prefix_sample_map: dict[str, str]
    suffix_antibody_map: dict[str, str]
    bead_prefix_antibody_map: dict[str, str]
    bead_base_map: dict[str, str]
    suffix_notes_map: dict[str, str]
    suffix_unstained_channels_map: dict[str, list[str]]
    key_mode: str = KEY_BY_SUFFIX


def generate_well_ids(count: int) -> list[str]:
    """Generate sequential 96-well IDs in row-major order (A1..A12, B1..B12, ...)."""
    wells: list[str] = []
    for row_letter in "ABCDEFGH":
        for col in range(1, 13):
            wells.append(f"{row_letter}{col}")
            if len(wells) >= count:
                return wells
    return wells


def _sort_clone_rows(rows: list[ParsedRow]) -> list[ParsedRow]:
    return sorted(rows, key=lambda r: (r.prefix, r.suffix_int))


def _sort_bead_rows(rows: list[ParsedRow]) -> list[ParsedRow]:
    return sorted(rows, key=lambda r: (r.prefix, r.suffix_int))


def _bead_index_within_prefix(rows: list[ParsedRow]) -> dict[str, int]:
    """Map fcs_file to 0-based index within its prefix group (by ascending suffix)."""
    indices: dict[str, int] = {}
    by_prefix: dict[str, list[ParsedRow]] = {}
    for row in rows:
        by_prefix.setdefault(row.prefix, []).append(row)
    for prefix_rows in by_prefix.values():
        for index, row in enumerate(sorted(prefix_rows, key=lambda r: r.suffix_int)):
            indices[row.fcs_file] = index
    return indices


def _clone_channel_and_notes(
    suffix: str,
    antibody: str,
    config: ConversionConfig,
) -> tuple[str, str]:
    if antibody == UNSTAINED_ANTIBODY:
        checked = config.suffix_unstained_channels_map.get(suffix, [])
        return format_channels(checked), UNSTAINED_NOTE if checked else ""

    return (get_channel(antibody) if antibody else ""), config.suffix_notes_map.get(suffix, "").strip()


def collect_mapping_warnings(rows: list[ParsedRow], config: ConversionConfig) -> list[str]:
    """Return warnings for missing or incomplete mappings."""
    warnings: list[str] = []
    prefixes = {row.prefix for row in rows}

    for prefix in prefixes:
        if not config.prefix_sample_map.get(prefix, "").strip():
            warnings.append(f"Missing Sample/CellLine mapping for prefix: {prefix}")

    bead_prefixes = {
        p
        for p in prefixes
        if is_bead_sample(config.prefix_sample_map.get(p, ""))
    }
    clone_prefixes = prefixes - bead_prefixes

    label = "well row" if config.key_mode == KEY_BY_ROW else "suffix"

    if clone_prefixes:
        clone_rows = [row for row in rows if row.prefix in clone_prefixes]

        if config.key_mode == KEY_BY_ROW:
            for row in clone_rows:
                if not row.well_row:
                    warnings.append(
                        f"No well in filename, so no antibody can be assigned "
                        f"in well-row mode: {row.fcs_file}"
                    )

        keys = {
            key
            for key in (row.antibody_key(config.key_mode) for row in clone_rows)
            if key
        }
        for key in sorted(keys):
            if not config.suffix_antibody_map.get(key, "").strip():
                warnings.append(f"Missing Antibody mapping for {label}: {key}")
            elif config.suffix_antibody_map.get(key, "").strip() == UNSTAINED_ANTIBODY:
                if not config.suffix_unstained_channels_map.get(key):
                    warnings.append(f"No unstained channels selected for {label}: {key}")

    wells_seen: dict[str, str] = {}
    for row in rows:
        if not row.well:
            continue
        if row.well in wells_seen:
            warnings.append(
                f"Duplicate well {row.well} in filenames: "
                f"{wells_seen[row.well]} and {row.fcs_file}"
            )
        else:
            wells_seen[row.well] = row.fcs_file

    for prefix in bead_prefixes:
        if not config.bead_prefix_antibody_map.get(prefix, "").strip():
            warnings.append(f"Missing Antibody mapping for bead prefix: {prefix}")
        if not config.bead_base_map.get(prefix, "").strip():
            warnings.append(f"Missing bead base ID for bead prefix: {prefix}")

    return warnings


def convert(rows: list[ParsedRow], config: ConversionConfig) -> tuple[pd.DataFrame, list[str]]:
    """Convert parsed rows to Pl1_metadata format. Returns (dataframe, warnings)."""
    warnings = collect_mapping_warnings(rows, config)

    bead_prefixes = {
        p
        for p in {row.prefix for row in rows}
        if is_bead_sample(config.prefix_sample_map.get(p, ""))
    }

    clone_rows = [r for r in rows if r.prefix not in bead_prefixes]
    bead_rows = [r for r in rows if r.prefix in bead_prefixes]

    clone_rows = _sort_clone_rows(clone_rows)
    bead_rows = _sort_bead_rows(bead_rows)
    ordered_rows = clone_rows + bead_rows

    bead_indices = _bead_index_within_prefix(bead_rows)
    output_rows: list[dict[str, str]] = []

    for row in ordered_rows:
        if row.prefix in bead_prefixes:
            index = bead_indices[row.fcs_file]
            base = config.bead_base_map.get(row.prefix, "").strip()
            sample = f"{base}/{index}" if base else ""
            antibody = config.bead_prefix_antibody_map.get(row.prefix, "").strip()
            channel = get_channel(antibody) if antibody else ""
            notes = ""
        else:
            sample = config.prefix_sample_map.get(row.prefix, "").strip()
            key = row.antibody_key(config.key_mode)
            antibody = config.suffix_antibody_map.get(key, "").strip() if key else ""
            channel, notes = _clone_channel_and_notes(key, antibody, config)

        output_rows.append(
            {
                "FCSFile": row.fcs_file,
                "Sample/CellLine": sample,
                "Antibody": antibody,
                "Channel": channel,
                "Notes": notes,
                "WellID": row.well,
            }
        )

    if len(output_rows) > MAX_WELLS:
        warnings.append(
            f"Output has {len(output_rows)} rows but only {MAX_WELLS} wells are available."
        )

    used = {r["WellID"] for r in output_rows if r["WellID"]}
    spare = [well for well in generate_well_ids(MAX_WELLS) if well not in used]
    for output_row in output_rows:
        if not output_row["WellID"]:
            output_row["WellID"] = spare.pop(0) if spare else ""

    return pd.DataFrame(output_rows, columns=OUTPUT_COLUMNS), warnings
