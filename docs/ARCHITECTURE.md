# Arquitectura mínima

## Capas

- `app/main.py`: rutas web y API.
- `app/db.py`: SQLite, schema, identidad, ledger y utilidades.
- `app/services/classifier.py`: clasificador determinista en español.
- `app/services/assistant.py`: orquestación chat → clasificación → persistencia → respuesta.
- `app/services/analytics.py`: dashboard usuario y dashboard piloto.
- `app/services/pilot.py`: feedback e intención de upgrade.
- `app/export_pilot.py`: export CSV/JSON.
- `app/adapters/`: contratos/stubs para WhatsApp y pagos futuros.

## Tablas

- `users`
- `messages`
- `transactions`
- `tasks`
- `notes`
- `user_event_ledger`
- `feedback`
- `upgrade_intents`

## Separación demo/pilot

La tabla `users` contiene `mode` con valores `demo` o `pilot`. Todos los datos cuelgan de `user_id`. El reset demo borra solo usuarios `demo` y sus datos por cascada, y vuelve a crear `demo-user`. El dashboard piloto filtra solo `mode='pilot'`.

## Lo que deliberadamente no existe todavía

- WhatsApp real.
- Pagos reales.
- Login complejo.
- App móvil.
- Integración bancaria.
- OCR.
- Notificaciones push reales.

Este corte está diseñado para validar uso y pago, no para escalar antes de saber si hay producto.
