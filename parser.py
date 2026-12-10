"""Parse source metadata CSV and extract FCS filename components."""

import re
from dataclasses import dataclass

import pandas as pd

FCS_PATTERN = re.compile(
    r"^(?P<prefix>.+?)(?:_(?P<well>[A-Ha-h](?:0?[1-9]|1[0-2]))_)?"
    r"(?P<date>\d{4}-\d{2}-\d{2})\.(?P<suffix>\d+)\.fcs$"
)

WELL_PATTERN = re.compile(r"^(?P<row>[A-H])(?P<col>\d{1,2})$")

BEAD_SAMPLE_PATTERN = re.compile(r"^beads?$", re.IGNORECASE)

KEY_BY_SUFFIX = "suffix"
KEY_BY_ROW = "row"


@dataclass
class ParsedRow:
    fcs_file: str
    prefix: str
    date: str
    suffix: str
    well: str = ""

    @property
    def suffix_int(self) -> int:
        return int(self.suffix)

    @property
    def well_row(self) -> str:
        """The plate row letter of this row's well, or '' when it has no well."""
        return self.well[:1]

    def antibody_key(self, key_mode: str) -> str:
        """The key this row's antibody is looked up under, per the keying mode."""
        if key_mode == KEY_BY_ROW:
            return self.well_row
        return self.suffix


def is_bead_sample(value: str) -> bool:
    """Return True if the Sample/CellLine value indicates a bead row."""
    return bool(BEAD_SAMPLE_PATTERN.match(value.strip()))


def normalize_well(well: str) -> str:
    """Canonicalize a well token to the A1..H12 form generate_well_ids emits."""
    match = WELL_PATTERN.match(well.strip().upper())
    if not match:
        return ""
    return f"{match.group('row')}{int(match.group('col'))}"


def parse_fcs_filename(filename: str) -> ParsedRow | None:
    """Parse a single FCS filename into prefix, optional well, date, and suffix."""
    match = FCS_PATTERN.match(filename.strip())
    if not match:
        return None
    return ParsedRow(
        fcs_file=filename.strip(),
        prefix=match.group("prefix").rstrip("_"),
        date=match.group("date"),
        suffix=match.group("suffix"),
        well=normalize_well(match.group("well") or ""),
    )


def load_source_csv(file) -> pd.DataFrame:
    """Load the source metadata CSV from a file-like object or path."""
    return pd.read_csv(file, header=0)


def extract_fcs_filenames(df: pd.DataFrame) -> list[str]:
    """Extract FCS filenames from the first column of the source CSV."""
    col = df.columns[0]
    filenames: list[str] = []
    for value in df[col]:
        text = str(value).strip()
        if text.endswith(".fcs"):
            filenames.append(text)
    return filenames


def parse_metadata(file) -> list[ParsedRow]:
    """Load and parse all valid FCS rows from a source metadata CSV."""
    df = load_source_csv(file)
    rows: list[ParsedRow] = []
    for filename in extract_fcs_filenames(df):
        parsed = parse_fcs_filename(filename)
        if parsed is not None:
            rows.append(parsed)
    return rows


def unique_prefixes(rows: list[ParsedRow]) -> list[str]:
    """Return sorted unique prefixes."""
    return sorted({row.prefix for row in rows})


def unique_suffixes(rows: list[ParsedRow]) -> list[str]:
    """Return unique suffixes sorted numerically."""
    return sorted({row.suffix for row in rows}, key=int)


def unique_well_rows(rows: list[ParsedRow]) -> list[str]:
    """Return unique plate row letters, in plate order, skipping rows with no well."""
    return sorted({row.well_row for row in rows if row.well_row})


def unique_antibody_keys(rows: list[ParsedRow], key_mode: str) -> list[str]:
    """Return the antibody keys present in rows, ordered for display."""
    if key_mode == KEY_BY_ROW:
        return unique_well_rows(rows)
    return unique_suffixes(rows)


def suggest_key_mode(rows: list[ParsedRow]) -> str:
    """Pick a keying mode: rows when wells vary and suffixes do not."""
    well_rows = unique_well_rows(rows)
    suffixes = unique_suffixes(rows)
    if len(well_rows) > 1 and len(suffixes) <= 1:
        return KEY_BY_ROW
    return KEY_BY_SUFFIX


def rows_to_dataframe(rows: list[ParsedRow]) -> pd.DataFrame:
    """Convert parsed rows to a preview dataframe."""
    return pd.DataFrame(
        [
            {
                "FCSFile": row.fcs_file,
                "prefix": row.prefix,
                "well": row.well,
                "date": row.date,
                "suffix": row.suffix,
            }
            for row in rows
        ]
    )
