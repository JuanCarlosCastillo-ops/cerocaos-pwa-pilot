# Deploy instructions

La ruta oficial de este corte es Render. Ver el archivo raíz:

```text
DEPLOY_RENDER.md
```

## Local en red WiFi

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Abrir desde celular en la misma red:

```text
http://TU_IP_LOCAL:8000
```

## Público para testers

Render Web Service:

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Variables mínimas:

```text
APP_NAME=CeroCaos
APP_ENV=production
APP_MODE=pilot
DATABASE_PATH=data/cerocaos.sqlite3
DEFAULT_CURRENCY=USD
DEFAULT_USER_ID=demo-user
```

Advertencia: SQLite en Render Free no debe tratarse como persistencia confiable. Para piloto serio, mover a Render Postgres o usar persistent disk en plan pagado.
