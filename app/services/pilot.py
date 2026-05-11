from __future__ import annotations

from app import db
from app.services.plans import PLANS


def save_feedback(
    user_id: str,
    perceived_usefulness: int,
    ease_of_use: int,
    would_use_whatsapp: bool,
    would_pay_299: bool,
    most_useful: str,
    missing: str,
    abandonment_reason: str,
) -> dict:
    db.require_user(user_id)
    feedback_id = db.new_id("fbk")
    db.execute_write(
        """
        INSERT INTO feedback(
            feedback_id, user_id, perceived_usefulness, ease_of_use, would_use_whatsapp,
            would_pay_299, most_useful, missing, abandonment_reason, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            feedback_id,
            user_id,
            int(perceived_usefulness),
            int(ease_of_use),
            1 if would_use_whatsapp else 0,
            1 if would_pay_299 else 0,
            most_useful.strip(),
            missing.strip(),
            abandonment_reason.strip(),
            db.utc_now(),
        ),
    )
    db.log_event(user_id, "feedback_submitted", source="web", metadata={"would_pay_299": bool(would_pay_299)})
    return db.fetch_one("SELECT * FROM feedback WHERE feedback_id = ?", (feedback_id,)) or {}


def register_upgrade_intent(user_id: str, plan_selected: str, price_shown: float | None = None, source: str = "web") -> dict:
    db.require_user(user_id)
    if price_shown is None:
        price_shown = float(PLANS.get(plan_selected, PLANS["free"])["price"])
    upgrade_intent_id = db.new_id("upg")
    db.execute_write(
        """
        INSERT INTO upgrade_intents(upgrade_intent_id, user_id, plan_selected, price_shown, source, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (upgrade_intent_id, user_id, plan_selected, float(price_shown), source, db.utc_now()),
    )
    db.log_event(user_id, "upgrade_clicked", source=source, metadata={"plan_selected": plan_selected, "price_shown": price_shown})
    return db.fetch_one("SELECT * FROM upgrade_intents WHERE upgrade_intent_id = ?", (upgrade_intent_id,)) or {}
