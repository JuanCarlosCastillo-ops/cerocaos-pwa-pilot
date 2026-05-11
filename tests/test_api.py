from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app import db
from app.export_pilot import export_pilot
from app.main import app

client = TestClient(app)


def create_api_user(name: str = "Luis Piloto") -> dict:
    response = client.post(
        "/api/users",
        json={
            "display_name": name,
            "phone_or_alias": name.lower().replace(" ", "-"),
            "currency": "USD",
            "main_goal": "controlar gastos",
            "mode": "pilot",
            "monthly_budget": 300,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["user"]


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_minimal_real_user():
    user = create_api_user()
    assert user["user_id"].startswith("usr_")
    assert user["display_name"] == "Luis Piloto"
    assert user["phone_or_alias"] == "luis-piloto"
    assert user["mode"] == "pilot"


def test_onboarding_saves_currency_and_goal():
    response = client.post(
        "/api/users",
        json={
            "display_name": "Marta",
            "phone_or_alias": "marta",
            "currency": "EUR",
            "main_goal": "recordar pagos",
            "mode": "pilot",
            "monthly_budget": 500,
        },
    )
    assert response.status_code == 200
    user = response.json()["user"]
    assert user["currency"] == "EUR"
    assert user["main_goal"] == "recordar pagos"


def test_expense_message_is_classified_and_saved(pilot_user):
    response = client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Gasté 12 dólares en comida"})
    assert response.status_code == 200
    assert response.json()["intent"] == "expense"
    row = db.fetch_one("SELECT * FROM transactions WHERE user_id = ? AND kind = 'expense'", (pilot_user["user_id"],))
    assert row and row["amount"] == 12


def test_income_message_is_classified_and_saved(pilot_user):
    response = client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Me depositaron 100"})
    assert response.status_code == 200
    assert response.json()["intent"] == "income"
    row = db.fetch_one("SELECT * FROM transactions WHERE user_id = ? AND kind = 'income'", (pilot_user["user_id"],))
    assert row and row["amount"] == 100


def test_task_is_classified_and_saved(pilot_user):
    response = client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Mañana tengo que llamar al mecánico"})
    assert response.status_code == 200
    assert response.json()["intent"] == "task"
    row = db.fetch_one("SELECT * FROM tasks WHERE user_id = ? AND kind = 'task'", (pilot_user["user_id"],))
    assert row and "mecánico" in row["title"]


def test_reminder_is_classified_and_saved(pilot_user):
    response = client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Recuérdame pagar la luz el viernes"})
    assert response.status_code == 200
    assert response.json()["intent"] == "reminder"
    row = db.fetch_one("SELECT * FROM tasks WHERE user_id = ? AND kind = 'reminder'", (pilot_user["user_id"],))
    assert row and row["due_hint"] == "viernes"


def test_note_is_saved(pilot_user):
    response = client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Guarda esta idea: crear club de descuentos"})
    assert response.status_code == 200
    assert response.json()["intent"] == "note"
    row = db.fetch_one("SELECT * FROM notes WHERE user_id = ?", (pilot_user["user_id"],))
    assert row and "club" in row["body"]


def test_weekly_summary_works(pilot_user):
    client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Gasté 10 en pan"})
    response = client.get(f"/api/summary?user_id={pilot_user['user_id']}&period=semanal")
    assert response.status_code == 200
    assert "Resumen semanal" in response.json()["summary"]


def test_event_ledger_records_activity(pilot_user):
    client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Gasté 10 en pan"})
    events = db.fetch_all("SELECT event_type FROM user_event_ledger WHERE user_id = ?", (pilot_user["user_id"],))
    event_types = {row["event_type"] for row in events}
    assert "message_received" in event_types
    assert "expense_registered" in event_types


def test_pilot_dashboard_shows_activity(pilot_user):
    client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Gasté 10 en pan"})
    client.get(f"/api/dashboard?user_id={pilot_user['user_id']}")
    response = client.get("/api/pilot/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert data["users_total"] >= 1
    assert data["messages_total"] >= 1
    assert data["expenses_registered"] >= 1
    assert data["dashboard_opened"] >= 1


def test_feedback_is_saved(pilot_user):
    response = client.post(
        "/api/feedback",
        json={
            "user_id": pilot_user["user_id"],
            "perceived_usefulness": 5,
            "ease_of_use": 4,
            "would_use_whatsapp": True,
            "would_pay_299": True,
            "most_useful": "rapidez",
            "missing": "nada",
            "abandonment_reason": "si falla",
        },
    )
    assert response.status_code == 200
    row = db.fetch_one("SELECT * FROM feedback WHERE user_id = ?", (pilot_user["user_id"],))
    assert row and row["would_pay_299"] == 1


def test_upgrade_intent_is_saved(pilot_user):
    response = client.post(
        "/api/upgrade-intents",
        json={"user_id": pilot_user["user_id"], "plan_selected": "personal", "price_shown": 2.99, "source": "api"},
    )
    assert response.status_code == 200
    row = db.fetch_one("SELECT * FROM upgrade_intents WHERE user_id = ?", (pilot_user["user_id"],))
    assert row and row["plan_selected"] == "personal"


def test_export_generates_files(pilot_user, tmp_path: Path):
    client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Gasté 10 en pan"})
    export_dir = export_pilot(tmp_path)
    assert (export_dir / "users.csv").exists()
    assert (export_dir / "events.json").exists()
    data = json.loads((export_dir / "users.json").read_text(encoding="utf-8"))
    assert any(row["user_id"] == pilot_user["user_id"] for row in data)


def test_demo_does_not_contaminate_pilot(pilot_user):
    client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": "Gasté 10 en pan"})
    client.post("/api/chat/messages", json={"user_id": "demo-user", "text": "Gasté 99 en pizza"})
    before = db.fetch_one("SELECT COUNT(*) AS count FROM transactions WHERE user_id = ?", (pilot_user["user_id"],))["count"]
    response = client.post("/api/demo/reset")
    assert response.status_code == 200
    after = db.fetch_one("SELECT COUNT(*) AS count FROM transactions WHERE user_id = ?", (pilot_user["user_id"],))["count"]
    assert before == after == 1
    demo_rows = db.fetch_one("SELECT COUNT(*) AS count FROM transactions WHERE user_id = 'demo-user'")["count"]
    assert demo_rows == 0


def test_natural_spanish_phrases_classify_through_api(pilot_user):
    phrases = [
        ("se fueron 30 en comida", "expense"),
        ("gastamos 22 en taxi", "expense"),
        ("compré arroz 8", "expense"),
        ("me pagó Juan 40", "income"),
        ("pendiente revisar la factura", "task"),
        ("recordarme comprar medicina", "reminder"),
        ("nota: probar el piloto", "note"),
        ("cómo voy esta semana", "query"),
    ]
    for text, expected in phrases:
        response = client.post("/api/chat/messages", json={"user_id": pilot_user["user_id"], "text": text})
        assert response.status_code == 200, text
        assert response.json()["intent"] == expected, text


def test_pwa_assets_are_available():
    manifest = client.get('/static/manifest.webmanifest')
    assert manifest.status_code == 200
    data = manifest.json()
    assert data['name'] == 'CeroCaos'
    assert data['display'] == 'standalone'
    assert any(icon['sizes'] == '192x192' for icon in data['icons'])

    sw = client.get('/sw.js')
    assert sw.status_code == 200
    assert 'CACHE_NAME' in sw.text

    icon = client.get('/static/icons/icon-192.png')
    assert icon.status_code == 200
    assert icon.headers['content-type'] == 'image/png'


def test_onboarding_can_store_preferred_input():
    response = client.post(
        '/api/users',
        json={
            'display_name': 'Voz Piloto',
            'phone_or_alias': 'voz-piloto',
            'currency': 'USD',
            'main_goal': 'ordenar vida diaria',
            'preferred_input': 'hablar',
            'mode': 'pilot',
            'monthly_budget': 250,
        },
    )
    assert response.status_code == 200
    assert response.json()['user']['preferred_input'] == 'hablar'


def test_audio_transcript_creates_real_record(pilot_user):
    response = client.post(
        '/api/audio/transcribe',
        json={'user_id': pilot_user['user_id'], 'transcript': 'gasté 18 en taxi', 'source': 'browser-speech'},
    )
    assert response.status_code == 200
    data = response.json()
    assert data['result']['intent'] == 'expense'
    row = db.fetch_one("SELECT * FROM transactions WHERE user_id = ? AND source_message = 'gasté 18 en taxi'", (pilot_user['user_id'],))
    assert row and row['amount'] == 18
    events = {r['event_type'] for r in db.fetch_all('SELECT event_type FROM user_event_ledger WHERE user_id = ?', (pilot_user['user_id'],))}
    assert 'audio_transcribed' in events
    assert 'expense_registered' in events


def test_dashboard_contains_recommendations(pilot_user):
    client.post('/api/chat/messages', json={'user_id': pilot_user['user_id'], 'text': 'Recuérdame pagar la luz mañana'})
    response = client.get(f"/api/dashboard?user_id={pilot_user['user_id']}")
    assert response.status_code == 200
    recs = response.json()['recommendations']
    assert recs
    assert any(rec['type'] in {'pagos_proximos', 'registrar_ingreso', 'limite_semanal', 'prioridad_dia'} for rec in recs)


def test_render_deploy_artifacts_are_present_and_correct():
    root = Path(__file__).resolve().parents[1]
    render_yaml = (root / 'render.yaml').read_text(encoding='utf-8')
    deploy_doc = (root / 'DEPLOY_RENDER.md').read_text(encoding='utf-8')
    runtime = (root / 'runtime.txt').read_text(encoding='utf-8')

    assert 'type: web' in render_yaml
    assert 'env: python' in render_yaml
    assert 'plan: free' in render_yaml
    assert 'buildCommand: pip install -r requirements.txt' in render_yaml
    assert 'startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT' in render_yaml
    assert 'healthCheckPath: /health' in render_yaml
    assert 'APP_MODE' in render_yaml and 'pilot' in render_yaml
    assert 'DATABASE_PATH' in render_yaml
    assert 'uvicorn app.main:app --host 0.0.0.0 --port $PORT' in deploy_doc
    assert 'SQLite' in deploy_doc and 'Postgres' in deploy_doc
    assert runtime.startswith('python-3.12')


def test_service_worker_does_not_cache_api_responses_for_public_pilot():
    sw = client.get('/sw.js')
    assert sw.status_code == 200
    assert "url.pathname.startsWith('/api/')" in sw.text
    assert 'Network-first' in sw.text
    assert 'CACHE_NAME' in sw.text
