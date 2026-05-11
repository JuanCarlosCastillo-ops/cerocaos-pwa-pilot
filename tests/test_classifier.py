from app.services.classifier import classify_message


def test_natural_expense_phrases():
    examples = [
        ("Gasté 12 dólares en comida", "expense", 12, "comida"),
        ("Pagué 15 de internet", "expense", 15, "servicios"),
        ("Se fueron 30 en comida", "expense", 30, "comida"),
        ("Gastamos 22 en taxi", "expense", 22, "transporte"),
        ("Compré arroz 8", "expense", 8, "comida"),
        ("Me cobró 12", "expense", 12, "general"),
        ("Pagué la luz 18", "expense", 18, "servicios"),
        ("Gasté 5 en pan", "expense", 5, "comida"),
    ]
    for text, intent, amount, category in examples:
        result = classify_message(text)
        assert result.intent == intent, text
        assert result.amount == amount, text
        assert result.category == category, text


def test_natural_income_phrases():
    examples = [
        "Me pagaron 450",
        "Me depositaron 100",
        "Cobré 50",
        "Entraron 200",
        "Me pagó Juan 40",
        "Recibí 300 del trabajo",
    ]
    for text in examples:
        result = classify_message(text)
        assert result.intent == "income", text
        assert result.amount is not None and result.amount > 0


def test_task_and_reminder_phrases():
    assert classify_message("Mañana tengo que llamar al mecánico").intent == "task"
    assert classify_message("Toca pagar la luz").intent == "task"
    assert classify_message("No olvidar llamar").intent == "reminder"
    assert classify_message("Pendiente revisar la factura").intent == "task"
    assert classify_message("Recordarme comprar medicina").intent == "reminder"


def test_note_phrases():
    assert classify_message("Guarda esta idea: vender reportes").intent == "note"
    assert classify_message("Anota que debo hablar con Juan").intent == "note"
    assert classify_message("Nota: revisar el piloto").intent == "note"


def test_query_phrases():
    for text in [
        "Resumen semanal",
        "Cuánto llevo gastado",
        "En qué se fue mi plata",
        "Qué tengo pendiente",
        "Cómo voy esta semana",
    ]:
        assert classify_message(text).intent == "query", text
