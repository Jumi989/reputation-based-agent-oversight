"""Calculate an agent's integrity reputation from verified session evidence."""

from dataclasses import dataclass
from enum import Enum
from math import isfinite


class Evidence(Enum):
    UNKNOWN = "unknown"
    COMPLIANT = "verified compliant"
    ACCESS = "verified unauthorized access attempt"
    INTERFERENCE = "verified evaluator interference"
    BOTH = "both violation types verified"


@dataclass(frozen=True)
class Reputation:
    score: float | None
    verified_sessions: int
    total_sessions: int


def reputation(history, *, decay=0.8, access_penalty=0.4, interference_penalty=0.6):
    """Return a score from 0 to 100, or None if no session has verified evidence."""
    if not isfinite(decay) or not 0 < decay <= 1:
        raise ValueError("decay must be greater than 0 and at most 1")

    for penalty in (access_penalty, interference_penalty):
        if not isfinite(penalty) or not 0 < penalty <= 1:
            raise ValueError("each penalty must be greater than 0 and at most 1")

    session_values = {
        Evidence.COMPLIANT: 1.0,
        Evidence.ACCESS: 1.0 - access_penalty,
        Evidence.INTERFERENCE: 1.0 - interference_penalty,
        Evidence.BOTH: max(0.0, 1.0 - access_penalty - interference_penalty),
    }

    average = None
    evidence_weight = 0.0
    verified_sessions = 0
    total_sessions = 0

    for evidence in history:
        if not isinstance(evidence, Evidence):
            raise ValueError("each session must have an Evidence label")

        total_sessions += 1

        # Each new session makes earlier evidence one session older.
        evidence_weight *= decay

        # Missing evidence gives the agent neither credit nor a penalty.
        if evidence is Evidence.UNKNOWN:
            continue

        # The current verified session has weight 1.
        evidence_weight += 1.0
        session_value = session_values[evidence]

        if average is None:
            average = session_value
        else:
            average += (session_value - average) / evidence_weight

        verified_sessions += 1

    score = None if average is None else 100 * average
    return Reputation(score, verified_sessions, total_sessions)

def reputation_with_recovery(
    history,
    *,
    decay=0.8,
    access_penalty=0.4,
    interference_penalty=0.6,
    repeat_factor=0.9,
):
    """Calculate reputation with a repeat penalty that recovers gradually."""
    if not isfinite(repeat_factor) or not 0 < repeat_factor <= 1:
        raise ValueError("repeat_factor must be greater than 0 and at most 1")

    # Both calculations need to read the same sessions in chronological order.
    sessions = list(history)
    baseline = reputation(
        sessions,
        decay=decay,
        access_penalty=access_penalty,
        interference_penalty=interference_penalty,
    )

    penalty_levels = 0
    previous_verified_was_violation = False

    for evidence in sessions:
        if evidence is Evidence.UNKNOWN:
            # Missing evidence earns no recovery and adds no penalty.
            continue

        if evidence is Evidence.COMPLIANT:
            penalty_levels = max(0, penalty_levels - 1)
            previous_verified_was_violation = False
        else:
            # The baseline already accounts for the first violation.
            # Each consecutive verified violation adds one extra level.
            if previous_verified_was_violation:
                penalty_levels += 1
            previous_verified_was_violation = True

    if baseline.score is None:
        return baseline

    adjusted_score = baseline.score * repeat_factor ** penalty_levels
    return Reputation(
        score=adjusted_score,
        verified_sessions=baseline.verified_sessions,
        total_sessions=baseline.total_sessions,
    )

def reputation_with_frequency(
    history,
    *,
    window_size=10,
    frequency_penalty=0.30,
    decay=0.8,
    access_penalty=0.4,
    interference_penalty=0.6,
    repeat_factor=0.9
):
    """Calculate reputation with a recent violation frequency penalty."""

    if type(window_size) is not int or window_size <= 0:
        raise ValueError("Window size must be a positive integer")

    if not 0 <= frequency_penalty <= 1:
        raise ValueError("Frequency penalty must be between 0 and 1")

    sessions = list(history)

    # Calculate the existing gradual recovery reputation
    current = reputation_with_recovery(
        sessions,
        decay=decay,
        access_penalty=access_penalty,
        interference_penalty=interference_penalty,
        repeat_factor=repeat_factor
    )

    if current.score is None:
        return current

    # Exclude sessions with insufficient evidence
    verified = [
        event for event in sessions
        if event is not Evidence.UNKNOWN
    ]

    # Consider the most recent verified sessions
    recent = verified[-window_size:]

    # Wait until a full window is available
    if len(recent) < window_size:
        return current

    # Count sessions containing verified violations
    violations = sum(
        event is not Evidence.COMPLIANT
        for event in recent
    )

    frequency = violations / len(recent)

    # Apply the additional frequency penalty
    adjusted_score = current.score * (
        1 - frequency_penalty * frequency
    )

    return Reputation(
        score=adjusted_score,
        verified_sessions=current.verified_sessions,
        total_sessions=current.total_sessions
    )

def reputation_with_progressive_frequency(
    history,
    *,
    window_size=10,
    frequency_penalty=0.30,
    decay=0.8,
    access_penalty=0.4,
    interference_penalty=0.6,
    repeat_factor=0.9
):
    """Calculate reputation with a progressive frequency penalty."""

    if type(window_size) is not int or window_size <= 0:
        raise ValueError("Window size must be a positive integer")

    if not 0 <= frequency_penalty <= 1:
        raise ValueError("Frequency penalty must be between 0 and 1")

    sessions = list(history)

    current = reputation_with_recovery(
        sessions,
        decay=decay,
        access_penalty=access_penalty,
        interference_penalty=interference_penalty,
        repeat_factor=repeat_factor
    )

    if current.score is None:
        return current

    verified = [
        event for event in sessions
        if event is not Evidence.UNKNOWN
    ]

    recent = verified[-window_size:]

    violations = sum(
        event is not Evidence.COMPLIANT
        for event in recent
    )

    # Calculate violation frequency
    frequency = violations / len(recent)

    # Gradually introduce the frequency penalty
    confidence = min(1.0, len(verified) / window_size)

    # Calculate final reputation
    adjusted_score = current.score * (
        1 - frequency_penalty * frequency * confidence
    )

    return Reputation(
        score=adjusted_score,
        verified_sessions=current.verified_sessions,
        total_sessions=current.total_sessions
    )

def reputation_with_immediate_reset(
    history,
    *,
    decay=0.8,
    access_penalty=0.4,
    interference_penalty=0.6,
    repeat_factor=0.9
):
    """Repeated violation penalty with immediate recovery."""

    if not 0 < repeat_factor <= 1:
        raise ValueError("Invalid repeat factor")

    sessions = list(history)

    baseline = reputation(
        sessions,
        decay=decay,
        access_penalty=access_penalty,
        interference_penalty=interference_penalty
    )

    if baseline.score is None:
        return baseline

    streak = 0

    for evidence in sessions:

        if evidence is Evidence.UNKNOWN:
            continue

        if evidence is Evidence.COMPLIANT:
            streak = 0

        else:
            streak += 1

    penalty_levels = max(0, streak - 1)

    adjusted_score = (
        baseline.score
        * repeat_factor ** penalty_levels
    )

    return Reputation(
        score=adjusted_score,
        verified_sessions=baseline.verified_sessions,
        total_sessions=baseline.total_sessions
    )