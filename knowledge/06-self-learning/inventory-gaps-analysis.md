---
title: Анализ пробелов после инвентаризации NotebookLM
tags: [meta, inventory, gaps, task-28]
date: 2026-03-13
source: self-learning
session: task-28-inventory
---

# Анализ пробелов: что есть в источниках, но НЕ попало в knowledge файлы

## Статус: ✅ ВСЕ ПРОБЕЛЫ ЗАПОЛНЕНЫ (2026-03-14, развёрнуто из NotebookLM)

## Файлы инвентаризаций (tool-results):
- Music Theory: mcp-notebooklm-mcp-notebook_query-1773412936713.txt (15393 chars)
- Beatmaking: toolu_01LT42acjsDwhhfDonC9mikA.txt (10839 chars)
- Vocal Processing: toolu_01XLfLz4dZJMXtw2zJaAZQAp.txt (11022 chars)
- Mixing/Mastering: mcp-notebooklm-mcp-notebook_query-1773413082350.txt (7183 chars)
- Music Trends: mcp-notebooklm-mcp-notebook_query-1773413131087.txt (11957 chars)

---

## ПРОБЕЛЫ по разделам (что добавить в knowledge файлы):

### 01 - Music Trends (music-trends-2026-analysis.md)
НОВОЕ из инвентаризации:
- Глобальная выручка: $29.6B (+4.8%), стриминг $20.4B (69%)
- Spotify: $11B выплат, 752M платных подписчиков, 100K+ новых треков/день
- Royalty Pyramid: 80 артистов >$10M, 1540 >$1M, 13800 >$100K, 81100 >$10K
- DIY артисты: ~50% всех роялти на Spotify
- Suno: ~100M пользователей, оценка $2.45B, Suno Studio с MIDI export
- Synplant 2: Genopatch нейросеть для воссоздания синтеза из аудио
- Project LYDIA (Roland): гитарная педаль на Raspberry Pi 5 с нейросетями
- BIAS X: Text-to-Tone, обучено на 1M тонов и 200 усилителях
- ACE-Step: генерация 4-мин песни за 20 сек, поддержка inpainting
- SAM Audio (Meta): изоляция звука по текстовой подсказке
- Spotify lossless (FLAC 24-bit/44.1kHz)
- AI copyright: полностью AI = нет авторского права (решение 01/2026)
- Brazilian Funk +36%, K-Pop +31%, Latin Trap +29%, Reggaeton +24%
- Mandopop/C-pop: Sony Music China, 3700 треков/год
- Живые концерты: Beyoncé $407M, Oasis $405M, Coldplay $390M (2.9M билетов)
- TikTok: 8/10 №1 Billboard имели виральный момент, Add to Music App 3B+ сохранений
- Bad Bunny: 19.8B стримов (№1 мира), Lady Gaga + Bruno Mars: 1.7B стримов
- VR концерты: Fortnite 14.3M одновременных, рынок $100.96B к 2026
- Coachella 2026: Sabrina Carpenter, Justin Bieber, Karol G

### 02 - Music Theory (music-theory-complete.md)
НОВОЕ из инвентаризации:
- Полная классификация интервалов с полутонами (P1=0, m2=1, M2=2, m3=3, M3=4, P4=5, TT=6, P5=7, m6=8, M6=9, m7=10, M7=11, P8=12)
- Правило обращения: сумма ступеней = 9
- Энгармонизм (C#=Db)
- Полиритмия: 3:2 (гемиола), 4:3, 5:4, 7:4
- Гемиола: 3 группы по 2 ноты в 6/8 = эффект 3/4
- Подразделение (subdivision) как ментальный приём
- Кадансы: Authentic (V→I), Plagal (IV→I), Half (→V), Deceptive (V→vi)
- Кадансовый квартсекстаккорд (I 6/4)
- Backdoor Progression: iv7→bVII7→I (Fm7–Bb7–C)
- Turnaround: vi–ii–V–I
- 12-тактовый блюз: I-I-I-I, IV-IV-I-I, V-IV-I-I
- Неаккордовые звуки: passing, neighbor, suspension, appoggiatura, escape, anticipation
- Структура песни: ABABCB, AABA (32-тактовая)
- Порядок знаков: диезы F-C-G-D-A-E-B, бемоли B-E-A-D-G-C-F

### 03 - Beatmaking (beatmaking-complete.md)
НОВОЕ из инвентаризации:
- Massive X: 2 osc, 10 режимов чтения, 17 модуляций, 9 фильтров
- Vital: 3 osc, 6 DAHDSR, 8 LFO
- Omnisphere: 14000+ звуков
- BA-1 (Baby Audio): эмуляция Yamaha CS01
- SubGen (SSL): sub-octave генератор
- Tomofon (Klevgrand): сэмпл-фрагментация
- Spawn (Sauceware): AI-генератор MIDI, 4 модели
- BBC Symphony Orchestra Discover: 34 инструмента, 47 техник (бесплатно)
- 808 FM: Carrier 40-60Hz, Modulator 300-800Hz, depth 10-15%, attack <15ms
- 808 Pitch: падение 24 semitones за 40-60ms, ENV2 Decay 143ms
- 808 Noise layer: AC hum 1 для "шипения"
- 808 Layering: sub (45-55Hz моно) + октава выше (90-110Hz) с HP 200Hz + сатурация
- Granular Layering: зёрна 10-30ms, density 4x-8x/sec, HP 3kHz для мерцания
- Drill Hi-Hat: 7 вариаций (basic, triplets, triple double, ghost, note down, peaks/valleys, ascend/descend)
- Humanization: ±3-5ms off-grid, velocity 65-95, Groove Quantize
- 808 Automation: Decay/Release реальное время (verse 400/300ms, chorus 700/500ms)
- Neutron 5: Unmask модуль + Clipper
- Spiff (Oeksound): адаптивный транзиент-процессор
- Transgressor 3: раздельный EQ для Attack и Sustain
- Soothe2 на 808: 300-500Hz и 3-5kHz
- Bus Compression: 2:1, attack 30ms, release 100ms, GR 2-4dB

### 04 - Vocal Processing (vocal-processing-complete.md)
НОВОЕ из инвентаризации:
- Auto-Tune 2026: 2.3x быстрее на 192kHz, 35% эффективнее на 48kHz
- Правило 15/25 для Retune Speed
- Metamorph: офлайн трансформация голоса, 12+ моделей, импорт RVC .pth
- Pro-Q 4: режимы Zero Latency, Natural Phase, Linear Phase (5 уровней разрешения)
- Pro-Q 4 Spectral Density: выборочное подавление внутри полосы
- Slate Digital FG-DS 902: деэссер 800Hz-8kHz
- Waves Sibilance: Organic ReSynthesis, 4-10kHz
- Antares Vocal De-Esser: AI, раздельный контроль мягких (S,Sh,Z) и твёрдых (T,Ch,K)
- Techivation T-De-Esser 2: 3-9kHz, ratio 3:1
- 1176 настройки: Attack 3-5, Release 7, Ratio 4:1, GR 3-5dB на пиках
- LA-2A: Compress mode, GR 2-3dB постоянно, до 5dB на длинных нотах
- Waves R-Vox: одна ручка Comp + гейт
- Oxford Inflator: кнопка Curve для "тела"
- Brainworx Black Box HG-2: Pentode (чётные гармоники) vs Triode (агрессивный), цепь Air
- Tone Projects Kelvin: 10 моделей, Pre-EQ слайдер
- Vocal Market Chain: эмуляция LA-2A, Neve 1073, API 550A, Pultec EQP-1A, 12AX7
- Sidechain EQ настройки: Reverb→Vocal (2-5kHz, A:20-30ms, R:150-250ms), Synth→Vocal (1-3kHz, A:10-20ms, R:100ms)
- Delay типы: Slapback 50-120ms 1-2 повтора, Rock/Pop 100-300ms wet 20-40%, Ambient 500ms-2s wet 50-70%
- Modulation: Phaser (без задержки, all-pass), Flanger (1-5ms), Chorus (5-30ms)
- Haas Effect: до 30-40ms воспринимается как один звук

### 05 - Mixing/Mastering (mixing-mastering-complete.md)
НОВОЕ из инвентаризации:
- PLR (Peak-to-Loudness Ratio): >12 для высокого качества, мин >10
- LRA (Loudness Range): 6-12 LU выразительно, <4 LU статика
- PSR (Peak-to-Short-Term Ratio): >10 = хорошая динамика
- Short-term LUFS max: не превышать -10 LUFS
- Грэмми 2026: средний -8.41 LUFS, пики +2.18 dBTP (APT.)
- Spotify рекомендует -2 dBTP для громких треков (не только -1)
- Parallel compression drums (1176): Ratio 10:1, A:1-5ms, R:50-80ms, GR 10-15dB, подмешивание -15dB
- Parallel compression vocal: GR 3-6dB, подмешивание -12dB
- Parallel compression bass: только <150Hz, Ratio 3:1, Attack 60ms
- Sidechain по типам: Vocal/Synths R:2:1 A:50ms; Hats/Snare R:1.5:1; Reverb/Vocal R:3:1 A:5ms R:120ms; Dance Bus R:5:1 A:15ms R:100ms
- M/S mid cut: -1dB на 200Hz в Mid для разгрузки
- Soft Clipper drums: Threshold -3dB, mix 30%
- Hard Clipping master: 1-1.5dB перед лимитером
- Bus Compression mastering: 1.5:1...4:1, A:10ms, R:150ms/Auto
- Saturation mastering: Tube на СЧ, Tape на ВЧ (multiband)
- Dolby Atmos LFE: LPF 100-150Hz, спад 18-24dB/oct
- Binaural Render Modes: Off, Near (вокал), Mid (инструменты), Far (пэды)
- Apple Immersive Video: MV-HEVC, 4320x4320, 90fps, ASAF в MP4
- Phase tools: Sound Radix Auto-Align, Little Labs IBP
- Specialized: Schwabe Digital Gold Clip, Newfangled Elevate, Weiss MM-1
- Metering: Klangfreund Multimeter, ADPTR Metric AB
