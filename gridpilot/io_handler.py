from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional
import pandas as pd


def discover_input_files(sheets_dir: Path, extensions: tuple[str, ...]) -> List[Path]:
    """Find spreadsheets in sheets_dir while ignoring temporary lock files."""
    if not sheets_dir.exists():
        return []
    files = [
        p
        for p in sorted(sheets_dir.iterdir())
        if p.is_file()
        and not p.name.startswith("~$")
        and p.suffix.lower() in extensions
    ]
    return files


def load_rows(file_path: Path) -> List[dict]:
    """Load rows from an .xlsx or .csv file into editable dictionaries."""
    if file_path.suffix.lower() == ".csv":
        df = pd.read_csv(file_path, dtype=str).fillna("")
    else:
        df = pd.read_excel(file_path, dtype=str).fillna("")
    return df.to_dict(orient="records")


def save_rows(file_path: Path, rows: List[dict], columns: Iterable[str]) -> None:
    """Persist rows back to disk after each row to prevent progress loss."""
    ordered_cols = list(dict.fromkeys(list(rows[0].keys() if rows else []) + list(columns)))
    df = pd.DataFrame(rows)
    for col in ordered_cols:
        if col not in df.columns:
            df[col] = ""
    df = df[ordered_cols]

    if file_path.suffix.lower() == ".csv":
        df.to_csv(file_path, index=False)
    else:
        df.to_excel(file_path, index=False, engine="openpyxl")


def parse_date_safe(value: str) -> Optional[datetime]:
    """Parse common date strings without raising on blank or non-date values."""
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M", "%b %d, %Y"):
        try:
            return datetime.strptime(cleaned[:19], fmt)
        except ValueError:
            continue
    return None
