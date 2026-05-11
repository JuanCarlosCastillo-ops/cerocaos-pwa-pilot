# Script de validación técnica

## Validar instalación

```powershell
python -m pytest -q
```

Resultado esperado:

```text
21 passed
```

## Validar export

```powershell
python -m app.export_pilot
```

Resultado esperado:

```text
Export generado en: exports/pilot_<timestamp>
```

La carpeta debe contener CSV y JSON de:

- users
- events
- messages
- transactions
- tasks
- notes
- feedback
- upgrade_intents

## Validar flujo manual

1. Abrir `/onboarding`.
2. Crear usuario piloto.
3. Enviar en `/chat`:

```text
Gasté 12 dólares en comida
Me pagaron 450
Recuérdame pagar la luz el viernes
Guarda esta idea: probar con 20 personas
Resumen semanal
```

4. Abrir `/dashboard`.
5. Abrir `/feedback` y guardar feedback.
6. Abrir `/upgrade` y hacer click en un plan.
7. Abrir `/pilot` y revisar métricas.
8. Exportar con `python -m app.export_pilot`.
