# GridPilot

Reference architecture for an automated, spreadsheet-driven SLA audit pipeline. It reads queues from `.xlsx` and `.csv` files, extracts record and timeline signals, evaluates post-assignment follow-up activity via the Gemini API, and writes structured audit results back to the spreadsheet.

> **Reference Scaffold Notice:** This repository is a sanitized reference implementation demonstrating the pipeline architecture and error-handling logic. It is not a drop-in production script and has not been executed end-to-end as packaged here.

## Architecture & Included Logic

- **Batch File Discovery:** Scans `sheets/` for `.xlsx` and `.csv` workbooks while ignoring temporary `~$` lock files.
- **Signal Extraction:** Filters raw interface text down to relevant timeline and status lines (keywords such as assignment, follow-up, call, email, status) to keep prompts lean.
- **Two-Pass Retry Flow:** Tracks rows that fail model evaluation or parsing during Pass 1 and re-attempts them automatically in Pass 2.
- **Automatic Model Failover:** Iterates through candidate Gemini models in priority order—skipping missing or retired models (`404`) immediately and retrying transient errors with exponential backoff.
- **Per-Row Persistence:** Saves progress after each completed row so partial runs are preserved if a session is interrupted.

## Reference Scope & Known Limitations

Before adapting this scaffold to a live workflow, note the following simplifications:

- **Stubbed Browser Capture:** `open_and_capture_record` currently reads directly from the system clipboard (`pyperclip`) rather than automating browser navigation. Replace it with your environment's window/UI navigation routine.
- **Prompt-Enforced Date Rule:** `filter_post_assignment_signals` passes extracted lines through without deterministic Python date filtering; the post-assignment date boundary is enforced via prompt instructions.
- **Full-Workbook Rewrites:** `save_rows` writes the updated DataFrame back to disk, which only reads the first sheet and may strip existing Excel formatting or formulas. Always run tests on file copies.
- **Save-Failure Edge Case:** If disk persistence fails after a row evaluates successfully, the row remains updated in memory and is skipped by Pass 2—meaning it will only persist if a subsequent row triggers a successful save.

## Repository Structure

```text
gridpilot/
├── README.md
├── requirements.txt
└── gridpilot/
    ├── __init__.py
    ├── config.py           # Model list, retry settings, and output schema
    ├── io_handler.py       # File discovery, loading, date parsing, and saving
    ├── browser_capture.py  # Clipboard capture stub and keyword signal filter
    ├── evaluator.py        # Gemini API client, model failover, and parsing
    └── pipeline.py         # Outer file loop and inner two-pass row runner
