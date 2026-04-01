---
title: "Stereo Processing, Vocal Chains & Channel Strips — Detailed Reference"
tags: [plugins, stereo, vocal-chain, channel-strip, reference]
source: NotebookLM Deep Research (fb8787d0-7650-4e07-9691-a0c9b6a43749)
date: 2026-03-19
---

# Stereo Processing, Vocal Chains & Channel Strips — Detailed Reference

## GROUP 2: STEREO PROCESSING (12 plugins)

### I. Widening

#### MicroShift & LittleMicroShift (Soundtoys)
- **Sound Character:** Лёгкий, широкий и "дорогой". Эмуляция классического Eventide H3000 pitch-shifting widening.
- **Механизм:** Микро-питч-сдвиги + малые задержки → плотный, широкий саундстейдж, стабильнее чем хорус.
- **Параметры:** Detune (степень pitch shift), Delay (время offset), 3 стиля.
- **Best Use:** R&B бэк-вокальные стеки или синты на края саундстейджа.
- **Рекомендации:** **Style 2** — самый чистый и широкий звук для вокала.
- **Genre Trick:** Добавляет "air" и dimension к высокочастотным элементам (пэды, атмосфера).
- **Signal Chain:** Лучше на **Send/Return** шине для сохранения фокуса dry-сигнала и предотвращения полной фазовой отмены.
- **Внимание:** Не моно-совместим при агрессивном использовании.

#### MStereoSpread (MeldaProduction)
- **Sound Character:** Современный, "тайтовый", исключительно широкий.
- **Механизм:** **Spectral Generator** — разделяет сигнал на частотные полосы и панорамирует их попеременно L/R.
- **Best Use:** Агрессивная ширина в Pop и Electronic.
- **Внимание:** Фазовые проблемы с быстрыми транзиентами (drums, piano).

#### PSP StereoEnhancer
- **Sound Character:** От тонкого до экстремального пространственного расширения.
- **Key Features:** 3 режима операции для акустических инструментов и слабых стерео-треков.
- **Best Use:** Улучшение пространственного измерения стерео-треков на recording/mixing/mastering.

#### PSP PseudoStereo
- **Sound Character:** Имитация записи парой микрофонов, натуральная глубина.
- **Key Features:** Моно→стерео конверсия.
- **Best Use:** Добавление жизни к **моно MIDI drum сэмплам** или ремастеринг моно-треков.

---

### II. Imaging & Control

#### MStereoExpander (MeldaProduction)
- **Sound Character:** Чистый, прозрачный Mid/Side widening.
- **USP:** Исключительно **моно-совместимый**, низкий CPU.
- **Best Use:** Расширение стерео-трека без тяжёлых фазовых проблем.

#### MStereoGenerator (MeldaProduction)
- **Sound Character:** Натуральный, органический стерео imaging.
- **Best Use:** Акустические инструменты с реалистичным ощущением пространства.

#### PSP StereoController
- **Sound Character:** Профессиональный стерео "фиксер" и процессор поля.
- **Key Features:** **Stability control** (L/R баланс без сдвига фантомного центра) + встроенный delay (до 2ms) для коррекции фазового рассогласования микрофонов.
- **Best Use:** Коррекция **drum overhead phase alignment** или стерео-дисбаланса при мастеринге.

#### Stereo_Imager_D (A.O.M.)
- **Sound Character:** Истинное стерео расширение с сохранением транзиентов и тонального баланса.
- **Key Features:** **Correlation-based decomposition** — разделяет L/R на L'/Center/R' вместо стандартного Mid/Side.
- **USP:** Предотвращает "поломку" тонального баланса, которую часто создают M/S плагины.

---

### III. Analysis

#### MStereoScope (MeldaProduction)
- **Функция:** Визуальный мониторинг стерео-поля и распределения энергии.

#### PSP StereoAnalyser
- **Функция:** Измерение L/R и M/S уровней с **осциллоскопом** для обнаружения фазовых ошибок и баланса.
- **USP:** Peak hold + текстовый вывод пиковых уровней.

---

## GROUP 3: VOCAL CHAINS

### Nectar 3 (iZotope)
- **Sound Character:** Современный, отполированный, комплексный.
- **Key Features:**
  - **Vocal Assistant (AI)** — анализирует и предлагает цепочку обработки.
  - **Follow EQ** — динамически отслеживает фундаментальную частоту для удаления резонансов.
- **Best Use:** **Pop/R&B вокал** с хирургическим контролем резонансов + качественный де-эссер.
- **CPU:** **Очень высокий** — сложно запустить много инстансов в большой сессии.
- **Genre Trick:** Follow EQ сохраняет чистоту вокала даже при движении певца по регистру.

---

## GROUP 4: CHANNEL STRIPS

### SSL Native Channel Strip 2
- **Sound Character:** Чистый, мощный — звучит как **"новая консоль"**, а не vintage эмуляция.
- **Key Features:**
  - Переключение **E-Series** (агрессивный) и **G-Series** (утончённый) EQ и dynamics.
  - Встроенный **real-time spectrum analyzer** в EQ секции.
- **Dynamics:** Быстрый VCA компрессор (атака 3ms) для "smack" + легендарный Gate/Expander.
- **Best Use:** **Центральный рабочий инструмент** для лид-вокала и drum bus в R&B и Trap.
- **Genre Trick:** **Expander с быстрым release** на Trap/Drill drum shells — преувеличивает начальный "pop".
- **Signal Chain:** Ставится рано (Insert 2) для основного тонального и динамического формирования.

### UltraChannel (Eventide)
- **Sound Character:** Агрессивный, способен на радикальные динамические эффекты.
- **Key Features:** **O-Pressor** (экстремальная компрессия) + модуль **MicroPitch** widening.
- **USP:** **Перестраиваемая цепочка сигнала** — гибкий routing EQ, Gate и Dynamics модулей.
- **Best Use:** **Экспериментальные вокальные стили** или агрессивная обработка ударных.
- **vs SSL:** Более универсален для sound design, но дольше настраивается.
