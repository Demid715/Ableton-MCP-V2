---
title: "Gates, Drum Processing & Vocoders — Detailed Plugin Reference"
tags: [plugins, gates, drum-processing, vocoders, reference]
source: NotebookLM Deep Research (60ea9a6f-b65c-453d-863c-dd1046ce9fb3)
date: 2026-03-19
---

# Gates, Drum Processing & Vocoders — Detailed Reference (8 plugins)

## Gates vs Transient Shapers

| Аспект | Gate | Transient Shaper |
|--------|------|-----------------|
| **Триггер** | Signal level (threshold) | Rate of change (slope) |
| **Зависимость от громкости** | Threshold-dependent | Volume-independent |
| **Задача** | Corrective — убрать шум, bleed, leakage | Transformative — изменить punch и weight |
| **Артефакты** | "Chattering" при пороговом значении | "Clicking" |

**Правило:** Gates = **коррекция** (убрать нежелательное). Transient shapers = **трансформация** (изменить характер).

---

## GROUP 1: ГЕЙТЫ (3 plugins)

### 1. PSP MixGate2 (PSPaudioware)
- **Что делает:** Профессиональный high-precision noise gate с поддержкой до **192kHz** и sample-accurate timing.
- **Характер звука:** **Прозрачный и музыкальный** — analog-inspired envelope behavior + **hysteresis circuit** против "chattering" на пороге.
- **Ключевые параметры:** **Threshold**, **Attack**, **Hold**, **Release**, **Range** (floor), HP/LP **sidechain filters** для фокуса триггера на конкретных частотах.
- **Уникальность:** **Manual Open/Close buttons** — можно "выстукивать" ритмические паттерны или автоматизировать точные тишины вручную.
- **Gate vs Expander:** Gate mode = infinite ratio (мгновенное закрытие); Expander mode = finite ratio (более gradual и прозрачное снижение).
- **Лучшее применение:** High-end mixing и corrective задачи где нужна экстремальная скорость и точность.
- **Signal Chain:** Рано — после corrective EQ, до компрессии (чтобы компрессор не усилил шум).
- **Когда выбирать:** Когда нужны **analog-modeled ballistics** или manual override controls.
- **Genre Trick (Trap/Drill):** Gating **808 sub-bass** с kick как sidechain trigger — low-end раскрывается только после транзиента kick, предотвращая фазовые cancellations.

### 2. kHs Gate (kiloHearts)
- **Что делает:** Стримлайн dynamics gate с минимальным CPU.
- **Характер звука:** **Полностью нейтральный** — идеален для чистых Pop продакшнов.
- **Ключевые параметры:** **Threshold**, **Range**, **Attack**, **Hold**, **Release**.
- **Snapin совместимость:** Работает standalone или как модуль в **Snap Heap** / **Multipass**.
- **vs PSP MixGate2:** Строго утилитарный, без analog-modeled ballistics.
- **Лучшее применение:** Utility gating или внутри модульных racks где нужна frequency-specific обработка.
- **Когда выбирать:** Простой zero-cost инструмент (часть Kilohearts Essentials) с модуляцией в экосистеме kiloHearts.

### 3. kHs Trance Gate (kiloHearts)
- **Что делает:** Креативный ритмический эффект с **time-synced 32-step sequencer** — модулирует амплитуду по нарисованному паттерну.
- **Характер звука:** Современный, перкуссивный — превращает статичные sustains в ритмические пульсации.
- **Ключевые параметры:** **Resolution** (длина шага), **Pattern Editor**, **ADSR** для envelope shaping, **8 pattern slots** с автоматизацией переключения.
- **Snapin совместимость:** Полная (Phase Plant, Snap Heap, Multipass).
- **Отличие от kHs Gate:** Gate = corrective dynamics; Trance Gate = **inject movement** и ритм.
- **Лучшее применение:** Ритмические паттерны из synth pads, органов или длинных вокальных sustains.
- **Genre Tricks:**
  - **R&B/Pop:** White noise sweep через Trance Gate → ритмический "riser".
  - **Trap:** После reverb → ultra-modern chopped ambient effect.

---

## GROUP 2: ОБРАБОТКА ДРАМОВ (3 plugins)

### 4. MDrumEnhancer (MeldaProduction)
- **Что делает:** Добавляет missing spectral components к drum track через **ресинтез** — извлекает level envelope из оригинала и применяет к выбранному сэмплу/синтезированному сигналу.
- **Характер звука:** Additive и transformative — тонкие drums звучат мощно.
- **Ключевые параметры:** **Sample selection**, **Sustain**, **Character**, HP/LP фильтры на enhancement сигнале, **Pitch** для настройки.
- **Лучшее применение:** Усиление записанных drums, которым не хватает spectral weight — "snap" к dull snares, "boom" к слабым kicks.
- **Когда выбирать vs transient shaper/EQ:** Когда нужно **синтезировать новый гармонический контент**, которого нет в оригинальной записи.
- **Genre Trick (Trap/Drill):** Настроить enhancement sample на тот же pitch что и оригинальный drum через **Pitch** параметр → добавить sub-weight без фазовых проблем.

### 5. MDrumLeveler (MeldaProduction)
- **Что делает:** Балансирует consistency drum performance через **event-based алгоритм** — определяет отдельные hits, вычисляет peak volume, применяет **static gain adjustment** ко всему hit целиком.
- **Характер звука:** **Невероятно прозрачный** — без "pumping" или "breathing" традиционной компрессии.
- **Ключевые параметры:** **Threshold** (детекция hits), **Velocity Markers** (target levels), **Gate**, **Depth**.
- **Уникальность:** Обрабатывает hit целиком (не sample-by-sample) → сохраняет тональный характер и транзиенты.
- **Лучшее применение:** **Robotic consistency** в kick или snare performances для modern tight mixes.
- **Когда выбирать vs compression/automation:** Когда нужно **выровнять performance** без изменения тонального характера или транзиентов drums.

### 6. MDrumReplacer (MeldaProduction)
- **Что делает:** Замена или усиление drum hits высококачественными сэмплами из встроенной библиотеки **MDrummer**.
- **Характер звука:** High-fidelity — фактически новый источник для трека.
- **Ключевые параметры:** **Leveling** (match performance dynamics), **Gate**, **Dry/Wet**, **MIDI output** для триггера внешних инструментов.
- **Уникальность:** Продвинутая **prefiltering** секция с параллельными резонаторами — настройка детектора на конкретные drum частоты для избежания false triggers от leakage.
- **Лучшее применение:** Замена слабых hits или layering "genre-correct" сэмпла на запись.
- **Когда выбирать vs manual layering:** Когда нужен **sample-accurate triggering** с автоматическим следованием velocities и timing оригинальной performance.

---

## GROUP 3: ВОКОДЕРЫ (2 plugins)

### 7. MVocoder (MeldaProduction)
- **Что делает:** Продвинутый vocoder — **modulator** (голос) контролирует частотные уровни **carrier** (синт).
- **Характер звука:** Высоко-настраиваемый — от роботической речи до lush modern текстур.
- **Ключевые параметры:** **Bands** (до 100), **Formant** control (изменение perceived "размера горла").
- **Стандартные Melda фичи:** A-H preset switching, 64-bit processing, multiparameters для complex modulation.
- **Лучшее применение:** High-intelligibility voice transformation или уникальный sound design.
- **Когда выбирать vs Vocoder V:** Когда нужно **больше полос** для более "натурального" ресинтезированного голоса.
- **Creative R&B/Pop:** "Harmonic halos" к вокалу — larger-than-life но при этом intimate.

### 8. Vocoder V (Arturia)
- **Что делает:** Virtual-analog эмуляция классического **16-channel vocoder** с **TAE® technology**.
- **Характер звука:** **Warm, creamy, analog** — классический vintage vocoder sound.
- **Ключевые параметры:** **16 frequency sliders**, **Patch Bay** для re-routing bands, встроенный **Sampler**.
- **Уникальность:** Встроенный **carrier synth** с dual oscillators, FM modulation, stereo-enhancing **Ensemble** chorus.
- **Лучшее применение:** Классический "talking robot" sound с vintage aesthetic.
- **Когда выбирать vs MVocoder:** Когда нужна **vintage analog эстетика** и all-in-one workstation со своим синтом и сэмплером.
- **R&B Genre Trick:** **Unvoiced** control — добавить white noise к carrier для улучшения clarity "s" и "t" звуков через тяжёлую обработку.
