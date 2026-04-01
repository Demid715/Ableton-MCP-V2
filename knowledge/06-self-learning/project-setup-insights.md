---
title: "Инсайты из сборки Ableton MCP"
tags: [meta, architecture, mcp, lessons-learned]
date: 2026-03-13
source: self-learning
session: project-build
---

# Инсайты из сборки Ableton MCP

## Архитектура
- **3 MCP сервера** (Ableton Control / Audio Analysis / Plugin Intelligence) — правильное разделение, каждый можно тестировать и запускать отдельно
- **OSC через AbletonOSC** — самый надёжный путь коммуникации с Ableton Live 11 без прямого API
- **stdio транспорт** для MCP — проще чем SSE, достаточно для локального использования

## Технические уроки
- `typing_extensions.TypedDict` вместо `typing.TypedDict` при Python < 3.12 + Pydantic
- `mypy` нужен override `warn_return_any = false` для модулей с numpy/librosa (слишком много Any)
- `basic-pitch` для audio-to-MIDI — хороший баланс качества/скорости для монофонических линий
- SQLite кэш для VST сканера — сканирование 338 плагинов быстрое при повторных запусках

## Процесс
- Тесты писать сразу с модулем — не откладывать. 486 тестов без единого failed
- ruff + mypy на каждом шаге — ловят проблемы до того как они накопятся
- Mock-based тестирование для OSC/Ableton — нет зависимости от запущенного Ableton при CI
