# Nexus Agent (MVP local)

Nexus es un servicio local de memoria compartida para proyectos. Mantiene una fuente de verdad en SQLite, indexa notas/documentos con búsqueda de texto completo (FTS5) y expone la recuperación tanto por HTTP como por MCP. No requiere Docker ni una clave de proveedor.

> Esta primera base implementa RAG de recuperación léxica, no embeddings semánticos. Es intencional para mantener instalación, almacenamiento y consumo bajos; se puede añadir un índice vectorial opcional en una fase posterior.

## Requisitos

- Python 3.11 o posterior con SQLite compilado con FTS5 (lo habitual en Windows, macOS y Linux).
- `uv` recomendado para entornos reproducibles, o `python -m venv` y `pip`.

## Instalación y ejecución

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m uvicorn nexus.app:app --host 127.0.0.1 --port 8765
```

La API local queda en `http://127.0.0.1:8765`; documentación interactiva en `/docs`. Por defecto, la base está en `~/.nexus/nexus.sqlite3`. Para cambiarla, define `NEXUS_DB` antes de iniciar el servicio. Mantén el host en loopback salvo que configures autenticación y controles de red.

Prueba manual rápida:

```sh
curl -X POST http://127.0.0.1:8765/projects -H "Content-Type: application/json" -d '{"name":"Mi proyecto"}'
curl -X POST http://127.0.0.1:8765/projects/mi-proyecto/documents -H "Content-Type: application/json" -d '{"source":"nota.md","text":"Decidimos compartir memoria local entre herramientas."}'
curl "http://127.0.0.1:8765/search?q=memoria"
```

## Conexión MCP local

Instala el paquete en un entorno y configura el cliente MCP para ejecutar `python -m nexus.mcp_server` con `PYTHONPATH` apuntando a `src` (o ejecuta el comando dentro del entorno donde se instaló Nexus). Ejemplo conceptual para `claude_desktop_config.json` u OpenCode:

```json
{
  "mcpServers": {
    "nexus": {
      "command": "python",
      "args": ["-m", "nexus.mcp_server"],
      "env": {"NEXUS_DB": "RUTA_ABSOLUTA/nexus.sqlite3"}
    }
  }
}
```

Usa la misma ruta de base de datos en el servicio HTTP y en el servidor MCP para compartir proyectos. La ruta absoluta y el formato de configuración varían por sistema/cliente. Este conector no sincroniza el historial privado de los chats: cada cliente puede pedir contexto a Nexus y guardar resúmenes explícitamente.

## Uso con otros clientes y modelos

- MCP funciona en clientes que permitan configurar servidores MCP locales. La disponibilidad de conectores en ChatGPT y DeepSeek depende de sus productos, planes y configuración; si no exponen MCP, se necesitará un conector/API o la interfaz propia de Nexus.
- No se incluyen claves ni llamadas de modelo en este MVP. Un cliente puede usar su modelo existente y llamar a `search_memory`; así la búsqueda local no consume tokens de API.
- Para una fase híbrida: modelo local opcional para tareas rutinarias y proveedor con cuota gratuita configurable para tareas difíciles. Las cuotas gratuitas cambian y no garantizan disponibilidad. Los modelos locales no cobran por llamada, pero consumen RAM, almacenamiento y electricidad.
- No hay una vía legítima para usar un modelo de pago sin pagarlo; sí se pueden usar niveles gratuitos oficiales o modelos locales con licencia apropiada.

## Pruebas

```sh
python -m pip install -e ".[dev]"
python -m pytest -ra
python -m ruff check .
```

La skill `.opencode/skills/nexus-check/SKILL.md` define perfiles de comprobación invocables. Las llamadas a modelos y pruebas externas no se ejecutan por defecto para evitar costos y exposición accidental de datos.

## Alcance actual y siguientes pasos

Este es un MVP de memoria compartida: crear proyectos, guardar/reemplazar documentos, recuperar fragmentos y exponer esas acciones por API/MCP. No incluye todavía sincronización entre equipos, interfaz gráfica, importación automática de carpetas, embeddings, enrutador de modelos ni conectores para apps que no soportan MCP. Añádelos por etapas, empezando por importación con permiso explícito y tests de contrato para cada conector.
