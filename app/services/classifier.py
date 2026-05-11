from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

Intent = Literal["expense", "income", "task", "reminder", "note", "query", "unknown"]


@dataclass(frozen=True)
class Classification:
    intent: Intent
    confidence: float
    amount: float | None = None
    category: str | None = None
    due_hint: str | None = None
    clean_text: str = ""


_AMOUNT_RE = re.compile(
    r"(?<!\w)(?P<amount>\d+(?:[\.,]\d{1,2})?)\s*(?:usd|d[oó]lares?|\$|bucks|dolar(?:es)?|lucas?)?",
    flags=re.IGNORECASE,
)

EXPENSE_PATTERNS = (
    "gaste", "gasté", "gastamos", "gasto", "pague", "pagué", "pagamos", "compre", "compré", "compramos",
    "se fueron", "me cobro", "me cobró", "me costo", "me costó", "salio", "salió", "inverti", "invertí"
)
INCOME_PATTERNS = (
    "me pagaron", "me pago", "me pagó", "me depositaron", "depositaron", "deposito", "depósito", "cobre", "cobré",
    "entraron", "entro", "entró", "recibi", "recibí", "sueldo", "salario", "ingreso", "ingresó"
)
REMINDER_PATTERNS = (
    "recuerdame", "recuérdame", "recordarme", "recordatorio", "avisame", "avísame", "acuerdame", "acuérdame",
    "no olvidar",
)
TASK_PATTERNS = (
    "tengo que", "debo", "pendiente", "pendientes", "toca", "hacer", "llamar", "enviar", "revisar", "comprar", "terminar",
    "arreglar", "agendar", "pasar por", "ir a"
)
NOTE_PATTERNS = ("guarda esta idea", "guarda", "guardar", "anota que", "anota", "nota:", "apunta", "idea:")
QUERY_PATTERNS = (
    "resumen semanal", "resumen", "cuanto llevo gastado", "cuánto llevo gastado", "en que se fue mi plata",
    "en qué se fue mi plata", "que tengo pendiente", "qué tengo pendiente", "como voy esta semana",
    "cómo voy esta semana", "balance", "cuanto gaste", "cuánto gasté", "mis gastos", "mis pendientes",
)

CATEGORY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("comida", ("comida", "almuerzo", "cena", "desayuno", "restaurante", "restaurant", "pizza", "hamburguesa", "mercado", "arroz", "pan", "pollo", "carne", "verdura", "supermercado")),
    ("transporte", ("gasolina", "taxi", "bus", "uber", "peaje", "transporte", "moto", "carro", "pasaje")),
    ("servicios", ("luz", "agua", "internet", "telefono", "teléfono", "netflix", "spotify", "renta", "arriendo", "alquiler")),
    ("salud", ("medicina", "farmacia", "doctor", "medico", "médico", "consulta", "hospital")),
    ("educación", ("curso", "libro", "universidad", "clase", "estudio", "matricula", "matrícula")),
    ("hogar", ("casa", "cocina", "lavanderia", "lavandería", "mueble", "limpieza", "detergente")),
    ("ocio", ("cine", "juego", "salida", "bar", "discoteca", "viaje", "perfume")),
]

DUE_HINT_RE = re.compile(
    r"\b(hoy|manana|mañana|pasado manana|pasado mañana|lunes|martes|miercoles|miércoles|jueves|viernes|sabado|sábado|domingo|el\s+\d{1,2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?)\b",
    flags=re.IGNORECASE,
)


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")


def normalize_text(text: str) -> str:
    return " ".join(text.strip().split())


def canonical(text: str) -> str:
    return strip_accents(normalize_text(text).lower())


def contains_any(canon_text: str, patterns: tuple[str, ...]) -> bool:
    return any(strip_accents(pattern.lower()) in canon_text for pattern in patterns)


def extract_amount(text: str) -> float | None:
    matches = list(_AMOUNT_RE.finditer(text))
    if not matches:
        return None
    value = matches[-1].group("amount").replace(",", ".")
    try:
        amount = float(value)
    except ValueError:
        return None
    return amount if amount > 0 else None


def infer_category(text: str) -> str:
    t = canonical(text)
    for category, words in CATEGORY_KEYWORDS:
        if any(strip_accents(word.lower()) in t for word in words):
            return category
    return "general"


def extract_due_hint(text: str) -> str | None:
    match = DUE_HINT_RE.search(text)
    if not match:
        return None
    return match.group(0).lower()


def classify_message(text: str) -> Classification:
    cleaned = normalize_text(text)
    canon = canonical(cleaned)
    amount = extract_amount(cleaned)

    if contains_any(canon, INCOME_PATTERNS) and amount is not None:
        return Classification("income", 0.95, amount=amount, category="ingresos", clean_text=cleaned)

    if contains_any(canon, EXPENSE_PATTERNS) and amount is not None:
        return Classification("expense", 0.95, amount=amount, category=infer_category(cleaned), clean_text=cleaned)

    if contains_any(canon, QUERY_PATTERNS) or cleaned.endswith("?"):
        return Classification("query", 0.86, clean_text=cleaned)

    if contains_any(canon, REMINDER_PATTERNS):
        return Classification("reminder", 0.90, due_hint=extract_due_hint(cleaned), clean_text=cleaned)

    if contains_any(canon, NOTE_PATTERNS):
        return Classification("note", 0.84, clean_text=cleaned)

    if contains_any(canon, TASK_PATTERNS):
        return Classification("task", 0.80, due_hint=extract_due_hint(cleaned), clean_text=cleaned)

    return Classification("unknown", 0.35, clean_text=cleaned)
