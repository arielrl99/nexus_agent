---
name: nexus-check
description: Ejecuta verificaciones repetibles del proyecto Nexus (pruebas, calidad y comprobaciones de integración autorizadas) y resume los fallos.
---

# Verificar Nexus

Cuando el usuario pida comprobar si Nexus funciona, ejecuta las verificaciones desde la raíz del proyecto. No afirmes que la aplicación está completamente libre de errores: informa exactamente qué perfiles y comandos pasaron.

## Perfiles

- **smoke**: `python -m pytest -q`. Es rápido, local y no llama a modelos ni consume tokens.
- **standard** (por defecto): ejecuta `python -m pytest -ra` y después `python -m ruff check .` si Ruff está instalado. Informa si alguna herramienta opcional falta; no ocultes el resultado.
- **full**: además de standard, ejecuta las verificaciones de integración/UI que existan en el repositorio. Usa servicios reales solo si el usuario los configuró y autorizó; no hagas llamadas a modelos de nube sin permiso explícito, porque pueden consumir cuota o enviar datos.

## Reglas

1. Revisa primero `pyproject.toml`, README y los scripts de pruebas existentes; respeta los comandos del proyecto si cambiaron.
2. No uses Docker. No borres bases de datos, archivos de usuario ni datos de prueba persistentes. Para pruebas, usa temporales.
3. No pruebes sitios, cuentas o sistemas de terceros. Limita las pruebas de seguridad a dependencias y al código local de Nexus.
4. Si hay un fallo, incluye comando, síntoma y archivo/prueba relacionada; no cambies código salvo que el usuario pida corregirlo.
5. Al terminar, resume el perfil ejecutado, resultados y pruebas omitidas con su motivo.
