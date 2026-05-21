"""Poll post helpers: option validation and vote percentages."""

from __future__ import annotations

from dataclasses import dataclass


MIN_POLL_OPTIONS = 2
MAX_POLL_OPTIONS = 4


@dataclass(frozen=True)
class PollOptionStats:
    option_id: int
    label: str
    position: int
    vote_count: int
    percent: float


def parse_poll_option_labels(form_values: list[str]) -> tuple[list[str] | None, str | None]:
    """Return cleaned labels (2–4) or (None, error_message)."""
    labels = [value.strip() for value in form_values if value and value.strip()]
    if len(labels) < MIN_POLL_OPTIONS:
        return None, f"Add at least {MIN_POLL_OPTIONS} poll options."
    if len(labels) > MAX_POLL_OPTIONS:
        return None, f"Polls can have at most {MAX_POLL_OPTIONS} options."
    if len(labels) != len(set(labels)):
        return None, "Poll options must be unique."
    return labels, None


def option_stats(
    options: list,
    vote_counts: dict[int, int],
) -> list[PollOptionStats]:
    total = sum(vote_counts.values())
    stats: list[PollOptionStats] = []
    for option in sorted(options, key=lambda item: item.position):
        count = vote_counts.get(option.id, 0)
        percent = round(100 * count / total, 1) if total else 0.0
        stats.append(
            PollOptionStats(
                option_id=option.id,
                label=option.label,
                position=option.position,
                vote_count=count,
                percent=percent,
            )
        )
    return stats
