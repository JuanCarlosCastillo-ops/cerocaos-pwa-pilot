from __future__ import annotations

from app import db
from app.core.config import settings
from app.services.analytics import natural_summary
from app.services.classifier import Classification, classify_message


def _save_message(user_id: str, raw_text: str, cls: Classification, reply: str, source: str) -> int:
    return db.execute(
        """
        INSERT INTO messages(user_id, raw_text, intent, assistant_reply, confidence, source, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, raw_text, cls.intent, reply, cls.confidence, source, db.utc_now()),
    )


def handle_message(text: str, user_id: str | None = None, source: str = "web") -> dict:
    user = db.require_user(user_id or settings.default_user_id)
    uid = user["user_id"]
    currency = user.get("currency") or settings.default_currency
    cls = classify_message(text)

    db.log_event(uid, "message_received", source=source, metadata={"text_length": len(text)})

    if cls.intent in {"expense", "income"} and cls.amount is not None:
        kind = cls.intent
        category = cls.category or "general"
        db.execute(
            """
            INSERT INTO transactions(user_id, kind, amount, currency, category, description, source_message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (uid, kind, float(cls.amount), currency, category, cls.clean_text, text, db.utc_now()),
        )
        db.log_event(uid, f"{kind}_registered", source=source, metadata={"amount": cls.amount, "category": category})
        verb = "gasto" if kind == "expense" else "ingreso"
        reply = f"Registré {verb} de {currency} {cls.amount:.2f} en categoría '{category}'."

    elif cls.intent in {"task", "reminder"}:
        title = cls.clean_text
        db.execute(
            """
            INSERT INTO tasks(user_id, title, kind, due_hint, status, source_message, created_at)
            VALUES (?, ?, ?, ?, 'pending', ?, ?)
            """,
            (uid, title, cls.intent, cls.due_hint, text, db.utc_now()),
        )
        db.log_event(uid, f"{cls.intent}_registered", source=source, metadata={"due_hint": cls.due_hint})
        label = "recordatorio" if cls.intent == "reminder" else "tarea"
        due = f" para {cls.due_hint}" if cls.due_hint else ""
        reply = f"Listo. Guardé este {label}{due}: {title}"

    elif cls.intent == "note":
        body = cls.clean_text
        title = body[:60] + ("..." if len(body) > 60 else "")
        db.execute(
            """
            INSERT INTO notes(user_id, title, body, source_message, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (uid, title, body, text, db.utc_now()),
        )
        db.log_event(uid, "note_registered", source=source, metadata={"title": title})
        reply = "Nota guardada. La dejé registrada para que no se pierda."

    elif cls.intent == "query":
        lowered = cls.clean_text.lower()
        if any(word in lowered for word in ["resumen", "balance", "gast", "cuánto", "cuanto", "plata", "semana"]):
            reply = natural_summary(uid, "semanal")
            db.log_event(uid, "summary_requested", source=source, metadata={"period": "semanal"})
        elif "tarea" in lowered or "pendiente" in lowered:
            rows = db.fetch_all(
                "SELECT title, due_hint FROM tasks WHERE user_id = ? AND status = 'pending' ORDER BY task_id DESC LIMIT 8",
                (uid,),
            )
            if not rows:
                reply = "No tienes pendientes activos registrados."
            else:
                items = "; ".join(f"{row['title']}{' (' + row['due_hint'] + ')' if row['due_hint'] else ''}" for row in rows)
                reply = f"Pendientes activos: {items}"
            db.log_event(uid, "summary_requested", source=source, metadata={"period": "pendientes"})
        else:
            reply = natural_summary(uid, "semanal")
            db.log_event(uid, "summary_requested", source=source, metadata={"period": "semanal"})

    else:
        reply = (
            "No lo clasifiqué con seguridad. Puedes escribir algo como: "
            "'Gasté 12 en comida', 'Me pagaron 450', 'Recuérdame pagar la luz el viernes' o 'Resumen semanal'."
        )

    message_id = _save_message(uid, text, cls, reply, source)
    return {
        "message_id": message_id,
        "user_id": uid,
        "intent": cls.intent,
        "confidence": cls.confidence,
        "amount": cls.amount,
        "category": cls.category,
        "due_hint": cls.due_hint,
        "reply": reply,
    }
