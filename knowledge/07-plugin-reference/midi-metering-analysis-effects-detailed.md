---
title: "MIDI Effects, Metering, Analysis & Uncategorized Effects — Detailed Plugin Reference"
tags: [plugins, midi, metering, analysis, dither, double-tracker, reference]
source: NotebookLM Deep Research (60ea9a6f-b65c-453d-863c-dd1046ce9fb3)
date: 2026-03-19
---

# MIDI Effects, Metering, Analysis & Uncategorized Effects — Detailed Reference (19 plugins)

## GROUP 4: MIDI-ЭФФЕКТЫ (1 plugin)

### 1. MidiShaper (Cableguys)
- **Что делает:** Генерирует **MIDI CC данные** через рисуемые LFO и envelope — не обрабатывает аудио напрямую, а модулирует параметры других плагинов/инструментов.
- **Ключевые параметры:** **4 рисуемых LFO**, **4 AHDSR envelope**, **Modulation Matrix** (роутинг на Pitch Bend, Mod Wheel, Aftertouch + до 6 user-defined CCs).
- **Sync:** DAW-synced (32 bars → 1/128th note) или free-running (0.02Hz → 5.24kHz).
- **Уникальность:** Может выводить MIDI на **внешнее оборудование** — software-based модуляция для vintage analog synths.
- **Лучшее применение:** Добавление movement к статичным звукам — автоматизация filter cutoff, dry/wet, pan через MIDI CC.
- **Genre Trick (Trap):** Модуляция "Rate" hi-hat note-repeat → плавное ускорение от 1/8th до 1/32nd notes для iconic rolling feel.

---

## GROUP 5: МЕТЕРИНГ (5 plugins)

### PPM vs VU — когда что использовать

| Тип | Integration Time | Показывает | Когда использовать |
|-----|-----------------|------------|-------------------|
| **PPM** | 10ms (quasi-peak) | Пики, опасные для дисторшн | Master bus, мониторинг ceiling |
| **VU** | 300ms (average) | Perceived loudness | Gain staging, баланс sustained инструментов |

### 2. PSP PPM2 (PSPaudioware)
- **Что делает:** High-precision **Peak Programme Meter** по европейским/британским broadcast стандартам.
- **Механизм:** "Quasi-peak" — игнорирует самые быстрые транзиенты (10ms integration), точно показывает пики, вызывающие audible distortion.
- **Ключевые фичи:** Настраиваемые integration/fallback times, **overload LEDs**, калибровка (0dB PPM = -12dBFS по умолчанию).
- **Лучшее применение:** **Master Bus** — мониторинг health микса и контроль digital ceiling.
- **Когда выбирать:** Когда нужна accurate peak representation, а не perceived loudness.

### 3. PSP PPM2M (PSPaudioware)
- **Что делает:** **Mono/multitrack** вариант PPM2 — та же peak-detection логика, оптимизирован для multitrack environments.
- **Отличие от PPM2:** Меньше CPU, памяти и screen real estate — совместимость с mono треками.
- **Лучшее применение:** На **индивидуальных channel strips** в complex session (60+ треков) — мониторинг gain staging, поиск "красных" каналов.

### 4. PSP TripleMeter (PSPaudioware)
- **Что делает:** Комбинирует три метра: **PPM + VU + RMS** в одном окне.
- **Уникальность:** Одновременный показ **averages** (VU/RMS) для perceived vibe и **peaks** (PPM) для technical headroom.
- **Лучшее применение:** High-level mix balancing где нужно понимать и perceived loudness, и actual peak amplitude одновременно.

### 5. PSP VU2 (PSPaudioware)
- **Что делает:** **Volume Units** meter — показывает averaged signal level, имитирующий восприятие громкости.
- **Механизм:** **300ms integration time** — идеален для "средней температуры" сигнала, слишком медленный для snappy транзиентов.
- **Ключевые фичи:** Настраиваемые integration times, hold indicators, needle ballistics (Original vs Overshot).
- **Калибровка:** 0VU = **-18dBFS** по умолчанию (настраиваемо под стандарт конвертера).
- **Лучшее применение:** **Gain staging** и балансировка энергии sustained инструментов (bass, vocals).

### 6. PSP VU2M (PSPaudioware)
- **Что делает:** **Mono** вариант VU2 — экономия CPU и screen space для mono треков.
- **Наследование:** Обновляет preference параметры (integration time, reference levels) на основе настроек stereo VU2 instance.
- **Лучшее применение:** Мониторинг sustained energy levels на individual mono каналах при **analog-style mixing** workflow.

---

## GROUP 6: АНАЛИЗ (6 plugins)

### 7. MAnalyzer (MeldaProduction)
- **Что делает:** Продвинутый нормализующий **спектральный анализатор и sonogram**.
- **Уникальные фичи:** **Smoothing**, **normalization**, **deharmonization** (изоляция fundamentals от overtones), EBU R128 compliant loudness meters.
- **Лучшее применение:** **Corrective spectral identification** — поиск mud в 200-500Hz, резонансы, частотные дисбалансы.
- **vs MLoudnessAnalyzer:** MAnalyzer = specific frequency balance. MLoudnessAnalyzer = overall track-wide loudness.

### 8. MCompare (MeldaProduction)
- **Что делает:** Специализированный **A/B comparison tool** для mixing и mastering.
- **Механизм:** Сравнение текущего микса с несколькими **коммерческими референсами** или internal mix stages.
- **Уникальность:** Sophisticated **level matching** (AGC) — сравниваемые треки слышатся на одной громкости для объективных решений.
- **Лучшее применение:** Referencing работы против коммерческих masters — spectral balance и dynamics должны быть конкурентоспособны.

### 9. MLoudnessAnalyzer (MeldaProduction)
- **Что делает:** **EBU R128 и ITU-R BS 1770-3** compliant loudness meter.
- **Измеряет:** **Momentary** (400ms), **Short-term** (3s), **Integrated** (track-wide) LUFS + **LRA** (Loudness Range) + **True Peak**.
- **Лучшее применение:** Финальная стадия mastering — streaming targets: **-14 LUFS** (Spotify), **-16 LUFS** (YouTube).
- **Genre tip:** Pop LRA target = 6-9 для поддержания excitement.

### 10. MMultiAnalyzer (MeldaProduction)
- **Что делает:** Анализирует frequency content **нескольких треков одновременно** в одном окне.
- **Механизм:** Overlay frequency curves от разных треков через separate instances, которые коммуницируют друг с другом.
- **Уникальные фичи:** **Collision detection** (перекрывающиеся частоты выделяются красным), sonogram, stereo field monitoring.
- **Лучшее применение:** Разрешение frequency conflicts — убедиться что kick и bass не борются за одно пространство.

### 11. MOscilloscope (MeldaProduction)
- **Что делает:** **Time-domain view** аудио waveform — отображает физическую форму волны.
- **Фичи:** Normalization, phase views, встроенный **pitch detector** для определения частоты волны.
- **Лучшее применение:** **Phase checking** между low-frequency сигналами — убедиться что kick и 808 sub-bass в фазе в Trap production.

### 12. MTuner (MeldaProduction)
- **Что делает:** Высокоточный **тюнер** для инструментов.
- **Лучшее применение:** Настройка гитар, analog synths, проверка fundamental pitch drum sample на соответствие тональности песни.

---

## GROUP 7: ЭФФЕКТЫ (без подкатегории) (7 plugins)

### 13. Cyclic_Panner (A.O.M)
- **Что делает:** **Auto-panner** — циклически перемещает звук по стерео-полю.
- **Лучшее применение:** Оживление статичных pads или hi-hats — создание swirling movement вокруг слушателя.

### 14. EChannel (Eventide)
- **Что делает:** Профессиональный **channel strip** — EQ и dynamics в одном интерфейсе.
- **Характер звука:** Eventide digital precision — чистый и точный.
- **Лучшее применение:** Streamlined processing на individual tracks.
- **vs SSL Channel Strip:** EChannel = Eventide digital character; SSL = analog-modeled VCA dynamics.

### 15. MAGC (MeldaProduction)
- **Что делает:** **Automatic Gain Compensation** — подстраивает громкость сигнала к sidechain input или оригинальному input level.
- **Зачем нужен:** При A/B тестировании плагинов (компрессор, EQ) output звучит так же громко как input → объективные решения без bias от увеличения volume.
- **Лучшее применение:** В конце processing chain для consistent gain staging.

### 16. MAmp (MeldaProduction)
- **Что делает:** **Amp simulator и saturation tool** — от subtle warmth до extreme distortion.
- **Ключевые параметры:** Automatic gain compensation, настраиваемые oscillator shapes для модуляции, поддержка до **64 каналов ambisonics**.
- **Лучшее применение:** Определение тонального характера трека в середине signal chain.
- **vs Guitar Rig / BIAS:** Выбирать когда нужны Melda advanced modulation features и M/S processing capabilities.

### 17. MDoubleTracker (MeldaProduction)
- **Что делает:** Симулирует **Artificial Double Tracking (ADT)** — эффект множественной записи одной performance для широкого стерео-образа.
- **Механизм:** **Depth** (delay length), **Detune** (pitch shift), **Delay** (Haas effect) → L и R каналы звучат отчётливо по-разному.
- **Характер звука:** "Big" и wide — **НЕ моно-совместим**.
- **Лучшее применение:** Вокал или гитары — larger than life ощущение.
- **R&B Trick:** Lush, wide vocal stacks из single lead performance.

### 18. MDoubleTrackerMB (MeldaProduction)
- **Что делает:** **Мультибэнд** версия MDoubleTracker — double tracking раздельно по частотным диапазонам.
- **Когда выбирать MB vs single-band:** Когда нужно **low-end оставить mono** (для punch и mono compatibility) а **mids/highs расширить** максимально.
- **Лучшее применение:** Complex master или bus где нужен selective stereo enhancement.

### 19. Sakura_Dither (A.O.M)
- **Что делает:** **Dithering** утилита для финальной стадии аудио-продакшна.
- **Зачем нужен dithering:** При снижении bit depth (24-bit → 16-bit для CD/distribution) предотвращает quantization distortion добавлением минимального шума для маскировки артефактов.
- **Характер звука:** High-fidelity transparency — шум маскировки неслышим.
- **Лучшее применение:** **Финальный bounce/export** — последний плагин в master chain перед рендерингом.
