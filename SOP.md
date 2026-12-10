# SOP: Metadata Parser (Streamlit)

## Purpose

Convert a source metadata CSV (FCS filenames from the cytometer export) into `Pl1_metadata.csv` with columns: `FCSFile`, `Sample/CellLine`, `Antibody`, `Channel`, `Notes`, `WellID`.

---

## Before You Start

**Input file requirements**

- CSV with `.fcs` filenames in the first column
- Filenames follow either pattern:
  - `{prefix}_{well}_{YYYY-MM-DD}.{number}.fcs` — Example: `ASPC1_A1_2026-12-09.0001.fcs`
  - `{prefix}{YYYY-MM-DD}.{number}.fcs` — Example: `Clone12026-06-02.0001.fcs`

  The well token is optional and must be a real 96-well coordinate (`A`–`H` row, column `1`–`12`). When present it becomes the row's **WellID** in the output.

**What you need ready**

- Sample/CellLine names for each clone prefix (e.g. `Clone1` → `KPL4_e38_e1_e1_b1_P2`)
- Antibody assignments for each suffix used by clone rows (e.g. `0001` → HER2)
- Bead base ID per bead prefix if bead samples are present (e.g. HER2 Beads → `17847`, cMET Beads → `18200`)
- Antibody per bead prefix (e.g. `HER2 Beads` → HER2)

---

## Step 1: Launch the App

```bash
cd /path/to/metadataParser
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser.

---

## Step 2: Load Your Source File

1. Click **Upload source metadata CSV** and select your file.

**Check the Parse Preview table.** You should see each FCS file split into:

- `prefix` — text before the well/date (e.g. `ASPC1`, `Clone1`, `cMET beads`)
- `well` — well parsed from the filename (e.g. `A1`, `B12`); blank when the filename has none
- `date` — delimiter (e.g. `2026-06-02`)
- `suffix` — number after the date (e.g. `0001`)

If no rows appear, confirm filenames match the expected pattern.

---

## Step 3: Import Cell Lines

The bundled tracker (`20260625_Tracker - Sheet1.csv`) loads automatically when present. Upload a different CSV to replace it.

Columns required: `TrackerCellLine`, `TrackerID`. A raw Tracker export with `Cell Line` / `Batch` headers must have those columns renamed before upload.

- Prefixes that match `TrackerCellLine` (e.g. `CALU6`) are auto-filled with the corresponding `TrackerID`.

---

## Step 4: Map Prefixes → Sample/CellLine

Choose an **assignment mode**:

- **Tracker select** — per prefix, pick a `TrackerID` from the tracker, `bead`/`beads`, or **Other (freeform)** for a custom value on that line only.
- **Freeform text for all** — text input on every prefix line.

### Cell line / clone samples

Use a tracker `TrackerID` or enter a custom name:

- `CALU6` → `CALU6_b2_P0` (from tracker)
- `Clone1` → `KPL4_e38_e1_e1_b1_P2` (freeform)

### Bead samples

Type or select **`bead`** or **`beads`** (any case). A **bead** badge appears next to that prefix.

Examples:

- `HER2 Beads` → `beads`
- `B1` → `bead`
- `TROP2 Beads` → `beads`

**Note:** `bead`/`beads` is a classification label only. The final output uses `{base}/0`, `{base}/1`, etc. (see Step 6).

---

## Step 5: Map Antibodies (Clone Rows Only)

Pick how antibodies are keyed, then assign one per key. The app preselects the
mode that fits your files and marks it **← detected**; override it freely.

| Mode | Key | Use when |
|------|-----|----------|
| **By suffix** | `0001`, `0002`, … | Each acquisition number is a different antibody (the classic layout). |
| **By plate row** | `A`, `B`, `C`, … | A whole plate row shares one antibody — every well in row A is the same stain, row B another. |

In **plate row** mode, `A1`, `A2`, `A3` … all take the row-`A` antibody regardless of
cell line. A clone file with no well token in its name cannot be keyed this way: it
gets a blank antibody and a warning naming the file.

For clone prefixes, assign an antibody to each key.

| Key | Typical antibody | Channel (auto) |
|--------|------------------|----------------|
| 0001   | HER2             | APC            |
| 0002   | TROP2            | PE             |
| 0003   | ABCB1            | PE             |
| 0004   | ABCG2            | PE             |
| 0005   | HB-44976         | Selected unstained channels |

Clone rows also support **cMET** → FITC and **GPA33** → APC.

Channel fills in automatically for non-unstained suffixes.

### Unstained controls (HB-44976)

When a suffix is assigned **HB-44976**, an unstained channel section appears:

- Only channels **assayed by other suffix antibodies** are offered (APC, PE, FITC).
- Example: if the panel has HER2 and TROP2 but no cMET, only APC and PE checkboxes appear.
- Use **All assayed channels** or pick channels individually.
- **Notes** are auto-filled as `unstained control`; **Channel** uses only the checked channels.

Optional manual **Notes** remain available for non-HB-44976 suffixes.

---

## Step 6: Configure Bead Settings (If Applicable)

If any prefix is marked as bead, a **Bead Settings** section appears.

For each bead prefix, assign:

1. **Antibody** (HER2, TROP2, ABCB1, ABCG2, cMET, GPA33, …)
2. **Bead base ID** — lot/base identifier for that prefix (e.g. HER2 Beads → `17847`, cMET Beads → `18200`)

| Bead prefix   | Example antibody | Example base ID |
|---------------|------------------|-------------------|
| HER2 Beads    | HER2             | 17847             |
| TROP2 Beads   | TROP2            | 17847             |
| cMET Beads    | cMET             | 18200             |
| B1            | ABCB1            | 17847             |
| G2            | ABCG2            | 17848             |

**How bead Sample/CellLine is generated**

- Within each bead prefix group, rows are sorted by suffix (`.0001`, `.0002`, …).
- Output becomes: `{base}/0`, `{base}/1`, `{base}/2`, … using that prefix's bead base ID.

---

## Step 7: Preview and Export

1. Scroll to **Preview & Export**.
2. Review the output table.
3. Check for yellow warnings listing any incomplete mappings.
4. Edit **Output filename** if needed (default: `YYYYMMDD_metadata.csv`, e.g. `20260625_metadata.csv`).
5. Click **Download** (available even with warnings; unassigned fields are left blank).

**Output behavior**

- Clone rows appear first, then bead rows.
- **WellID** comes from the filename when it carries a well token (e.g. `ASPC1_B8_…` → `B8`).
- Files with no well token are assigned sequentially (`A1`, `A2`, `A3`, …), skipping any well already claimed from a filename, so the two never collide.
- If two filenames claim the same well, a warning lists both — fix the export rather than ignoring it.
- A warning appears if there are more than 96 rows.

---

## Quick Reference: Clone vs Bead Logic

| | Clone / cell line | Bead |
|---|---|---|
| **How identified** | Any prefix value except `bead`/`beads` | Prefix mapped to `bead` or `beads` |
| **Sample/CellLine** | Your entered text | `{bead_base_per_prefix}/{index}` |
| **Antibody** | By suffix (shared across clones) | By bead prefix |
| **Channel** | Auto from antibody; HB-44976 uses checked unstained channels | Auto from antibody |
| **Notes** | Optional per suffix; HB-44976 auto `unstained control` | Blank |

---

## Troubleshooting

| Issue | Action |
|-------|--------|
| "No valid .fcs filenames found" | Check that filenames end in `.fcs` and include a date like `2026-06-02` |
| Yellow warnings about missing mappings | Fill in the listed prefix, suffix, bead base, or unstained channel fields |
| No unstained channel checkboxes for FITC | Assign cMET (or another FITC antibody) to a non-HB-44976 suffix first |
| Wrong antibody on bead rows | Beads use per-prefix antibody, not suffix mapping |

---

## Example Workflow (Pl1 dataset)

1. Upload `exampleMetadata - Sheet1.csv`
2. Map `Clone1`–`Clone12` to their `KPL4_…` sample names
3. Map `B1`, `G2`, `HER2 Beads`, `TROP2 Beads` → `beads`
4. Map suffixes `0001`–`0005` to HER2, TROP2, ABCB1, ABCG2, HB-44976
5. For suffix `0005` (HB-44976), check unstained channels APC and PE
6. Set bead base per prefix (e.g. HER2 Beads → `17847`, G2 → `17848`)
7. Map bead antibodies: HER2 Beads→HER2, TROP2 Beads→TROP2, B1→ABCB1, G2→ABCG2
8. Download `YYYYMMDD_metadata.csv`
