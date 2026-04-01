---
title: "Granular, Lo-Fi & Guitar Amps — Detailed Plugin Reference"
tags: [plugins, granular, lofi, rc-20, guitar-amp, bias, guitar-rig, reference]
source: NotebookLM Deep Research (850adde0-abc6-4a19-9e44-f26698deaaed)
date: 2026-03-19
---

# Granular Effects, Lo-Fi & Guitar Amp Simulators — Detailed Reference

## GROUP 2: GRANULAR EFFECTS (2 plugins)

### 1. Output Portal
- **Что делает:** Granular delay, ре-синтезирует аудио в микроскопические "гранулы" → choral clouds и evolving washes.
- **Характер звука:** Лёгкий, экспансивный, high-fidelity; спроектирован оставаться **музыкальным** и гармонически связанным с источником.
- **Ключевые параметры:** **Grain Size** (текстурная плотность), двойные **X/Y макросы** для fluid движения между гранулярными состояниями.
- **Уникальность:** "Circular grain-buffer system" приоритезирует играбельные, музыкальные результаты над абстрактным шумом.
- **Лучшее применение:** Атмосферные R&B пэды и ghostly вокальные текстуры, обволакивающие лид.
- **Signal Chain:** Spatial Processing (шаг 4) — обычно после rhythmic и harmonic shaping.
- **Genre Tricks:**
  - **R&B/Trap:** На return-канале с **"Reverse" engaged**, 40% wet → backward-swelling атмосферы как pre-delay для вокала.
  - **Pop:** Sparse chord voicings, чтобы granular clouds не мутили.

### 2. Soundtoys Crystallizer
- **Что делает:** Granular echo и pitch-shifting (вдохновлён Eventide H3000 Crystal Echoes).
- **Характер звука:** "Crystalline", мерцающие текстуры.
- **vs Portal:** Portal = dense, evolving "clouds" и лёгкие R&B текстуры. Crystallizer = sharp, rhythmic granular echoes и shimmering pitch-shifted tails.

---

## GROUP 3: LO-FI (1 plugin)

### RC-20 Retro Color (XLN Audio)
- **Что делает:** All-in-one "vibe specialist" — имитирует аналоговое оборудование и vintage digital imperfections.
- **Характер звука:** Гритовый, ностальгический, "живой" — добавляет движение и характер к чистым цифровым источникам.
- **Главный параметр:** **"Flux" slider** — масштабирует random modulation ВСЕХ модулей одновременно → эффект никогда не чувствуется как static loop.

### 6 модулей:
1. **Noise** — vintage hiss, crackle, vinyl dust
2. **Wobble** — pitch instability, wow, flutter от старой ленты/пластинок
3. **Distortion** — сатурация и grit (от subtle warmth до heavy overdrive)
4. **Digital** — bitcrushing и sample rate reduction
5. **Space** — встроенный reverb для depth и "air"
6. **Magnetic** — tape-style volume drops и wear

- **Уникальность:** Tweaking каждой секции независимо + Flux slider склеивает random movement.
- **Лучшее применение:** "Roughing up" чистых digital synths, добавление "vinyl vibe" к piano.
- **vs iZotope Vinyl (free):** RC-20 = all-in-one toolkit; Vinyl = только turntable noise без сатурации.
- **vs Decimort 2:** RC-20 = generalist; Decimort 2 = specialist по эмуляции vintage samplers (MPC, SP-1200).
- **Signal Chain:** Harmonic/Textural Shaping (шаг 3).

### Genre-specific settings:
- **R&B:** **Magnetic** модуль → "seasick" movement в Rhodes pianos
- **Trap/Drill:** **Digital** модуль на мелодиях → "poorly sampled" feel vintage gear
- **Lo-fi beats:** Все модули вместе для полного vintage treatment
- **Вокал:** Subtle — только Magnetic для тепла

---

## GROUP 4: GUITAR AMP SIMULATORS (7 plugins)

### 1. Positive Grid BIAS AMP 2
- **Что делает:** Circuit-level amp modeler.
- **Характер звука:** Аутентичный, реактивный, детальный — приоритет на feel физических vacuum tubes.
- **Уникальность:** **"Amp Match"** — клонирование конкретного тона реального оборудования.
- **Лучшее применение:** Re-amping синтов чтобы звучали как записанные в physical studio.
- **Когда выбирать:** Для хирургического circuit design и tube accuracy.

### 2. Positive Grid BIAS FX 2
- **Что делает:** Полный виртуальный guitar rig и pedalboard suite.
- **Уникальность:** **"Guitar Match"** — превращает звук вашей гитары в звук легендарных гитар (Strat → Goldtop).
- **Лучшее применение:** Сонграйтеры, нужна огромная библиотека preset'ов (Tonecloud) за бюджет.
- **Когда выбирать:** Для стандартных pedalboard setup'ов и быстрого browsing пресетов.

### 3. Native Instruments Guitar Rig 7
- **Что делает:** "Effects labyrinth" и multi-instrument processor.
- **Характер звука:** Креативный и экспериментальный — выходит за рамки традиционных guitar tones в "strange" текстуры.
- **Ключевые параметры:** **Intelligent Circuit Modelling (ICM)** для реализма, модульный rack interface.
- **Лучшее применение:** Трансформация вокала в distorted "radio-like" текстуры или evolving pads.
- **Когда выбирать:** Для креативного re-amping на не-гитарных источниках (вокал, клавиши).

### 4. Melda Amp Suite (MTurboAmp, MCabinet, MGuitarArchitect)
- **Что делают:** Обобщённые алгоритмы без клонирования конкретного оборудования — гибрид digital/analog.
- **Характер звука:** Чистый, эффективный, кастомизируемый + Melda "goodies" (16x upsampling).
- **Лучшее применение:** Mixing drums или bass где нужен "vibe" ампа без baggage конкретной vintage модели.

### Сравнение для Re-Amping:

| Задача | Лучший выбор |
|--------|-------------|
| Хирургический circuit design, tube accuracy | **BIAS AMP 2** |
| Стандартный pedalboard, быстрый browsing | **BIAS FX 2** |
| Креативный sound design на не-гитарных источниках | **Guitar Rig 7** |
| "Vibe" ампа без привязки к конкретной модели | **Melda Suite** |

### Signal Chain & Genre Tricks:
- **Placement:** Шаг 3 (Harmonic Shaping) или Шаг 4 (Spatial) если используются large room IRs.
- **R&B Trick:** Вокал через **small speaker IRs** (8"/10" cabs) → фокус энергии в mid-range, "forwardness" вокала на перед микса.
- **Trap/Pop Trick:** Amp simulator на вокале в **clean mode, mono, 2-5% wet** → centered brightness, профессиональный sheen.
