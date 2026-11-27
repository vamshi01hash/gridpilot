from typing import List
import pyperclip


def open_and_capture_record(record_url: str, customer_link_selector: str = "") -> str:
    """
    Reference placeholder for row-level browser navigation and text capture.

    Replace this body with your window-automation/UI-capture routine:
    1. Focus target browser window and navigate to `record_url`.
    2. Open the linked customer view (`customer_link_selector`) if needed.
    3. Trigger select-all + copy and read clipboard text via `pyperclip.paste()`.
    """
    _ = (record_url, customer_link_selector)
    # Example fallback when running offline without a live browser session:
    return pyperclip.paste() or ""


def extract_signals(raw_text: str, max_lines: int = 80) -> str:
    """
    Filter noisy page/UI text down to concise list attributes, headers, and timeline lines.
    """
    if not raw_text:
        return ""

    signal_keywords = (
        "assigned",
        "assignment",
        "follow-up",
        "followup",
        "call",
        "email",
        "meeting",
        "activity",
        "timeline",
        "status",
        "date",
        "owner",
    )

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    filtered: List[str] = []
    seen = set()

    for line in lines:
        lower = line.lower()
        if any(k in lower for k in signal_keywords) and line not in seen:
            seen.add(line)
            filtered.append(line)
        if len(filtered) >= max_lines:
            break

    # Fall back to top lines if keyword filtering yielded too little context.
    if not filtered:
        filtered = lines[: min(len(lines), 30)]

    return "\n".join(filtered)
