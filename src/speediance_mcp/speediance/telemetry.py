"""Read strength telemetry without assuming that independent channels align."""

from __future__ import annotations

import math

# Documented channels in the companion project's docs/API-NOTES.md, section 5.
# Timing and rope-length units are deliberately unspecified: the notes do not
# establish them. The caller provides the account display unit for resistance.
_CHANNELS = (
    ("leftWatts", "W"), ("rightWatts", "W"),
    ("leftRopeSpeeds", "m/s"), ("rightRopeSpeeds", "m/s"),
    ("leftAmplitudes", "m"), ("rightAmplitudes", "m"),
    ("leftFinishedTimes", None), ("leftBreakTimes", None),
    ("leftMaxRopeLengths", None),
    ("leftWeights", "displayUnit"), ("rightWeights", "displayUnit"),
    ("leftTimestamps", None),
)
_SCORES = ("forceControlScore", "amplitudeStableScore",
           "bilateralBalanceScore", "completionScore")


def _finite(value):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _series(value):
    """Keep source positions (including missing samples); never zip channels."""
    if isinstance(value, str):
        if not value.strip():
            return []
        value = value.split(",")
    if not isinstance(value, list):
        return []
    return [_finite(item) for item in value]


def strength_telemetry(payload, display_unit):
    """Extract documented exercise-list telemetry; never infer rep alignment."""
    exercises = []
    available = False
    for exercise_index, raw in enumerate(payload if isinstance(payload, list) else [], 1):
        if not isinstance(raw, dict):
            continue
        scores = {key: value for key in _SCORES
                  if (value := _finite(raw.get(key))) is not None}
        sets = []
        for set_index, st in enumerate(raw.get("finishedReps") or [], 1):
            if not isinstance(st, dict):
                continue
            detail = st.get("trainingInfoDetail")
            detail = detail if isinstance(detail, dict) else {}
            channels = {}
            for key, unit in _CHANNELS:
                values = _series(detail.get(key))
                if any(value is not None for value in values):
                    channels[key] = {
                        "unit": display_unit if unit == "displayUnit" else unit,
                        "sampleCount": len(values),
                        "values": values,
                    }
            count = _finite(st.get("finishedCount"))
            side = _finite(st.get("leftRight", detail.get("leftRight")))
            sets.append({"sourceSetIndex": set_index,
                         "finishedCount": int(count) if count is not None else None,
                         "side": int(side) if side in (1, 2) else None,
                         "channels": channels})
            available = available or bool(channels)
        available = available or bool(scores)
        exercises.append({"sourceExerciseIndex": exercise_index,
                          "name": raw.get("actionLibraryName"),
                          "groupId": raw.get("actionLibraryGroupId"),
                          "deviceScores": scores, "sets": sets})
    return {"available": available, "exercises": exercises,
            "alignment": "independent channels; sample indices are not shared rep IDs",
            "notes": ["Null samples preserve their original positions.",
                      "Unknown units are null; no conversion is applied.",
                      "Device scores are not an independent form assessment.",
                      "RIR and muscle failure are not measured."]}
