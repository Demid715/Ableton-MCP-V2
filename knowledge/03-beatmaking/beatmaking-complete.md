---
title: Битмейкинг — полный гид по продакшну 2026
tags: [beatmaking, drums, 808, serum, vital, sound-design, sidechain, workflow]
date: 2026-03-13
source: notebooklm
---

# Битмейкинг — Полный гид 2026

## 1. Workflow создания бита

1. **Выбор BPM и жанра** — темп задаёт основу
2. **Ударные (Drum Pattern)** — kick + snare, затем hi-hats и перкуссия
3. **Мелодия и аккорды** — одна сильная мелодия лучше пяти слабых
4. **Басовая линия (808/Sub)** — ноты баса под корневые ноты аккордов
5. **Аранжировка** — intro, verse, chorus, bridge, outro + автоматизация
6. **Сведение** — EQ, компрессия, панорамирование, финальный мастеринг

---

## 2. 808 Bass Design

### Serum — базовый патч

| Параметр | Настройка |
|----------|-----------|
| **OSC A** | Sine wave (`Analog > Analog_BD_Sin`), октава -2 |
| **ENV 1 (Amp)** | Attack 0–5 ms, Decay 550–650 ms, Sustain 0, Release 400–500 ms |
| **ENV 2 (Pitch)** | → Master Tune/Semitone, Decay ~140 ms (thump) |
| **Filter** | MG Low 24, cutoff ~300 Hz |
| **Distortion** | Tube, drive 20–40% |
| **Glide** | Mono mode, Portamento 80–120 ms |

### 808 FM-синтез (продвинутый)
FM-модуляция придаёт 808-му резкий металлический оттенок и агрессивную текстуру:
- **Carrier:** синусоида на корневой ноте (40–60 Hz)
- **Modulator:** 2–3 октавы выше (300–800 Hz)
- **Depth:** начинать с 10–15%, увеличивать до появления металлических обертонов
- **Огибающая модулятора:** быстрая атака (<15 ms), короткий спад (200–300 ms) — металлический «укус» исчезает по мере затухания
- **Кривая:** экспоненциальная (не линейная) — жёсткий транзиент, затем естественное затухание
- **LPF:** если звук слишком резкий — LP на 2.5–3.5 kHz для сглаживания

### 808 Pitch Drop (Serum)
- **Падение:** 24 semitones за 40–60 ms — характерный «панч» в начале
- **Serum:** ENV 2 → Attack 0ms, Decay **143 ms**, Sustain 0%
- **Matrix:** Source = Env 2, Destination = Global → Mast.Tun, Amount — настроить по вкусу
- **Кривая:** экспоненциальная для более натурального звука
- **Тюнинг:** проверить через тюнер, ±30–50 центов обычно достаточно для коррекции

### 808 Layering (продвинутый)
- **Sub layer:** чистая синусоида 45–55 Hz, строго моно, без обработки
- **Октава выше:** дубликат на 90–110 Hz, HP 200 Hz + сатурация/дисторшн для верхних гармоник
- **Transient layer:** короткий удар (stick hit, filtered rim, foley), cut ниже 1 kHz, tail <40 ms — только для атаки
- **Mid layer (опц.):** мягкий percussive snap в 1–3 kHz для плотности в густых миксах
- **Noise layer:** AC hum 1 в Serum (Noise генератор, Direct Out), уровень по вкусу — ВЧ «шипение»
- **Phase check:** смещение sample start ±1–5 ms если звучит пусто
- **Bus:** group → glue compression 2:1, slow attack, fast release
- **Stereo imaging:** только на верхних слоях (>400 Hz), всегда тестировать в моно

### Granular Layering (текстуры поверх ударных)
- **Источник:** сэмпл с богатой текстурой (vinyl noise, shaker loop, капли воды)
- **Плагин:** Granulator II, Portal
- **Зёрна:** 10–30 ms, **density** 4x–8x/sec
- **HP Filter:** 3 kHz — только мерцание/воздух
- **Compression:** 2:1 для укрощения пиков
- **Pitch:** ±5 semitones для вариации; LFO (0.1Hz sine) на pitch/pan — тонкое движение в стерео

### Варианты 808
- **Clean:** чистый sine, без distortion, для R&B/Lo-fi
- **Distorted:** Tube/Tape saturation, FabFilter Saturn multiband (>200 Hz). Фильтровать после: cut >6 kHz, dip 300–500 Hz на -1.5 dB
- **Melodic:** длинный Decay (3–4s), Mono + Portamento для slides
- **Sub:** минимум гармоник, чистый фундамент

### Vital 808
- Аналогичный подход, встроенный pitch warp
- Spectral warp для уникальных текстур
- Бесплатная альтернатива Serum

### Обработка 808 в миксе
1. **EQ:** HP 25–30 Hz (sub-rumble), shelf boost 50–60 Hz
2. **Compression:** FabFilter Pro-C 2, ratio 4:1, fast attack
3. **Saturation:** FabFilter Saturn multiband, только >200 Hz
4. **Sidechain:** от кика, -3...-6 dB duck

### Диапазон нот: **C1–G2** (33–98 Hz)

---

## 3. Drum Programming по жанрам

### Trap (130–150 BPM)
- **Kick:** 1-я и 4-я доля такта 1, последние два восьмых такта 2
- **Snare:** 3-я доля каждого такта (позиция 9 в 16-step)
- **Hi-hats:** восьмые + rolls (1/32, triplets), варьировать velocity
- **Характер:** тяжёлые 808, быстрые перебежки хэтов

### Drill (140–150 BPM)
- **Hi-hats:** «skippy» паттерн — 7 вариаций:
  1. **Basic** — основа дрилла, фундамент для остальных техник
  2. **Triplets** — замена одиночных нот на триоли в определённых местах
  3. **Triple Double** — баланс триолей, двойных и одиночных (заполнение пространства)
  4. **Ghost** — заполнение пустот ghost-нотами (низкая velocity) для утолщения грува
  5. **Note Down** — понижение pitch последних нот паттерна (ловит ухо)
  6. **Peaks/Valleys** — акценты по громкости: нарастание и убывание на fill-нотах
  7. **Ascend/Descend** — постепенное нарастание или убывание velocity в паттерне
- **808:** sliding basslines, glide между нотами
- **Характер:** haunting мелодии + hard-hitting percussion

### House (120–130 BPM)
- **Kick:** four-on-the-floor (позиции 1, 5, 9, 13)
- **Clap/Snare:** на 2 и 4
- **Hi-hats:** offbeat восьмые
- **Характер:** стабильный грув, танцевальный

### R&B (70–120 BPM)
- **Характер:** медленный, bounce, классические drum machine звуки (LinnDrum)
- **Микро-тайминг:** смещение хэтов на 2–4 ms для drag/push
- **Velocity:** варьировать для human feel

### Afrobeats (95–115 BPM)
- Сложные синкопированные ритмы
- Богатая перкуссия, clave-based patterns
- Layered percussion

### Lo-fi (70–90 BPM)
- "Грязные" винтажные сэмплы
- Swing (смещение нот от сетки)
- Vinyl crackle, tape hiss overlay

### Reggaeton (85–105 BPM)
- **Dembow** ритм: boom-ch-boom-chick
- Kick + snare в характерном syncopated паттерне

### Pop (100–130 BPM)
- Чёткий kick на каждую долю
- Многослойные snare + clap
- Clean, polished production

---

## 4. Sound Design

### Синтезаторы — детальные характеристики

**Massive X** (NI, ~$200 в Komplete 14)
- 2 wavetable осциллятора с **10 режимами чтения** — кардинально разные результаты из одной волны
- **17 источников модуляции** (dual envelopes, quad LFOs), открытая маршрутизация
- **9 моделей фильтров** — характерный «slab of sound»
- Менее интуитивный чем Serum, но бесконечно мощнее для продвинутого саунд-дизайна

**Vital** (Matt Tytel, бесплатно / $99 Plus / $199 Pro)
- 3 wavetable осциллятора, **6 DAHDSR** огибающих, **8 LFO**
- **Спектральный морфинг (Spectral Warping):** трансформация форм волны в реальном времени — органические звуки, недоступные при обычном wavetable
- Встроенный редактор волновых таблиц, real-time спектральный анализатор
- Бесплатная версия покрывает **90%** возможностей платных конкурентов

**Omnisphere** (Spectrasonics, £377)
- **14,000+** заводских звуков, мощный движок + огромная библиотека сэмплов
- **Hardware Synth Integration** — управление плагином с аппаратных синтов
- Глубокие возможности модуляции и патч-дизайна
- «Ультимативный синтезатор» для film scoring, electronic, sound design

### Новые плагины 2025–2026

**BA-1 (Baby Audio)** — эмуляция Yamaha CS01 80s
- Увеличенная полифония, 2-й осциллятор с FM-синтезом
- Эффекты смоделированы по образцу стоечного оборудования 80-х (overdrive, reverb, chorus, delay)
- Sidechain input (Internal/External), кнопка Re-Gen для генерации патчей

**SubGen (SSL)** — субгармонический синтез
- Генерирует биполярную волну на **октаву ниже** оригинала
- 4 полосы синтеза с контролем gain, частоты и ширины стерео

**Tomofon (Klevgrand)** — сэмпл-фрагментация
- Разрезает аудио на части, stretch по времени и velocity
- Между гранулярным и wavetable синтезом — непредсказуемые результаты

**Spawn (Sauceware, $99)** — AI-генератор мелодий/аккордов/баса
- **4 модели AI** (было 1), загрузка VST3 звуков, экспорт аудио + MIDI

**BBC Symphony Orchestra Discover (Spitfire Audio)** — **бесплатно**
- 34 инструмента (strings, brass, woodwind, percussion), 47 техник исполнения
- Минимальные системные требования, 1 mix signal

### Синтезаторы по ролям

| Роль | Рекомендуемые VST | Заметки |
|------|------------------|---------|
| **Leads** | Serum 2, Vital, Diva | Массивные, спектральные, аналоговые |
| **Pads** | Omnisphere, Pigments, Vital | Атмосферные текстуры |
| **Plucks** | Serum 2, Soundtrap | Чёткие транзиенты |
| **Keys** | Kontakt 8, Spitfire LABS | Реалистичные пианино |
| **Bass** | Serum 2, Vital, Massive X | 808, sub, synth bass |

### Serum 2 — новые возможности (2025)

| Фича | Описание |
|------|----------|
| **3-й осциллятор** | 5 источников звука: 3 osc + sub + noise |
| **Типы синтеза** | Wavetable, Multisample (.sfz), Sample, Granular (256 grains), Spectral |
| **Эффекты** | Bode (freq shifter), Convolve (conv reverb), Utility, Overdrive, стакинг |
| **Routing** | 3 FX lanes: MAIN, BUS 1, BUS 2 — независимые цепочки |
| **Модуляция** | 10 LFO, 8 макросов, 4 огибающих с BPM sync, chaos modes |
| **MPE** | Полная поддержка для выразительного исполнения |
| **Арпеджиатор** | Встроенный 12-слотовый секвенсор |
| **Mix View** | Визуальный обзор всех маршрутов |

---

## 5. VST рекомендации

### Синтезаторы
- **Serum 2** ($249, free upgrade) — гибридный мульти-движковый
- **Vital** (бесплатно) — спектральный морфинг, отличная визуализация
- **Massive X** — NI экосистема
- **Arturia V Collection 11** — винтажные аналоговые эмуляции
- **Diva** (u-he) — самое аутентичное аналоговое звучание

### EQ
- **FabFilter Pro-Q 4** — индустриальный стандарт
- **TDR Nova** (бесплатно) — динамический EQ
- **ZL Equalizer 2** — CPU-эффективный

### Динамика
- **SPL Transient Designer Plus** — transient shaping
- **Waves Smack Attack** — трансиент контроль
- **kiloHearts Transient Shaper** (бесплатно)

### Эффекты
- **Valhalla SuperMassive** (бесплатно) — reverb/delay, режимы Gemini/Hydra
- **Soundtoys Decapitator** — аналоговая сатурация
- **iZotope Ozone 12** — мастеринг suite

---

## 6. Сайдчейн настройки

### Kick → Bass (808)
- **Ratio:** 4:1
- **Attack:** 5–10 ms
- **Release:** 70–110 ms
- **Цель:** прозрачное "ныряние", kick + bass как единое целое
- **Альтернатива:** Volume shaper (Kickstart 2, LFO Tool)

### Kick → Pads
- Более мягкие настройки, release длиннее
- Освобождение середины микса для пробивной силы кика

---

## 7. Layering техники

### Kicks (3 слоя)
1. **Sub** (40–80 Hz) — вес, тело
2. **Mid-punch** (80–200 Hz) — панч, удар
3. **Click-transient** (1–5 kHz) — атака, щелчок
- **Важно:** проверять фазовую совместимость слоёв!

### Snares (3 слоя)
1. **Основной snare** — тело
2. **Clap** — ширина
3. **High-frequency layer** — air, яркость

### Foley & текстуры
- Vinyl crackle, cloth rustling, footsteps — поверх hi-hats
- Paper crinkle поверх snare на -12 dB — organic текстура
- Особенно эффективно в lo-fi и hip-hop

---

## 8. Automation приёмы

- **Filter sweeps:** LP/HP автоматизация для переходов, кривые для драматизма
- **Reverb throws:** приглушение reverb когда вокал активен, "выброс" в паузах
- **Pitch risers:** автоматизация pitch, реверс хвостов ударных
- **Distortion automation:** 50% в verses → 80% в choruses для энергии
- **Velocity automation:** -10–15% в verses, 100% в chorus
- **808 Decay/Release realtime:** verse 400/300ms → chorus 700/500ms (автоматизация длины баса)

### Humanization
- **Timing:** ±3–5 ms off-grid — ранние удары звучат агрессивно, поздние — расслабленно. Kick обычно оставлять на сетке
- **Velocity:** диапазон 65–95 — имитация динамики живого барабанщика. Учитывать «доминантную руку» (одна рука чуть слабее)
- **Groove Quantize:** извлечь тайминг из живой записи → применить к своим MIDI-партиям (Pro Tools, Ableton, Logic, Cubase)
- **Рандомизация:** velocity + timing в MIDI-редакторе, ±4ms через groove pool или clip delay

### 808 Automation (verse vs chorus)
- **Verse:** Decay 400ms, Release 300ms — короткие хвосты, оставляют место для вокала
- **Chorus:** Decay 700ms, Release 500ms — длинные хвосты для низкочастотного присутствия
- Если синт поддерживает (Serum 2, FL Sampler) — привязать decay/release к MIDI velocity

---

## 8.5. Специализированные процессоры для ударных

**Neutron 5 (iZotope)**
- **Unmask:** автоматически вырезает конфликтующие частоты между инструментами (напр. kick из 808)
- **Clipper:** на drum bus добавляет панч без искажения пиков, увеличивает громкость

**Spiff (Oeksound, $159)**
- «Адаптивный транзиент-процессор» от создателей Soothe2
- Анализирует спектр → обрабатывает только области с транзиентами
- 5 полос контроля, кнопка **Delta** (соло обрабатываемого сигнала)
- Хирургическое удаление: finger squeaks на гитаре, mouth clicks на вокале, hi-hat bleed в snare mic
- Минус: высокая задержка (FFT), дорогой, не для live

**Transgressor 3 (Boz Digital Labs, $99)**
- **Раздельные EQ** для Attack и Sustain — переформирование тембра ударных
- Kick с тупой атакой? → Attack EQ boost 3–5 kHz. Snare с металлическим ring? → Sustain EQ notch 800 Hz
- Мост между динамическим контролем и тональным шейпингом

**Soothe2 на 808**
- Dynamic mode, подавление **300–500 Hz** (грязь) и **3–5 kHz** (резкость)
- Ловит buildup и overlapping energy в густых аранжировках

**Bus Compression (drum bus)**
- 2:1 ratio, attack 30ms, release 100ms, GR 2–4 dB
- Soft saturation (Kramer Tape / UAD Studer A800), input gain +3dB

---

## 9. Lo-fi Production

### RC-20 Retro Color / аналоги
- **Noise:** vinyl crackle, hum
- **Wobble:** детонация тона (tape wow & flutter)
- **Distort:** тёплое насыщение

### Текстуры
- Foley layering (смятая бумага, шаги)
- **FerricTDS mkII** (бесплатно) — tape saturation, Modern/Classic режимы
- Bitrate reduction для "грязного" характера

---

## 10. Hyperpop Production

- **BPM:** до 205
- **Pitch shifting:** formant shift +7.20 semitones ("бурундук")
- **Auto-Tune:** Speed 0.00 ms (мгновенная коррекция)
- **Bitcrushing:** Sample Rate 12 kHz, Bit Depth 8 (Redux в Ableton)
- **Layering:** максималистское наслоение искажённых синтов
- **Ширина:** synth chords развести по панораме, центр — для bass и vocal
- **Distortion:** Major Fuzz на drum bus (Drive A 58%, Drive B 67%)

---

## 11. FX Chains по жанрам

### Trap
- Tube distortion + LPF >6 kHz — "грязный" но контролируемый
- Dark reverb (короткий decay) + filtered delay

### R&B
- Lush plate reverb (Renaissance Reverb / Little Plate)
- Chorus для ширины, long tails

### EDM
- Valhalla SuperMassive (Gemini/Hydra режимы)
- Ping-pong delay + атмосферные хвосты

### Lo-fi
- RC-20 (tape + vinyl + wobble)
- Midrange reverb, цифровые артефакты

---

## 12. Vocal Chops как инструмент

- **Serum 2 Granular** — идеален для длинных вокальных сэмплов
- Разбиение на гранулы, контроль density/length/randomization
- Обрезка, реверс, настройка loop points в синтезаторе
- Вокал доминирует в 800 Hz – 4 kHz → вырезать инструменты в этой области
