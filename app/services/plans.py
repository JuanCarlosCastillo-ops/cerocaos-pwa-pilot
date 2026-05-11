from __future__ import annotations

PLANS = {
    "free": {
        "name": "Free",
        "price": 0,
        "limit": 30,
        "features": ["30 registros/mes", "gastos básicos", "tareas básicas", "resumen semanal simple"],
    },
    "personal": {
        "name": "Personal",
        "price": 2.99,
        "limit": None,
        "features": ["registros ilimitados", "resumen diario", "alertas de gasto", "recordatorios ilimitados"],
    },
    "family": {
        "name": "Familiar",
        "price": 5.99,
        "limit": None,
        "features": ["2 a 5 miembros", "gastos compartidos", "tareas familiares", "compras y vencimientos"],
    },
    "pro": {
        "name": "Pro",
        "price": 9.99,
        "limit": None,
        "features": ["reportes avanzados", "exportación PDF/Excel", "metas", "prioridad"],
    },
}


def get_plan(plan_id: str) -> dict:
    return PLANS.get(plan_id, PLANS["free"])
