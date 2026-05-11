# CeroCaos · Guion de piloto de 7 días

## Objetivo

Responder con datos, no con ilusión:

1. ¿La gente usaría un chat para organizar su vida y su dinero todos los días?
2. ¿Alguien pagaría una suscripción pequeña por eso?

## A quién invitar

Invita 10–20 personas con caos real y cotidiano:

- estudiantes que gastan sin control;
- trabajadores que cobran por mes/quincena;
- personas que olvidan pagos;
- familias/casas con compras y pendientes;
- pequeños negocios que mezclan gastos personales y negocio;
- personas que odian Excel y apps complejas.

Evita testers técnicos que solo quieren opinar. Necesitamos gente con dolor real.

## Cómo entregar acceso

1. Abre `http://127.0.0.1:8000/onboarding`.
2. Crea un usuario por persona.
3. Entrega su link de chat:

```text
http://127.0.0.1:8000/chat?user_id=<USER_ID>
```

En local todos prueban desde tu máquina/red. Para prueba remota se puede hostear después, pero este corte no depende de eso.

## Día 0 · Preparación

- Crea usuarios piloto.
- Explica la promesa en una frase:

> “Escribe tus gastos, ingresos, pendientes, recordatorios o notas como si fuera WhatsApp. El sistema lo organiza.”

No expliques tecnología. No vendas futuro. Solo pide uso real.

## Día 1 · Activación

Pide que escriban al menos 5 mensajes:

```text
Gasté 12 dólares en comida
Me pagaron 450
Mañana tengo que llamar al mecánico
Toca pagar la luz
Guarda esta idea: ordenar mis gastos de la semana
```

Métrica clave:

- usuarios con 5+ mensajes el primer día.

## Día 2 · Dinero

Pide 3 gastos y 1 ingreso real.

Mensajes sugeridos:

```text
Pagué 15 de internet
Se fueron 30 en comida
Compré arroz 8
Recibí 300 del trabajo
```

Métrica clave:

- gastos registrados;
- ingresos registrados;
- categorías útiles.

## Día 3 · Vida diaria

Pide pendientes y recordatorios.

```text
Pendiente revisar la factura
No olvidar llamar
Recordarme comprar medicina
Recuérdame pagar la luz el viernes
```

Métrica clave:

- tareas creadas;
- recordatorios creados.

## Día 4 · Resumen

Pide que consulten:

```text
Resumen semanal
Cuánto llevo gastado
En qué se fue mi plata
Qué tengo pendiente
Cómo voy esta semana
```

Métrica clave:

- resúmenes pedidos;
- si entienden el resumen sin explicación.

## Día 5 · Dashboard

Pide que abran su dashboard y respondan:

- ¿te muestra algo útil?
- ¿qué número miraste primero?
- ¿qué te confundió?

Métrica clave:

- dashboard_opened;
- utilidad percibida.

## Día 6 · Intención de pago

Pide que abran planes simulados y elijan el que considerarían pagar.

No cobres todavía. Solo mide intención.

Métrica clave:

- upgrade_clicked;
- plan seleccionado;
- precio aceptable.

## Día 7 · Feedback final

Pide que llenen feedback:

- utilidad 1–5;
- facilidad 1–5;
- si lo usarían por WhatsApp;
- si pagarían $2.99/mes;
- qué fue lo más útil;
- qué faltó;
- qué haría que lo abandonen.

Luego ejecuta:

```powershell
python -m app.export_pilot
```

## Decisión final

Se sigue si hay señales mínimas:

- 40%+ vuelve después del día 1;
- 30%+ registra gastos más de una vez;
- 20%+ pide resumen;
- 20%+ hace click en planes;
- feedback promedio utilidad >= 4;
- 30%+ dice que pagaría $2.99/mes.

Se mata o se rediseña si:

- lo usan solo por curiosidad el primer día;
- nadie pide resumen;
- nadie hace click en planes;
- la utilidad promedio baja de 3;
- la gente dice “esto ya lo hago fácil en WhatsApp/Notas/Excel”.

## Regla de oro

Durante el piloto no se agregan funciones nuevas. Solo se observa, se corrigen bugs críticos y se mide.
