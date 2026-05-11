# CeroCaos PWA Market Test Cutover

**Promesa:** Escribe o habla. CeroCaos ordena tu vida y tu dinero.

Este corte convierte el piloto anterior en una **PWA mobile-first**, instalable y centrada en una experiencia tipo libreta/chat. No incluye WhatsApp oficial, pagos reales, banco, OCR ni app nativa. La meta es validar experiencia y hábito antes de meter infraestructura pesada.

## Qué trae

- FastAPI + SQLite.
- UI mobile-first tipo chat.
- Estilo vintage/libreta.
- Onboarding emocional mínimo.
- Usuarios piloto separados.
- Entrada por texto.
- Entrada por voz usando Web Speech API del navegador.
- Endpoint de audio/transcripción para validar flujo real.
- Clasificador español para gastos, ingresos, tareas, recordatorios, notas y consultas.
- Dashboard simple: dinero, pendientes, recordatorios, notas, resumen semanal y recomendaciones.
- Recomendaciones básicas: gasto alto, pagos próximos, tareas vencidas, límite semanal, ingresos faltantes y prioridad del día.
- PWA instalable: manifest, iconos, service worker y pantalla offline básica.
- Feedback e intención de pago.
- Export CSV/JSON del piloto.
- Tests automáticos.


## Deploy público recomendado: Render

Este corte ya trae `render.yaml` y `DEPLOY_RENDER.md` para publicar la PWA como web service en Render.

Start command oficial:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Variables mínimas en Render:

```text
APP_NAME=CeroCaos
APP_ENV=production
APP_MODE=pilot
DATABASE_PATH=data/cerocaos.sqlite3
DEFAULT_CURRENCY=USD
DEFAULT_USER_ID=demo-user
```

Advertencia fuerte: SQLite local en Render Free es efímero. Sirve para validar experiencia y mandar link, pero no para confiar datos de un piloto serio si el servicio reinicia, redeploya o se duerme. Si los testers lo usan, el siguiente paso técnico correcto es Render Postgres o un persistent disk en plan pagado.

Ver pasos exactos en:

```text
DEPLOY_RENDER.md
```

## Ejecutar en Windows PowerShell

```powershell
cd C:\AGENTES

Expand-Archive -LiteralPath .\cerocaos_pwa_market_test_cutover.zip -DestinationPath . -Force
cd .\cerocaos_pwa_market_test_cutover

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

python -m pytest -q

python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Abrir:

```text
http://127.0.0.1:8000
http://127.0.0.1:8000/onboarding
http://127.0.0.1:8000/chat
http://127.0.0.1:8000/dashboard
http://127.0.0.1:8000/pilot
http://127.0.0.1:8000/docs
```

## Probar por celular en la misma red

1. Ejecuta el servidor escuchando en red local:

```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

2. En Windows, mira tu IP local:

```powershell
ipconfig
```

3. Desde el celular conectado al mismo WiFi, abre:

```text
http://TU_IP_LOCAL:8000
```

Ejemplo:

```text
http://192.168.100.25:8000
```

4. En Chrome/Android, usa el menú `⋮` → **Agregar a pantalla principal** o acepta el prompt de instalación.

> Nota técnica: la voz usa `SpeechRecognition` del navegador. Funciona mejor en Chrome/Android. En navegadores sin soporte, la app permite escribir el mensaje.

## Exportar piloto

```powershell
python -m app.export_pilot
```

Genera:

```text
exports/pilot_<timestamp>/
```

con CSV y JSON para usuarios, eventos, mensajes, transacciones, tareas, notas, feedback e intención de upgrade.

## Mensajes de prueba

```text
Gasté 12 dólares en comida
Pagué la luz 18
Se fueron 30 en comida
Me pagaron 450
Me depositaron 100
Mañana tengo que llamar al mecánico
Recuérdame pagar la luz mañana
Guarda esta idea: vender reportes por suscripción
Resumen semanal
Cuánto llevo gastado
Qué tengo pendiente
```

## Criterio de cierre del market test

Se aprueba si una persona puede:

1. abrir el link en celular;
2. crear usuario;
3. escribir o hablar;
4. registrar gasto;
5. registrar tarea/recordatorio;
6. ver dashboard;
7. recibir una recomendación;
8. dejar feedback;
9. instalar la PWA como app.

