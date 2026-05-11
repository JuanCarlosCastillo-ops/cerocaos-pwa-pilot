# CeroCaos — Deploy público en Render

Objetivo: poner CeroCaos en la calle con un link público HTTPS para probar la PWA con 5–20 testers reales desde celular.

Este corte NO usa WhatsApp oficial, pagos reales, AWS, VPS, Docker ni infraestructura empresarial. Es un FastAPI web service simple en Render.

---

## 0. Qué se va a desplegar

- FastAPI sirviendo backend + PWA.
- UI mobile-first tipo chat.
- Onboarding público.
- Chat por texto.
- Voz por Web Speech API del navegador cuando el celular lo soporte.
- Dashboard simple.
- Feedback e intención de pago.
- Export CSV/JSON por comando.
- Modo `pilot` activo.

Comando de start esperado:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

---

## 1. Preparar repositorio

Render despliega desde GitHub/GitLab/Bitbucket.

En Windows PowerShell:

```powershell
cd C:\AGENTES

Expand-Archive -LiteralPath .\cerocaos_pwa_market_test_cutover_render.zip -DestinationPath . -Force
cd .\cerocaos_pwa_market_test_cutover_render

git init
git add .
git commit -m "CeroCaos PWA market test Render deploy"
```

Luego crea un repositorio en GitHub y sube:

```powershell
git branch -M main
git remote add origin https://github.com/TU_USUARIO/cerocaos-pwa-pilot.git
git push -u origin main
```

---

## 2. Deploy manual en Render

1. Entra a Render.
2. `New` → `Web Service`.
3. Conecta el repositorio de CeroCaos.
4. Runtime: `Python`.
5. Build command:

```bash
pip install -r requirements.txt
```

6. Start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

7. Health check path:

```text
/health
```

8. Environment variables:

```text
APP_NAME=CeroCaos
APP_ENV=production
APP_MODE=pilot
DATABASE_PATH=data/cerocaos.sqlite3
DEFAULT_CURRENCY=USD
DEFAULT_USER_ID=demo-user
```

9. Deploy.

Cuando termine, Render te dará un link parecido a:

```text
https://cerocaos-pwa-pilot.onrender.com
```

Ese es el link que puedes mandar a testers.

---

## 3. Deploy con `render.yaml`

Este ZIP trae un `render.yaml` en la raíz. Puedes usar Render Blueprints:

1. Sube el proyecto a GitHub.
2. En Render: `New` → `Blueprint`.
3. Conecta el repo.
4. Render leerá `render.yaml`.
5. Revisa que el servicio sea `cerocaos-pwa-pilot`.
6. Deploy Blueprint.

El blueprint usa:

```yaml
buildCommand: pip install -r requirements.txt
startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
healthCheckPath: /health
```

---

## 4. Rutas para validar después del deploy

Abre estas rutas en el celular:

```text
https://TU-SERVICIO.onrender.com/
https://TU-SERVICIO.onrender.com/onboarding
https://TU-SERVICIO.onrender.com/chat
https://TU-SERVICIO.onrender.com/dashboard
https://TU-SERVICIO.onrender.com/pilot
https://TU-SERVICIO.onrender.com/docs
https://TU-SERVICIO.onrender.com/health
```

Flujo mínimo:

1. Abre `/onboarding`.
2. Crea usuario con nombre, moneda, objetivo y preferencia de entrada.
3. Entra al chat.
4. Escribe: `Gasté 12 dólares en comida`.
5. Escribe: `Mañana tengo que llamar al mecánico`.
6. Prueba el botón de voz en Chrome/Android.
7. Abre dashboard.
8. Haz click en un plan.
9. Envía feedback.
10. Instala la PWA desde el navegador.

---

## 5. Persistencia de datos: punto crítico

Este corte usa SQLite por simplicidad.

En local funciona bien porque el archivo vive en:

```text
data/cerocaos.sqlite3
```

En Render Free, el filesystem del web service es efímero. Eso significa que la base SQLite local puede perderse cuando el servicio se reinicia, redeploya o se duerme.

Para un test visual rápido, SQLite en Render Free sirve.

Para un piloto serio de 7 días con datos que no se pueden perder, usa una de estas opciones:

### Opción A — Render Postgres

Ruta recomendada si 5–20 personas lo van a usar de verdad.

1. Crear una base Render Postgres.
2. Migrar la capa `app/db.py` de SQLite a Postgres.
3. Usar una variable:

```text
DATABASE_URL=postgresql://...
```

4. Mantener el mismo modelo de tablas:
   - users
   - user_event_ledger
   - messages
   - transactions
   - tasks
   - notes
   - feedback
   - upgrade_intents

Ventaja: datos persistentes y mejor ruta para producción.

### Opción B — Servicio pago con Persistent Disk

Ruta más simple si quieres seguir con SQLite unos días más.

1. Cambiar el plan del web service a pagado.
2. Adjuntar un persistent disk.
3. Montarlo en:

```text
/var/data
```

4. Cambiar variable:

```text
DATABASE_PATH=/var/data/cerocaos.sqlite3
```

Ventaja: menor cambio de código.
Desventaja: SQLite no es la ruta ideal si crece el uso concurrente.

---

## 6. Export del piloto en Render

Local:

```powershell
python -m app.export_pilot
```

En Render, puedes ejecutarlo desde una Shell del servicio si tu plan lo permite, o correrlo localmente contra una copia de la base.

Genera:

```text
exports/pilot_<timestamp>/
```

con CSV y JSON de:

- users
- user_event_ledger
- messages
- transactions
- tasks
- notes
- feedback
- upgrade_intents

---

## 7. Checklist de cierre público

Antes de mandar el link:

```powershell
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Validar local:

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/onboarding
http://127.0.0.1:8000/chat
```

Validar en Render:

```text
https://TU-SERVICIO.onrender.com/health
```

Debe responder algo como:

```json
{"status":"ok","app":"CeroCaos","env":"production","mode":"pilot"}
```

---

## 8. Mensaje para testers

Copia y pega:

```text
Estoy probando CeroCaos, una app simple para ordenar vida y dinero desde un chat.

Ábrela desde tu celular:
https://TU-SERVICIO.onrender.com

Prueba escribir o decir por voz cosas como:
- Gasté 12 dólares en comida
- Me pagaron 450
- Recuérdame pagar la luz mañana
- Mañana tengo que llamar al mecánico
- Resumen semanal

Después deja feedback dentro de la app.
No metas datos ultra sensibles todavía; es un piloto temprano.
```

---

## Veredicto técnico

Render es la ruta correcta para este corte porque pone la PWA bajo HTTPS público sin montar infraestructura pesada. El único punto serio es persistencia: SQLite en Free sirve para probar experiencia, pero no para confiar datos del piloto si el servicio puede reiniciarse. Si la gente lo usa, el siguiente movimiento no es más UI: es Postgres.
