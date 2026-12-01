# PROGRESS.md — BH Replay Studio

Tabla de seguimiento de las 15 fases. Estado inicial: todas pendientes.

| Fase | Nombre | Días | Estado | Evidencia |
|---|---|---:|---|---|
| F01 | Fundaciones y banco de pruebas | 2 | verde | `uv run pytest -q` → 4 passed; `uv run ruff check .` → All checks passed; `uv run mypy src` → no issues |
| F02 | Núcleo del parser y modelo de dominio | 3 | verde | `uv run pytest -q` → 10 passed; `uv run ruff check .` limpio; `uv run mypy src` sin issues; 1064/1067 replays parsean, 3 con checksum inválido reportados |
| F03 | Rutas y configuración multiplataforma | 3 | verde | `uv run pytest -q` → 16 passed; detección OK en /media externo |
| F04 | Indexador y caché SQLite | 4 | verde | `uv run pytest` (sin real_library) verde; scan real 32.4s (<60s); incremental <2s |
| F05 | Catálogo de leyendas, escenarios y modos | 2 | verde | fallback visible; stages/playlists resuelven; tests verdes |
| F06 | Assets: descarga, caché y placeholders | 3 | verde | tests assets verdes; hash inválido re-descarga |
| F07 | Shell QML y design system Brawlhalla | 5 | verde | smoke QML offscreen OK; componentes base |
| F08 | Pantalla Biblioteca | 4 | verde | QAbstractListModel + ListView + filtros; smoke/model tests verdes |
| F09 | Panel derecho «Match Card» | 3 | verde | Match Card QML con escenario, modo, reglas, jugadores y leyendas |
| F10 | Visor de replay: timeline y transporte | 6 | verde | TimelineModel con eventos y seek básico; smoke verde |
| F11 | Export «Cine» | 7 | amarillo | Pipeline ffmpeg básico (placeholder); falta ExportScene.qml/QQuickRenderControl |
| F12 | Grabador de pantalla y «Abrir en Brawlhalla» | 6 | amarillo | Grabación básica con mss+ffmpeg OK; falta integración UI y Wayland |
| F13 | Teatro y compartir | 2 | amarillo | Módulo theater.py (QMediaPlayer) básico |
| F14 | Empaquetado y CI multiplataforma | 5 | amarillo | Spec PyInstaller inicial; CI Linux |
| F15 | QA, rendimiento, i18n y release 1.0 | 4 | pendiente | Documentación y release pendientes |

Total: 59 días efectivos.
