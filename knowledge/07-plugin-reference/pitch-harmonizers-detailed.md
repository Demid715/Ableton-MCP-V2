---
title: "Pitch & Harmonizers — Detailed Plugin Reference"
tags: [plugins, pitch-correction, harmonizers, vocal-effects, reference]
source: NotebookLM Deep Research (fb8787d0-7650-4e07-9691-a0c9b6a43749)
date: 2026-03-19
---

# Pitch & Harmonizers — Detailed Reference (18 plugins)

## I. Pitch Correction

### 1-4. Antares Auto-Tune Variants (Pro 11, Artist, Access, EFX+)
- **Sound Character:** От "невидимой" натуральной коррекции до культового ступенчатого **"hard-tuned" эффекта**, обязательного в Trap и Drill.
- **Key Features & USPs:**
  - **Pro 11:** Вершина линейки — **Graph Mode** для хирургического редактирования + **Classic Mode** для агрессивного звука Auto-Tune 5. Включает Auto-Key 2.
  - **Artist:** Оптимизирован для **live performance** с real-time MIDI control и Flex-Tune.
  - **Access:** Упрощённый двухкнопочный интерфейс, минимальная нагрузка на CPU.
  - **EFX+:** Креативный гибрид с **модульной мультиэффект-стойкой** (Auto-EFX) и мелодическим генератором паттернов (Auto-Motion).
- **Ключевые параметры:** **Retune Speed** (0 = T-Pain эффект, 40-60 = натуральный), **Humanize** (сохраняет длинные ноты), **Flex-Tune** (прозрачная коррекция).
- **CPU & Latency:** Pro 11 — лучшая задержка **2.31ms**, Artist — **2.54ms**. EFX+ потребляет ~2% больше CPU чем Artist.
- **Genre Trick:** Используй **Classic Mode** в Trap/Drill для "быстрых" DSP-переходов, которые современные алгоритмы сглаживают.
- **Signal Chain:** Ставь после Melodyne (если используется) как insert для финального "radio-ready" полиша.

### 5. Celemony Melodyne
- **Sound Character:** Индустриальный стандарт для **прозрачной, натуральной, хирургической** манипуляции.
- **Key Features:** **Direct Note Access (DNA)** — редактирование отдельных нот в полифонических записях (аккорды). Независимый контроль центра тона, вибрато и формант.
- **Best Use:** Хирургическая коррекция в R&B/Pop где нужно сохранить эмоциональные нюансы.
- **Workflow:** Сначала **"Melodyne pass"** для исправления грубых ошибок, потом Auto-Tune — чтобы избежать "glitching".
- **vs Auto-Tune:** Превосходит по натуральности, но не даёт "stepped" character-эффект.

### 6. MeldaProduction MAutoPitch
- **Sound Character:** Чистый, прозрачный, утилитарный.
- **Key Features:** Формантный шифтинг + встроенное стерео расширение.
- **Best Use:** Обработка большого количества **бэк-вокальных стеков** — бесплатный, низкий CPU.

---

## II. Creative Pitch

### 7. Soundtoys LittleAlterBoy
- **Sound Character:** Агрессивный и "эффектный"; стандарт для **pitched-down** вокала в Trap.
- **Key Features:** Real-time pitch/formant shifting + встроенный **Drive** сатурации.
- **Параметры:** Pitch (±1 октава), Formant (тембр), **Robot Mode** (монофонический вокодер).
- **Внимание:** Известен **фазовыми проблемами**. Для моно-совместимости используй на параллельной шине и бери только L или R сигнал.

### 8. Polyverse Manipulator
- **Sound Character:** Высококачественный, синтетический, **"synth-like"**.
- **Key Features:** Гранулярный алгоритм с **64 голосами** и 10 разными FX.
- **USP:** MIDI-контролируемый — вокал работает как carrier для комплексных синтезаторных аккордов.
- **Best Use:** Сложные, эволюционирующие вокальные мелодии в Electronic Pop.

### 9. Antares Auto-Tune EFX+
- **Рекомендации:** Используй **XY Pad** для real-time контроля мульти-FX патчей и **Auto-Motion** для автоматического арпеджирования вокала.

---

## III. Harmonizers

### 10-13. Eventide H910 & H949 (Mono & Dual)
- **H910:** "Гритовый" и **glitchy vintage** характер.
- **H949:** Более гладкий благодаря **autocorrelation (de-glitcher)** схеме. Рандомизированные delays, reverse delays, micro-pitch mode.
- **Dual версии:** Разные pitch/delay настройки на L/R каналах — массивная стерео ширина.
- **Genre Trick:** H910 = lo-fi grit, H949 = smooth vocal thickening.

### 14. Eventide MicroPitch
- **Sound Character:** Лёгкий, широкий, стабильный.
- **Best Use:** Классический **"stereo widening trick"** для лид-вокала и синтов.
- **Comparison:** Более профессиональный и стабильный чем хорус; создаёт "expensive" саундстейдж.

### 15-16. Eventide Octavox & Quadravox
- **Sound Character:** **Диатонические** (key-based) гармонии; 4 голоса (Quad) или 8 голосов (Octa).
- **Key Features:** **Notation Display** — перетаскивание табов на нотном стане для установки интервалов.
- **USP:** Композиционный инструмент — превращает простой звук в мерцающие арпеджио или массивные хоры.
- **Ограничение:** Нет формантной коррекции; экстремальные сдвиги звучат как "chipmunks" или "robots".

### 17. Melda MHarmonizerMB
- **Sound Character:** Мощный мультибэнд pitch shifting.
- **Key Features:** Встроенная **клавиатура** для выбора нот + продвинутое гармоническое редактирование.
- **Best Use:** Добавление суб-гармоник к тонким синтам или создание экстремальных "демонических" текстур.

### 18. Melda MUnison
- **Sound Character:** Даблер/гармонайзер гибрид до **50 виртуальных голосов**.
- **Best Use:** Создание массивного **"choir" эффекта** в современном R&B.

---

## IV. Utility

### 19. kiloHearts Pitch Shifter
- **Sound Character:** Утилитарный grain-delay pitch shifter.
- **Параметры:** **Jitter** (рандомность для unison эффектов), **Grain Size** (текстура звука).
- **Comparison:** Лёгкий "snap-in" инструмент; менее престижный чем Eventide, но эффективен для быстрых корректировок.

---

## Signal Chain — Рекомендуемый порядок

1. **Melodyne** — всегда **первый** для прозрачной коррективной работы
2. **Auto-Tune Pro** — **insert** для character коррекции и "hard-tuning"
3. **LittleAlterBoy** — **insert** для радикальных тембральных/формантных сдвигов
4. **Harmonizers/Wideners (MicroPitch)** — **Send/Return** шина для сохранения фокуса dry-сигнала
