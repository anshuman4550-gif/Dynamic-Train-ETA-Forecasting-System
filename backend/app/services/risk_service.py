"""Delay and congestion risk assessment service."""

from __future__ import annotations

from app.services.forecast_service import build_train_state, get_forecast


def _risk_level(
    predicted_delay: float,
    congestion: str,
    speed_restriction: int,
    unscheduled_stop: int,
) -> str:
    score = predicted_delay
    if congestion == "High":
        score += 8
    elif congestion == "Medium":
        score += 4
    if speed_restriction:
        score += 6
    if unscheduled_stop:
        score += 10

    if score >= 25:
        return "HIGH"
    if score >= 12:
        return "MEDIUM"
    return "LOW"


def get_risk_assessment(train_id: int) -> dict:
    """Compute discrete risk level from forecast and operational state."""
    forecast = get_forecast(train_id)
    state = build_train_state(train_id)

    predicted_delay = forecast["predicted_delay_minutes"]
    risk = _risk_level(
        predicted_delay,
        state.congestion_level,
        state.speed_restriction,
        state.unscheduled_stop,
    )

    summary = (
        f"Predicted delay {predicted_delay:.1f} min, congestion {state.congestion_level}, "
        f"trend {forecast['delay_trend']}. Risk: {risk}."
    )

    return {
        "train_id": train_id,
        "risk_level": risk,
        "delay_trend": forecast["delay_trend"],
        "summary": summary,
        "congestion_level": state.congestion_level,
        "predicted_delay_minutes": predicted_delay,
        "current_delay_minutes": state.current_delay_minutes,
    }


def compute_risk_from_state(forecast: dict, state_dict: dict) -> dict:
    predicted_delay = forecast["predicted_delay_minutes"]
    risk = _risk_level(
        predicted_delay,
        str(state_dict.get("congestion_level", "Low")),
        int(state_dict.get("speed_restriction", 0)),
        int(state_dict.get("unscheduled_stop", 0)),
    )
    return {
        "train_id": int(forecast["train_id"]),
        "risk_level": risk,
        "delay_trend": forecast["delay_trend"],
        "summary": (
            f"Predicted delay {predicted_delay:.1f} min, congestion "
            f"{state_dict.get('congestion_level', 'Low')}. Risk: {risk}."
        ),
        "congestion_level": str(state_dict.get("congestion_level", "Low")),
        "predicted_delay_minutes": predicted_delay,
        "current_delay_minutes": float(state_dict.get("current_delay_minutes", 0)),
    }
