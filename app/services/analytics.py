from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app import db


def _iso_days_ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def money_stats(user_id: str) -> dict[str, Any]:
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")
    week_start = _iso_days_ago(7)

    month_rows = db.fetch_all(
        """
        SELECT kind, COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ? AND created_at >= ?
        GROUP BY kind
        """,
        (user_id, month_start),
    )
    values = {row["kind"]: float(row["total"] or 0) for row in month_rows}
    income = values.get("income", 0.0)
    expenses = values.get("expense", 0.0)

    weekly_expenses_row = db.fetch_one(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ? AND kind = 'expense' AND created_at >= ?
        """,
        (user_id, week_start),
    )

    categories = db.fetch_all(
        """
        SELECT category, COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ? AND kind = 'expense' AND created_at >= ?
        GROUP BY category
        ORDER BY total DESC
        LIMIT 8
        """,
        (user_id, month_start),
    )

    user = db.fetch_one("SELECT monthly_budget, currency FROM users WHERE user_id = ?", (user_id,)) or {}
    budget = float(user.get("monthly_budget", 250.0))
    available = income - expenses
    budget_used_pct = (expenses / budget * 100) if budget else 0
    weekly_limit = budget / 4.33 if budget else 0

    return {
        "income_month": round(income, 2),
        "expenses_month": round(expenses, 2),
        "available_month": round(available, 2),
        "weekly_expenses": round(float((weekly_expenses_row or {}).get("total") or 0), 2),
        "weekly_limit": round(weekly_limit, 2),
        "budget": round(budget, 2),
        "budget_used_pct": round(budget_used_pct, 1),
        "currency": user.get("currency", "USD"),
        "categories": categories,
    }


def life_stats(user_id: str) -> dict[str, Any]:
    pending = db.fetch_all(
        """
        SELECT task_id, title, kind, due_hint, status, created_at
        FROM tasks
        WHERE user_id = ? AND status = 'pending'
        ORDER BY task_id DESC
        LIMIT 12
        """,
        (user_id,),
    )
    reminders = [row for row in pending if row.get("kind") == "reminder"]
    tasks = [row for row in pending if row.get("kind") == "task"]
    notes = db.fetch_all(
        """
        SELECT note_id, title, body, created_at
        FROM notes
        WHERE user_id = ?
        ORDER BY note_id DESC
        LIMIT 6
        """,
        (user_id,),
    )
    notes_count = db.fetch_one("SELECT COUNT(*) AS count FROM notes WHERE user_id = ?", (user_id,)) or {"count": 0}
    messages_count = db.fetch_one("SELECT COUNT(*) AS count FROM messages WHERE user_id = ?", (user_id,)) or {"count": 0}
    return {
        "pending_tasks": pending,
        "tasks": tasks,
        "reminders": reminders,
        "recent_notes": notes,
        "pending_count": len(pending),
        "tasks_count": len(tasks),
        "reminders_count": len(reminders),
        "notes_count": int(notes_count["count"]),
        "messages_count": int(messages_count["count"]),
    }


def recommendations_for_user(user_id: str) -> list[dict[str, str]]:
    payload_money = money_stats(user_id)
    payload_life = life_stats(user_id)
    currency = payload_money["currency"]
    recs: list[dict[str, str]] = []

    if payload_money["weekly_expenses"] > payload_money["weekly_limit"] and payload_money["weekly_limit"] > 0:
        recs.append({
            "type": "alerta_gasto_alto",
            "title": "Gasto semanal alto",
            "body": f"Esta semana vas en {currency} {payload_money['weekly_expenses']:.2f}. Tu límite sano sería cerca de {currency} {payload_money['weekly_limit']:.2f}.",
        })
    else:
        recs.append({
            "type": "limite_semanal",
            "title": "Límite semanal sugerido",
            "body": f"Para no romper tu presupuesto, intenta mantenerte cerca de {currency} {payload_money['weekly_limit']:.2f} por semana.",
        })

    payment_reminders = [r for r in payload_life["reminders"] if any(w in r["title"].lower() for w in ["pagar", "pago", "luz", "internet", "agua", "deuda"])]
    if payment_reminders:
        first = payment_reminders[0]
        recs.append({
            "type": "pagos_proximos",
            "title": "Pago próximo",
            "body": f"Tienes pendiente: {first['title']}{' · ' + first['due_hint'] if first.get('due_hint') else ''}.",
        })

    overdue_hints = {"ayer", "pasado", "vencido", "vencida"}
    overdue = [t for t in payload_life["pending_tasks"] if any(h in str(t.get("due_hint") or "").lower() for h in overdue_hints) or any(h in t["title"].lower() for h in overdue_hints)]
    if overdue:
        recs.append({"type": "tarea_vencida", "title": "Pendiente vencido", "body": f"Revisa primero: {overdue[0]['title']}."})

    if payload_money["income_month"] <= 0:
        recs.append({
            "type": "registrar_ingreso",
            "title": "Falta registrar ingresos",
            "body": "Registra al menos tu ingreso principal para que el saldo y las alertas tengan sentido.",
        })

    if payload_life["pending_tasks"]:
        first_task = payload_life["pending_tasks"][0]
        recs.append({
            "type": "prioridad_dia",
            "title": "Prioridad del día",
            "body": f"Empieza por esto: {first_task['title']}. Si ya lo hiciste, márcalo fuera del piloto manualmente o ignóralo.",
        })
    else:
        recs.append({
            "type": "prioridad_dia",
            "title": "Prioridad del día",
            "body": "Hoy no tienes pendientes registrados. Escribe una tarea o recordatorio para que CeroCaos te ayude a ordenar el día.",
        })

    return recs[:6]


def dashboard_payload(user_id: str) -> dict[str, Any]:
    money = money_stats(user_id)
    life = life_stats(user_id)
    user = db.get_user(user_id) or {}
    status = "ordenado"
    if money["budget_used_pct"] >= 90 or life["pending_count"] >= 8:
        status = "alerta"
    if money["budget_used_pct"] >= 110 or life["pending_count"] >= 15:
        status = "caos"
    return {"user": user, "money": money, "life": life, "status": status, "recommendations": recommendations_for_user(user_id)}


def natural_summary(user_id: str, period: str = "semanal") -> str:
    payload = dashboard_payload(user_id)
    money = payload["money"]
    life = payload["life"]
    currency = money["currency"]
    top_categories = money["categories"][:3]
    if top_categories:
        top_text = ", ".join(f"{row['category']} {currency} {float(row['total']):.2f}" for row in top_categories)
    else:
        top_text = "todavía no hay categorías fuertes"

    return (
        f"Resumen {period}: gastaste {currency} {money['weekly_expenses']:.2f} en los últimos 7 días. "
        f"En el mes llevas ingresos por {currency} {money['income_month']:.2f}, gastos por {currency} {money['expenses_month']:.2f} "
        f"y saldo registrado de {currency} {money['available_month']:.2f}. "
        f"Tu presupuesto mensual usado va en {money['budget_used_pct']:.1f}%. "
        f"Categorías principales: {top_text}. "
        f"Tienes {life['pending_count']} pendientes activos. Estado general: {payload['status']}."
    )


def _count(query: str, params: tuple[Any, ...] = ()) -> int:
    row = db.fetch_one(query, params) or {"count": 0}
    return int(row.get("count") or 0)


def pilot_dashboard_payload() -> dict[str, Any]:
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")
    seven_days_ago = _iso_days_ago(7)

    total_users = _count("SELECT COUNT(*) AS count FROM users WHERE mode = 'pilot'")
    active_today = _count("SELECT COUNT(*) AS count FROM users WHERE mode = 'pilot' AND last_active_at >= ?", (today_start,))
    active_7d = _count("SELECT COUNT(*) AS count FROM users WHERE mode = 'pilot' AND last_active_at >= ?", (seven_days_ago,))
    messages_total = _count("SELECT COUNT(*) AS count FROM messages m JOIN users u ON u.user_id=m.user_id WHERE u.mode='pilot'")

    events = db.fetch_all(
        """
        SELECT e.event_type, COUNT(*) AS count
        FROM user_event_ledger e
        JOIN users u ON u.user_id = e.user_id
        WHERE u.mode = 'pilot'
        GROUP BY e.event_type
        """
    )
    by_event = {row["event_type"]: int(row["count"]) for row in events}

    feedback_row = db.fetch_one(
        """
        SELECT
            AVG(perceived_usefulness) AS avg_usefulness,
            AVG(ease_of_use) AS avg_ease,
            AVG(would_pay_299) AS pay_intent,
            AVG(would_use_whatsapp) AS whatsapp_intent,
            COUNT(*) AS count
        FROM feedback f
        JOIN users u ON u.user_id = f.user_id
        WHERE u.mode = 'pilot'
        """
    ) or {}

    returned_after_day_1 = _count(
        """
        SELECT COUNT(DISTINCT u.user_id) AS count
        FROM users u
        JOIN user_event_ledger e ON e.user_id = u.user_id
        WHERE u.mode = 'pilot'
          AND e.created_at >= datetime(u.created_at, '+1 day')
        """
    )

    users_5_messages_day1 = _count(
        """
        SELECT COUNT(*) AS count
        FROM (
            SELECT u.user_id
            FROM users u
            JOIN messages m ON m.user_id = u.user_id
            WHERE u.mode = 'pilot'
              AND m.created_at < datetime(u.created_at, '+1 day')
            GROUP BY u.user_id
            HAVING COUNT(*) >= 5
        )
        """
    )

    messages_per_user = round(messages_total / total_users, 2) if total_users else 0.0

    return {
        "users_total": total_users,
        "active_today": active_today,
        "active_7d": active_7d,
        "messages_total": messages_total,
        "messages_per_user": messages_per_user,
        "expenses_registered": by_event.get("expense_registered", 0),
        "income_registered": by_event.get("income_registered", 0),
        "tasks_created": by_event.get("task_registered", 0),
        "reminders_created": by_event.get("reminder_registered", 0),
        "notes_saved": by_event.get("note_registered", 0),
        "summaries_requested": by_event.get("summary_requested", 0),
        "dashboard_opened": by_event.get("dashboard_opened", 0),
        "audio_transcribed": by_event.get("audio_transcribed", 0),
        "upgrade_clicks": by_event.get("upgrade_clicked", 0),
        "feedback_count": int(feedback_row.get("count") or 0),
        "feedback_avg_usefulness": round(float(feedback_row.get("avg_usefulness") or 0), 2),
        "feedback_avg_ease": round(float(feedback_row.get("avg_ease") or 0), 2),
        "payment_intent_pct": round(float(feedback_row.get("pay_intent") or 0) * 100, 1),
        "whatsapp_intent_pct": round(float(feedback_row.get("whatsapp_intent") or 0) * 100, 1),
        "returned_after_day_1": returned_after_day_1,
        "users_5_messages_day1": users_5_messages_day1,
    }
