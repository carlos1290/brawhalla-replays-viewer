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

## Licencia

MIT (parser basado en kikouwuwu/brawlhalla-replay-analyzer, MIT).
