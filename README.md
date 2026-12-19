# BH Replay Studio

Aplicación de escritorio para leer, entender y compartir replays de Brawlhalla.

Stack: Python 3.11+ · PySide6 + QML · SQLite · Pillow · imageio-ffmpeg · mss · PyInstaller.

## Desarrollo

```bash
uv sync
uv run pytest -q
uv run ruff check .
uv run mypy src
```

## Ejecución

```bash
uv run python -m bhstudio.ui.app
```

## Estructura

- `src/bhstudio/core/`: parser, rutas, catálogo, assets, índice.
- `src/bhstudio/ui/`: app QML, modelos, teatro.
- `src/bhstudio/render/`: exportación Cine.
- `src/bhstudio/capture/`: grabador de pantalla.
- `tests/`: pruebas unitarias y de integración.

## Objetivos a futuro

Las fases que quedaron en amarillo siguen como issues, una tarea por issue:

- [#2 Integrar el grabador en la UI y soportar Wayland](https://github.com/carlos1290/brawhalla-replays-viewer/issues/2)
- [#3 Completar el teatro y compartir](https://github.com/carlos1290/brawhalla-replays-viewer/issues/3)
- [#4 Terminar el empaquetado PyInstaller y la CI multiplataforma](https://github.com/carlos1290/brawhalla-replays-viewer/issues/4)

El seguimiento de las 15 fases está en [`PROGRESS.md`](PROGRESS.md).

## Licencia

MIT (parser basado en kikouwuwu/brawlhalla-replay-analyzer, MIT).
