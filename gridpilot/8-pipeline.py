from pathlib import Path
from typing import List
from google import genai

from gridpilot.browser_capture import extract_signals, open_and_capture_record
from gridpilot.config import GridPilotConfig
from gridpilot.evaluator import evaluate_row_audit, filter_post_assignment_signals
from gridpilot.io_handler import discover_input_files, load_rows, parse_date_safe, save_rows


def _is_row_completed(row: dict, output_columns: List[str]) -> bool:
    return all(bool(str(row.get(col, "")).strip()) for col in output_columns)


def _audit_single_row(client: genai.Client, row: dict, config: GridPilotConfig) -> bool:
    record_url = str(row.get("RecordURL", row.get("URL", ""))).strip()
    assignment_str = str(row.get("AssignmentDate", row.get("AssignedDate", ""))).strip()
    assignment_dt = parse_date_safe(assignment_str)

    raw_text = open_and_capture_record(record_url)
    signals = extract_signals(raw_text)
    scoped_signals = filter_post_assignment_signals(signals, assignment_dt)

    audit_result = evaluate_row_audit(
        client=client,
        row=row,
        signals=scoped_signals,
        assignment_date_str=assignment_str,
        candidate_models=config.candidate_models,
        max_retries=config.max_retries_per_model,
        backoff_seconds=config.retry_backoff_seconds,
    )
    row.update(audit_result)
    return True


def run_file_two_pass(file_path: Path, client: genai.Client, config: GridPilotConfig) -> None:
    """Process one workbook using a 2-pass retry flow and per-row persistence."""
    rows = load_rows(file_path)
    if not rows:
        print(f"[SKIP] Empty sheet: {file_path.name}")
        return

    skipped_indices: List[int] = []

    # Pass 1: Primary run across incomplete rows.
    for idx, row in enumerate(rows):
        if _is_row_completed(row, config.output_columns):
            continue
        try:
            _audit_single_row(client, row, config)
            save_rows(file_path, rows, config.output_columns)
        except Exception as exc:
            print(f"[PASS 1 SKIP] {file_path.name} row {idx + 2}: {exc}")
            skipped_indices.append(idx)

    # Pass 2: Retry rows skipped during Pass 1.
    for idx in skipped_indices:
        row = rows[idx]
        if _is_row_completed(row, config.output_columns):
            continue
        try:
            _audit_single_row(client, row, config)
            save_rows(file_path, rows, config.output_columns)
        except Exception as exc:
            print(f"[PASS 2 FAIL] {file_path.name} row {idx + 2}: {exc}")


def run_gridpilot(config: GridPilotConfig = GridPilotConfig()) -> None:
    """Outer loop over sheets directory; inner 2-pass loop per file."""
    client = genai.Client()
    files = discover_input_files(config.sheets_dir, config.supported_extensions)

    if not files:
        print(f"No supported sheets found in {config.sheets_dir}")
        return

    for file_path in files:
        print(f"[FILE START] {file_path.name}")
        run_file_two_pass(file_path, client, config)
        print(f"[FILE DONE]  {file_path.name}")


if __name__ == "__main__":
    run_gridpilot()
