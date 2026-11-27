from dataclasses import dataclass, field
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class GridPilotConfig:
    """Configuration for GridPilot batch runs."""

    sheets_dir: Path = Path("sheets")
    processed_dir: Path = Path("sheets/processed")
    supported_extensions: tuple[str, ...] = (".xlsx", ".csv")

    # Candidate models ordered by preference; unavailable/retired models are skipped.
    candidate_models: List[str] = field(
        default_factory=lambda: [
            "gemini-2.5-flash",
            "gemini-2.5-pro",
        ]
    )
    max_retries_per_model: int = 2
    retry_backoff_seconds: float = 1.5

    # Standardized four-column audit output schema.
    output_columns: List[str] = field(
        default_factory=lambda: [
            "CDR",
            "Follow-up summary",
            "Status",
            "Dynamics",
        ]
    )
