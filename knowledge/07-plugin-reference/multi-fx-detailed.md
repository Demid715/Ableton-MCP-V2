---
title: "Multi-FX — Detailed Plugin Reference"
tags: [plugins, multi-fx, mxxx, shaperbox, eventide, reference]
source: NotebookLM Deep Research (4b31b59b-7e37-4497-9cf3-f7969f30ab71)
date: 2026-03-19
---

# Multi-FX — Detailed Reference (18 plugins)

## Waves Library Components

### 1. EMO-TrackLib (Waves)
- **Что это:** Внутренний library-компонент Waves, классифицирован как Multi-FX в реестре плагинов.
- **Примечание:** Это системная DLL Waves, а не самостоятельный плагин с GUI. Используется внутренне другими Waves-плагинами.

### 2. HotPluginsLib (Waves)
- **Что это:** Внутренний library-компонент Waves.
- **Примечание:** Системная библиотека, не самостоятельный плагин. Обеспечивает функционал других Waves-плагинов.

### 3. OverviewLib (Waves)
- **Что это:** Внутренний library-компонент Waves.
- **Примечание:** Системная библиотека, не самостоятельный плагин.

### 4. OverviewSPRKLib (Waves)
- **Что это:** Внутренний library-компонент Waves (SPRK variant).
- **Примечание:** Системная библиотека, не самостоятельный плагин.

### 5. SPRK-TrackLib (Waves)
- **Что это:** Внутренний library-компонент Waves (SPRK Track).
- **Примечание:** Системная библиотека, не самостоятельный плагин.

### 6. WaveShaperCM (Waves)
- **Что это:** CM (Computer Music) free-версия Waves WaveShaper — waveshaping дисторшн.
- **Характер звука:** Базовый waveshaper без расширенных фич полной версии.
- **Лучшее применение:** Бесплатная альтернатива для простого waveshaping, когда не нужна полная версия.

---

## Eventide

### 7. H3000 Factory (Eventide)
- **Что делает:** Плагинная эмуляция легендарного **Eventide H3000 Ultra-Harmonizer** — hardware multi-fx процессор, определивший звук 80-90х. Содержит **алгоритмы** оригинального H3000: pitch shifting, micro-pitch detuning, delays, modulation, filtering, reverse effects.
- **Характер звука:** Тёплый, "дорогой", слегка lo-fi в сравнении с modern pitch shifters — именно эта окраска и есть его ценность. Adds vintage "sheen" и depth.
- **Ключевые параметры:** **Algorithm selector** (Diatonic Shift, Dual Shift, Crystals, Reverse Shift, и др.), **Pitch** (в центах/полутонах), **Delay** (до 2.3 сек), **Feedback**, **Mix**, **Mod Depth/Rate**.
- **Ключевые алгоритмы:**
  - **Diatonic Shift** — pitch shifting с отслеживанием тональности (интеллигентные гармонии)
  - **Micro Pitch Shift** — классический widening: ±5-15 cents detune L/R с малыми delays → "expensive" stereo без хоруса
  - **Crystals** — гранулярный reverse pitch shifting → shimmer textures
  - **Band Delays** — отфильтрованные delays с feedback → ритмические текстуры
- **Уникальность:** "The sound" — тот самый H3000 character, который невозможно полностью воспроизвести другими плагинами. Использовался на тысячах хитов (Phil Collins, U2, и т.д.).
- **Лучшее применение:** Micro-pitch widening вокала (±8 cents, 10-20ms delay), shimmer reverb через Crystals, pitch-shifted harmonies.
- **Signal Chain:** После компрессии и EQ, перед финальным ревербом. На send/return для контроля wet/dry.
- **Genre Tricks:**
  - **R&B:** Micro Pitch Shift на лид-вокале → instant "expensive" ширина без потери фокуса центра.
  - **Trap:** Crystals алгоритм на 808 → eerie, shimmering sub-harmonics.
  - **Pop:** Diatonic Shift для мгновенных гармоний на бэк-вокале — octave up + 5th.

### 8. Physion (Eventide)
- **Что делает:** **Structural Effects** processor — разделяет звук на **транзиентную** и **тональную** составляющие через spectral analysis, затем обрабатывает каждую **независимой цепочкой эффектов**.
- **Характер звука:** Хирургический, structural — качественное разделение без явных артефактов. Результат зависит от выбранных эффектов в каждой ветке.
- **Ключевые параметры:**
  - **Structural Split** — порог и характер разделения transient/tonal
  - **Transient FX rack** — компрессор, EQ, delay, tap delay, pitch для обработки только атаки
  - **Tonal FX rack** — компрессор, EQ, delay, reverb, pitch, warp для обработки только сустейна
  - **Focus** — баланс между транзиентной и тональной частями
  - **Mix** — общий wet/dry
- **Уникальность:** Единственный плагин с **structural split** (не частотный, не M/S, а transient vs tonal). Это принципиально отличается от multiband — multiband делит по частотам, Physion делит по характеру звука.
- **Лучшее применение:**
  - **Drums:** Pitch shift тональной части (тело kick/snare) без затрагивания атаки → изменить "вес" удара сохранив "щелчок"
  - **Вокал:** Reverb/delay только на тональной части → пространство без размазывания согласных
  - **Guitar/Piano:** Убрать reverb с хвоста оставив dry attack
- **Когда выбирать:** Когда нужно разделить звук на структурные компоненты (удар vs хвост), а не по частотам.
- **Genre Tricks:**
  - **R&B:** Compress только транзиенты snare для consistent "snap", оставив natural room tail.
  - **Trap:** Pitch down тональной части kick на -12 semitones → massive sub-weight без потери click.
  - **Drill:** Distortion только на тональной части 808 → growl на сустейне при чистой атаке.

---

## MeldaProduction — Waveshaping

### 9. MWaveShaper (MeldaProduction)
- **Что делает:** Сатурация и дисторшн через waveshaping — манипуляция формой волны для создания нелинейных гармоник.
- **Характер звука:** Прозрачный по умолчанию, с точным digital-domain waveshaping. До 16x upsampling для aliasing-free обработки.
- **Ключевые параметры:** Asymmetric mode, gain reduction meter, smart randomization для генерации новых настроек.
- **Лучшее применение:** Точный digital waveshaping когда "аналоговая" окраска не нужна — чистая гармоническая манипуляция.
- **Signal Chain:** Рано в цепи для определения тонального характера.

### 10. MWaveShaperMB (MeldaProduction)
- **Что делает:** Мультибэнд версия MWaveShaper — waveshaping до **6 полос** независимо.
- **Уникальность:** Включает **MFlator** — эмуляция известного сатурационного плагина. Gain reduction meter для каждой полосы.
- **Когда выбирать MB vs Single-band:** Когда нужна частотно-зависимая дисторшн — агрессивный waveshaping на верхах при чистых низах.
- **Лучшее применение:** Drum loops или полные миксы где нужна frequency-dependent дисторшн с сохранением clarity.

---

## MeldaProduction — MXXX Modular System

### 11. MXXX (MeldaProduction)
- **Что делает:** Флагманский **модульный multi-effects engine** — хост для 70+ процессоров в одном интерфейсе.
- **Характер звука:** "Blank slate" — экстремальная точность и прозрачность, цвет зависит от выбранных модулей.
- **Ключевые параметры:** **96-slot modular matrix** в 6 параллельных полосах, **Multiband Crossover Window** (6 полос), **Multiparameters** (макросы).
- **Оптимизация:** AVX2 и AVX512 с внутренней компенсацией латентности.
- **Когда выбирать vs индивидуальные плагины:** Когда нужна **"entangled modulation"** — один LFO контролирует параметры нескольких разных эффектов одновременно.
- **Лучшее применение:** Vocal или Master bus для комплексной обработки.
- **Genre Tricks:**
  - **R&B:** "Ethereal Vocal Wash" — MHarmonizer + MTurboReverb в одном инстансе.
  - **Trap:** Дисторшн только на 500Hz–2kHz диапазоне 808 через multiband split.
  - **Drill:** MGranular для stuttering hi-hat паттернов.

### 12. MXXX1 (MeldaProduction)
- **Что делает:** Ресурсо-эффективная версия MXXX **без глобального multiband crossover**.
- **Отличие от MXXX:** Та же 96-slot matrix, но в **single-band shell** — значительно меньше CPU.
- **Примечание:** Можно вставить Crossover Module внутри grid если нужно разделение по частотам.
- **Когда выбирать:** Модульная мощь без глобального multiband — или когда CPU критичен.
- **Лучшее применение:** Построение **кастомных channel strip** для конкретных инструментов (snare, guitar).

### 13. MXXX6in6out (MeldaProduction)
- **Что делает:** Версия MXXX с **6 входами и 6 выходами** для multichannel signal flow.
- **Когда выбирать:** В DAW с поддержкой multi-input/output для сложного sidechaining или surround-routing.

### 14. MXXX6out (MeldaProduction)
- **Что делает:** Версия MXXX с **6 независимыми стерео-выходами** — разные полосы/модули роутятся на отдельные треки DAW.
- **Отличие от стандартного MXXX:** Стандартный суммирует всё в один выход; 6out позволяет **внешнее суммирование** через фейдеры DAW.
- **Лучшее применение:** **Drum Sound Design** — обработка комплексного drum kit в одном плагине с раздельными DAW-фейдерами для Kick, Snare, Overheads.

---

## kiloHearts

### 15. Multipass (kiloHearts)
- **Что делает:** **Мультибэнд модульный хост** — разделяет сигнал на **до 5 частотных полос** с независимыми **Snapin цепочками** эффектов на каждой полосе.
- **Характер звука:** Зависит от загруженных Snapin'ов — от subtle до extreme. Сам Multipass прозрачен.
- **Ключевые параметры:**
  - **Band Splitter** — до 5 полос с визуальным crossover editor (drag точки разделения)
  - **Snapin Slots** — до 6 Snapin'ов последовательно на каждой полосе
  - **Band Solo/Mute** — изоляция полос для тонкой настройки
  - **Macro Controls** — 8 macro knobs для привязки к нескольким параметрам
  - **Envelope Follower** — реактивная модуляция от входного сигнала
  - **LFO** — sync к темпу для ритмической модуляции
- **Уникальность:** Snapin-экосистема kiloHearts — модули (Compressor, Distortion, Chorus, Delay, Reverb, Filter, и десятки других) переиспользуются между Multipass, Snap Heap и Phase Plant. Купив один Snapin, используешь везде.
- **Лучшее применение:** Мультибэнд креативная обработка — разная дисторшн на разных полосах, compression только на mid-range, delay только на highs.
- **vs MXXX:** Multipass = multiband-first, визуальный и интуитивный; MXXX = full modular matrix с 96 слотами, мощнее но сложнее.
- **vs ShaperBox:** Multipass = модульный (любые Snapin'ы); ShaperBox = фиксированные модули с drawable LFO.
- **Genre Tricks:**
  - **R&B:** Chorus только на 2-8kHz вокала → "air" и shimmer без мутных низов.
  - **Trap:** Distortion на 200Hz-2kHz полосе 808, чистый sub внизу, чистые highs наверху.
  - **Pop:** Multiband compression + saturation → каждая полоса с оптимальной плотностью.

### 16. Snap Heap (kiloHearts)
- **Что делает:** Модульный хост для **серийной и параллельной** обработки через Snapin'ы — **без multiband** разделения. До **3 параллельные полосы** (lanes), каждая с цепочкой до 6 Snapin'ов.
- **Характер звука:** Прозрачен сам по себе — звук определяется загруженными Snapin'ами.
- **Ключевые параметры:**
  - **3 Lanes** — параллельные цепочки с независимым volume/pan/mix
  - **Snapin Slots** — до 6 на каждую lane
  - **Macro Controls** — 8 macro для привязки параметров
  - **Envelope Follower и LFO** — модуляция как в Multipass
- **Отличие от Multipass:** Snap Heap = **параллельная обработка** (все lanes получают полный сигнал); Multipass = **мультибэнд** (каждая полоса получает свой frequency range). Оба используют одни Snapin'ы.
- **Лучшее применение:** Parallel processing — dry + distorted + delayed версии одного сигнала одновременно. Построение кастомных channel strips.
- **Genre Tricks:**
  - **R&B:** Parallel saturation (Lane 1: dry vocal, Lane 2: heavy saturation at 20% mix) → warmth без потери clarity.
  - **Trap:** 3 параллельные версии snare с разной обработкой → layered, complex transient.
- **Когда выбирать:** Когда нужна параллельная обработка или кастомный FX rack, а не multiband разделение.

---

## Cableguys

### 17. ShaperBox (Cableguys)
- **Что делает:** Модульный effects suite с 11 "Shapers": **Pitch, Reverb, Time, Drive, Noise, Liquid, Filter, Crush, Volume, Pan, Width**.
- **Характер звука:** Текстурный, ритмический — создаёт space и rhythmic life, а не heavy-handed обработку.
- **Ключевые параметры:** **Drawable LFO waveforms**, reactive envelope followers, **3-band multiband** для каждого эффекта.
- **Лучшее применение:** Rhythmic gating, sidechaining, "ear candy" и movement для статичных пэдов и лидов.

### 18. ShaperBox 2 (Cableguys)
- **Что делает:** Улучшенная версия ShaperBox с расширенным LFO и multiband системой.
- **Уникальные фичи v2:** **"Air" preset в Crush module** для уникального top-end presence, **multiband sidechaining** — duck только определённых частот.
- **Характер звука:** Отличный для **subtle texturing** при низком global mix.
- **Genre Tricks:**
  - **Trap:** Ducking только низов баса при ударе kick, сохраняя mids/highs для лучшей трансляции на маленьких динамиках.
  - **Drill:** "Stutter gates" на vocal samples через stepped LFO waveforms.
- **vs Multipass:** ShaperBox = drawable LFO + sidechain focus; Multipass = Snapin модульность.
