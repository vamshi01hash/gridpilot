# GridPilot

Reference implementation of a spreadsheet-driven SLA audit pipeline. It reads rows from `.xlsx`/`.csv` files, reads text from the clipboard through a placeholder capture step (you supply the navigation), asks a Gemini model to evaluate follow-up activity against the assignment date, and writes a four-column audit (`CDR`, `Follow-up summary`, `Status`, `Dynamics`) back to the file.

## Status

This is a reference scaffold, not a finished tool. It has not been run end to end.

- **Browser capture is a placeholder.** `open_and_capture_record` does not navigate anywhere. It only reads whatever text is on the clipboard. Replace it with your own navigation and copy routine for your environment.
- **The assignment-date rule is requested from the model, not enforced in Python.** `filter_post_assignment_signals` currently keeps every line. The prompt asks the model to judge only activity on or after the assignment date.
- **Results are written by rewriting the workbook.** Formatting, formulas and extra sheets may be lost. Only the first sheet is read. Run it on copies.
- Adapt the capture step, the column names (`RecordURL`, `AssignmentDate`, `RecordName`) and the audit rules to your own workflow.

## What is included

- **Spreadsheet discovery:** finds `.xlsx`/`.csv` files in `sheets/` and ignores temporary `~$` lock files.
- **Signal filtering:** keeps lines containing keywords such as assignment, follow-up, call, email, status.
- **Two-pass retry:** rows whose evaluation fails (model or parsing errors) in the first pass are tried once more in a second pass. Known gap: if saving the file fails, the row is already marked complete in memory, so the second pass skips it and its result is only written if a later save succeeds.
- **Model failover:** tries candidate models in order, skips models reported as missing, and retries other errors with backoff.
- **Per-row saving:** attempts to write the file after each audited row. A failed save is not retried (see the gap above), so check the output after each run.

## Tools and stack

- Python
- `google-genai` (Gemini API)
- `pandas` and `openpyxl`
- `pyperclip`

## Setup

```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"
python -m gridpilot.pipeline
```

Requires Python 3.9 or newer. Put input sheets in `sheets/`.

## Data handling

Captured page text is sent to the Gemini API. Only use data you are allowed to send to a third-party service, and do not commit real sheets or keys. Page text is placed in the prompt as is, so treat record content as untrusted input.
