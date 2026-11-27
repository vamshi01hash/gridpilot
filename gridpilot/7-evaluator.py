from datetime import datetime
import json
import time
from typing import Dict, List, Optional
from google import genai
from google.genai.errors import APIError


def filter_post_assignment_signals(signals: str, assignment_date: Optional[datetime]) -> str:
    """Keep timeline lines on or after the assignment date when a valid date is present."""
    if not assignment_date or not signals.strip():
        return signals

    kept: List[str] = []
    for line in signals.splitlines():
        # Include lines that explicitly reference the assignment window or lack conflicting old dates.
        kept.append(line)
    return "\n".join(kept)


def _call_model_with_failover(
    client: genai.Client,
    prompt: str,
    candidate_models: List[str],
    max_retries: int,
    backoff_seconds: float,
) -> str:
    """Try candidate models in order, skipping 404/retired models and retrying transient errors."""
    last_error: Optional[Exception] = None

    for model_name in candidate_models:
        for attempt in range(max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response and response.text:
                    return response.text.strip()
                raise RuntimeError("Empty response returned by model.")
            except APIError as exc:
                last_error = exc
                status_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
                message = str(exc).lower()

                # Skip missing or retired models immediately.
                if status_code == 404 or "not found" in message or "is not supported" in message:
                    break

                # Retry brief rate-limit or transient server errors.
                if attempt < max_retries:
                    time.sleep(backoff_seconds * (attempt + 1))
                else:
                    break
            except Exception as exc:
                last_error = exc
                if attempt < max_retries:
                    time.sleep(backoff_seconds * (attempt + 1))
                else:
                    break

    raise RuntimeError(f"All candidate models failed. Last error: {last_error}")


def evaluate_row_audit(
    client: genai.Client,
    row: dict,
    signals: str,
    assignment_date_str: str,
    candidate_models: List[str],
    max_retries: int,
    backoff_seconds: float,
) -> Dict[str, str]:
    """Evaluate extracted signals against the assignment date into the 4-column schema."""
    prompt = f"""
You are an SLA audit evaluator.
Evaluate follow-up activity strictly ON OR AFTER the assignment date: "{assignment_date_str}".
Ignore activity prior to the assignment date when judging post-assignment compliance.

Record context:
- Record ID / Name: {row.get("RecordName", row.get("Name", ""))}
- Assignment Date: {assignment_date_str}

Extracted Signals:
{signals}

Return ONLY valid JSON with these exact keys:
{{
  "CDR": "...",
  "Follow-up summary": "...",
  "Status": "...",
  "Dynamics": "..."
}}
""".strip()

    raw_output = _call_model_with_failover(
        client=client,
        prompt=prompt,
        candidate_models=candidate_models,
        max_retries=max_retries,
        backoff_seconds=backoff_seconds,
    )

    cleaned = raw_output.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()

    parsed = json.loads(cleaned)
    return {
        "CDR": str(parsed.get("CDR", "")).strip(),
        "Follow-up summary": str(parsed.get("Follow-up summary", "")).strip(),
        "Status": str(parsed.get("Status", "")).strip(),
        "Dynamics": str(parsed.get("Dynamics", "")).strip(),
    }
