# Guía de prueba PWA Market Test

## Objetivo

Validar si CeroCaos se siente como una libreta inteligente en forma de chat, no como una app financiera ni una app de tareas.

Pregunta central:

> ¿Una persona vuelve a usar esto más de un día para ordenar vida y dinero?

## A quién invitar

Invita 10–20 personas con vida diaria real, no solo gente técnica:

- estudiantes;
- personas que trabajan y manejan gastos pequeños;
- dueños de negocio pequeño;
- gente que olvida pagos;
- personas que usan notas de WhatsApp para organizarse.

## Guion de entrega

Mensaje sugerido:

> Estoy probando una app instalable llamada CeroCaos. Es como una libreta inteligente: escribes o hablas y te guarda gastos, tareas, recordatorios y notas. No hay pagos reales. Solo quiero saber si te sirve. Pruébala 7 días y deja feedback dentro de la app.

## Día 1

Pedir que hagan:

- crear usuario;
- registrar 2 gastos;
- registrar 1 ingreso;
- crear 1 tarea;
- crear 1 recordatorio;
- abrir dashboard;
- instalar la PWA.

## Día 2–3

Pedir uso libre. Revisar:

- mensajes por usuario;
- usuarios activos en 7 días;
- gastos/ingresos registrados;
- voz transcrita;
- dashboard abierto.

## Día 4–5

Pedir explícitamente que prueben voz:

- “gasté 5 en pan”;
- “recuérdame pagar internet mañana”;
- “mañana tengo que llamar al mecánico”.

## Día 6

Pedir feedback:

- utilidad;
- facilidad;
- si lo usarían por WhatsApp;
- si pagarían por app o WhatsApp;
- qué lo haría abandonarlo.

## Día 7

Exportar datos:

```powershell
python -m app.export_pilot
```

## Métricas de decisión

Señales verdes:

- 40%+ vuelve después del día 1;
- 30%+ usa voz o al menos la intenta;
- 50%+ registra gastos;
- 30%+ registra tareas o recordatorios;
- 30%+ abre dashboard;
- utilidad promedio ≥ 4/5;
- facilidad promedio ≥ 4/5;
- 20%+ muestra intención de pago.

Señales rojas:

- crean usuario y no vuelven;
- solo prueban ejemplos pero no registran cosas reales;
- no entienden para qué sirve;
- sienten que escribir es más trabajo que beneficio;
- nadie abre dashboard;
- nadie deja feedback.

## Decisión

Después de 7 días solo hay tres opciones:

1. **Vive:** hay uso repetido e intención de pago.
2. **Cambia:** gusta la idea, pero falla canal, voz, promesa o UX.
3. **Muere:** no hay hábito ni dolor suficiente.

