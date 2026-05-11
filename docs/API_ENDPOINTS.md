# API endpoints

## Usuarios

- `POST /api/users`: crea usuario piloto o demo.
- `GET /api/users?mode=pilot`: lista usuarios.

Campos clave:

- `display_name`
- `phone_or_alias`
- `currency`
- `main_goal`
- `preferred_input`: `escribir`, `hablar`, `ambos`
- `mode`: `pilot` o `demo`

## Chat

- `POST /api/chat/messages`

```json
{
  "user_id": "usr_x",
  "text": "gasté 12 en comida",
  "source": "pwa"
}
```

## Audio / voz

- `POST /api/audio/transcribe`

```json
{
  "user_id": "usr_x",
  "transcript": "gasté 18 en taxi",
  "source": "browser-speech"
}
```

Este endpoint no es decorativo: toma la transcripción y pasa por el mismo motor de clasificación/guardado del chat.

- `POST /api/audio/upload`

Acepta `multipart/form-data` con `user_id`, `transcript` y opcionalmente `audio`. En este corte, si no llega transcript, devuelve 422 porque no hay transcriptor backend pesado.

## Dashboard

- `GET /api/dashboard?user_id=usr_x`: dashboard del usuario con recomendaciones.
- `GET /api/pilot/dashboard`: métricas del piloto.
- `GET /api/summary?user_id=usr_x&period=semanal`: resumen natural.

## Feedback e intención de pago

- `POST /api/feedback`
- `POST /api/upgrade-intents`

## PWA

- `GET /static/manifest.webmanifest`
- `GET /sw.js`
- `GET /offline`

