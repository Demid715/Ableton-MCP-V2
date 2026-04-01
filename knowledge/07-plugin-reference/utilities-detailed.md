---
title: "Utilities — Detailed Plugin Reference"
tags: [plugins, utilities, alignment, metering, dither, calibration, reference]
source: NotebookLM Deep Research (9a0dd8b8-472f-45b3-a750-d2589045b9ac)
date: 2026-03-19
---

# Utilities — Detailed Reference (29 plugins)

## Key/Scale Detection

### 1. Auto-Key (iZotope)
- **Что делает:** Автоматическое определение тональности и лада через **machine learning и pitch-class profiling** — анализирует гармоническое содержание и определяет тональный центр.
- **Точность:** Высокая для чистых сессий (isolated vocals), может путаться с dense arrangements или heavily distorted samples.
- **Ключевые параметры:** **Detection Mode** (real-time vs file-based), **Scale Display** (Major/Minor/Chromatic), **Reference Tuning** (отклонения от A=440Hz), **IPC Sync**.
- **Уникальность:** **Inter-Plugin Communication (IPC)** — автоматически передаёт detected key/scale в Nectar 3 Plus, Ozone 11, VocalSynth 2.
- **Лучшее применение:** Sampling workflows — определение тональности unknown vinyl samples для гармонического согласования с синтами и 808.

---

## Eventide EQ

### 2. EQ45 (Eventide)
- **Что делает:** Эмуляция классического **Urei 545 parametric equalizer**.
- **Характер звука:** Elegant, analog "sweet spot" — surgical boosts/cuts без phase distortion цифровых EQ.
- **Ключевые параметры:** 4 полосы parametric EQ с **Gain и Width**, **24 dB/oct HP и LP Butterworth фильтры**, overload protection на -0.1 dBFS.
- **Лучшее применение:** Начало signal chain для corrective задач — вырезание "boxiness" в вокале.
- **Когда выбирать:** Surgical accuracy + analog character для corrective (не musical shelving) задач.

### 3. EQ65 (Eventide)
- **Что делает:** Эмуляция **Urei 565 filter set** — специализированный frequency elimination tool.
- **Отличие от EQ45:** EQ45 = parametric shaping; EQ65 = **notch и band-pass filtering** для удаления артефактов (hum, whistles, mechanical noise).
- **Ключевые параметры:** 2-band notch/band-pass, **36 dB/oct HP и LP фильтры**, уникальный **"Depth" control** для gradations notch attenuation.
- **Лучшее применение:** Очистка live recordings — удаление string resonances из acoustic guitars, "ringing" overtones в metallic snare.

---

## MeldaProduction — Alignment & Phase

### 4. MAutoAlign (MeldaProduction)
- **Что делает:** Автоматическое выравнивание фазы/задержки между треками через **cross-correlation алгоритм**.
- **Механизм:** Определяет exact delay в ms/samples и необходимый polarity flip для peak transient alignment.
- **Ключевые параметры:** **Group** (синхронизация конкретных типов треков), **Delay** (manual offset), **Spectral Phase Compensation** (Threshold, Smoothing, Depth).
- **Лучшее применение:** Multi-mic drum recording — alignment overheads и room mics к reference (Kick In) для low-end clarity и "snap".
- **vs manual alignment:** Sub-sample precision + экономия времени.

### 5. MAutoStereoFix (MeldaProduction)
- **Что делает:** Автоматическая коррекция стерео-проблем — **phantom center drift, spectral imbalance, phase-related narrowing**.
- **Механизм:** Анализ **Mid/Side relationship** → автоматический расчёт optimal levels, delays, equalization.
- **Ключевые параметры:** **Audition panel** (MS→LR encoding, channel swapping), **Automatic Fix panel** (Loudness, Delay, Spectrum, Phase fixes).
- **Лучшее применение:** Финализация stereo mic recordings (drum overheads, room mics), обеспечение **mono-compatibility** wide backing vocal stacks.

### 6. MFreeformPhase (MeldaProduction)
- **Что делает:** **Frequency-dependent phase rotation** через drawable interface — all-pass filtering.
- **Когда нужно:** Треки в одном frequency space cancel друг друга.
- **Ключевые параметры:** **Depth** (amount of shifting), **Quality** (FFT kernel → accuracy vs CPU), **Phase Adjustment graph**.
- **Лучшее применение:** Fixing "thin" vocal stacks — slight phase shift каждого layer для натурального "bloom".
- **Creative:** "Smearing" транзиентов — drums звучат "laser-like" или "squelchy".

---

## MeldaProduction — Volume & MIDI

### 7. MAutoVolume (MeldaProduction)
- **Что делает:** Intelligent gain controller — поддержание consistent target volume для вокала, баса, соло инструментов.
- **Отличие от компрессии:** Смотрит на **long-term volume** (не реагирует на transient peaks), использует smooth **fader-style movement** без изменения wave shape.
- **Ключевые параметры:** **Sensitivity** (response speed), **Look-ahead** (anticipate jumps), **Side-chain Reference**, **Max Gain** (limit boosts в тихих частях).
- **Лучшее применение:** Lead vocal "on top" плотного микса без часов manual fader automation или squashing лимитером.

### 8. MCCGenerator (MeldaProduction)
- **Что делает:** Генерирует до **8 MIDI CC values** из internal parameters через Melda modulation system (envelope followers, LFOs).
- **vs MidiShaper:** MidiShaper = drawable rhythmic LFO shapes; MCCGenerator = **техничнее и гибче**, любой internal modulator → MIDI data.
- **Лучшее применение:** Cross-parameter modulation — volume kick → "pump" reverb на lead synth, randomized MIDI "jitter" для vintage analog instability.

---

## MeldaProduction — Routing & System

### 9. MChannelMatrix (MeldaProduction)
- **Что делает:** "Swiss Army Knife" роутинга — mix и reroute **до 64 каналов** от main inputs и side-chains.
- **Лучшее применение:** Custom M/S processing (изолировать Side → delay → mix back), проверка **mono-compatibility stereo 808s** (flip phase одной стороны).
- **Когда использовать:** Ambisonics, surround (5.1, Atmos), VR audio — где стандартный DAW busing слишком сложен.

### 10. MMetronome (MeldaProduction)
- **Что делает:** Профессиональная альтернатива built-in метронома DAW с **high-quality audio samples** и **resizable visual feedback**.
- **Уникальность:** Visual "flash" вместо loud click — уменьшает **click bleed** в чувствительные микрофоны при записи.
- **Лучшее применение:** Dedicated "Click" track с independent tone и visual behavior.

### 11. MNoiseGenerator (MeldaProduction)
- **Что делает:** Генерация шума — **White** (constant energy/freq), **Pink** (constant energy/octave), **Brown** (1/f² power density) + probabilistic generators.
- **Лучшее применение:**
  - **Mixing reference:** "Pink Noise Mixing" техника для balanced frequency foundation.
  - **Sound design:** Добавление grit к hi-hats/snares.
  - **Technical testing:** Room acoustics, signal chain frequency responses.

### 12. MNotepad (MeldaProduction)
- **Что делает:** Интегрированный **text editor** как плагин — хранение комментариев, lyrics, notes внутри проекта.
- **Лучшее применение:** Large collaborative projects — lyrics, microphone settings, client mix notes привязаны к конкретному треку. Sample BPM/Key metadata не теряется.

### 13. MRecorder (MeldaProduction)
- **Что делает:** **Plugin-level recording** — захват аудио в любой точке plugin chain → WAV файл на диск.
- **vs DAW recording:** Для захвата "creative accidents" (manual filter modulations, randomized output) без complex routing на новый аудио-трек.
- **Лучшее применение:** В конце creative effects chain где результаты непредсказуемы.

### 14. MUtility (MeldaProduction)
- **Что делает:** Foundational "maintenance" tool — **gain, pan, phase inversion, stereo swap, DC blocker, delay**.
- **Ключевые параметры:** Все стандартные utility functions + **RMS и Envelope display** (точнее стандартных DAW peak meters).
- **Лучшее применение:** Первый плагин в chain для **gain staging**, последний для мониторинга и subsonic DC blocking.

---

## PSPaudioware — Enhancement & Dither

### 15. PSP MixBass2 (PSPaudioware)
- **Что делает:** Специализированный low-frequency processor — **low-frequency compression + harmonic generator** для upper harmonics основной bass частоты.
- **Механизм:** Psychoacoustic "missing fundamental" — слушатели на маленьких динамиках воспринимают sub-bass через сгенерированные гармоники.
- **Ключевые параметры:** **Punch section** (dynamically controlled filter для mid-range emphasis), dedicated **low-cut filter**.
- **vs EQ boost:** Добавляет **definition и warmth** без увеличения peak levels.
- **Лучшее применение:** 808 и percussion loops "knock" в Trap/Drill.
- **Signal Chain:** После corrective EQ, до финального лимитера.

### 16. PSP MixSync2 (PSPaudioware)
- **Что делает:** Time-alignment утилита для multi-mic recordings — коррекция phase cancellations через **sub-sample timing adjustments**.
- **Лучшее применение:** Alignment Top/Bottom snare mics, tightening vocal doubles к lead performance.
- **Signal Chain:** Рано — foundational utility для correct summing до дальнейшей обработки.

### 17. PSP MixTreble2 (PSPaudioware)
- **Что делает:** Комплексный high-frequency enhancement — 4 процессора: **hiss remover, stereo enhancer, transient enhancer, harmonics generator**.
- **Механизм:** Генерирует **новые high-frequency harmonics** (не просто boost существующих) — "air" и "sparkle" звучат expensive, не harsh.
- **Ключевые параметры:** **Transient Enhancer** (sharpness и closeness), **Harmonics Generator** (расширение frequency range).
- **vs EQ:** Когда source material "dull/flat" и нужна revitalization, а не просто boost.
- **Лучшее применение:** Crispness R&B вокалу, hi-hats cut через dense Trap arrangements.

### 18. PSP X-Dither (PSPaudioware)
- **Что делает:** Mastering-grade dithering с sophisticated **noise-shaping алгоритмами** — "прячет" dither noise в frequency ranges где слух менее чувствителен.
- **Качество:** Bob Katz отметил что алгоритмы делают **16-bit результат почти идентичным** 24-bit source.
- **Лучшее применение:** **Абсолютно последний плагин** в master chain перед bounce — любые volume changes после invalidate математическую рандомизацию.

---

## Eventide — Time Alignment

### 19. Precision Time Align (Eventide)
- **Что делает:** Surgical sub-sample delay с точностью до **1/64th sample** (microsecond accuracy).
- **Механизм:** Сдвиг трека вперёд/назад во времени для устранения comb filtering и low-frequency attenuation.
- **Ключевые параметры:** **Coarse и Fine Adjust**, **Phase Invert**, **Distance Entry** (feet/meters).
- **Лучшее применение:** Phase coherence между close и far mics на guitar cabinet или drum kit.
- **vs MAutoAlign:** Precision Time Align = manual, surgical, по слуху; MAutoAlign = automatic spectral analysis.

---

## Synchro Arts — Vocal Alignment

### 20. RevoiceProLinkVST (Synchro Arts)
- **Что делает:** Digital bridge для **real-time audio capture** из DAW в Revoice Pro standalone.
- **Workflow:** Link на DAW tracks → capture в Revoice → **SmartAlign и SmartPitch** для синхронизации timing и pitch → export обратно.
- **Ключевые параметры:** **Link Switch** (active в destination Revoice session).
- **Лучшее применение:** Alignment complex R&B/Pop vocal stacks где manual editing prohibitively time-consuming.

### 21. RevoiceProMonitorVST (Synchro Arts)
- **Что делает:** Обработка **audio output** из Revoice Pro (не input как Link) — мониторинг processed vocals через DAW mixer в контексте полного микса.
- **Отличие от Link:** Link = input (capture); Monitor = output (playback processed результатов).
- **Лучшее применение:** Process checks — убедиться что alignment не сделал вокал "too artificial" в контексте проекта.

---

## Monitor Calibration

### 22. Sonarworks Reference 4 (Sonarworks)
- **Что делает:** Калибровка мониторов/наушников через **inverse EQ curve** для "flat" frequency response.
- **Зачем:** Убирает **coloration динамиков и acoustic failures комнаты** → более уверенные mixing decisions.
- **Ключевые фичи:** Database калибровочных профилей для **500+ моделей наушников**, **Translation Check** (симуляция car/mobile).
- **ВАЖНО:** **Отключать перед export** — не должен быть active при bounce финального файла.

---

## Mathew Lane

### 23. TiCo (Mathew Lane)
- **Что делает:** "Speed-focused" процессор — **7 TiGHTNESS стилей** (compression) + **7 CoNTOUR стилей** (saturation/EQ с Tilt EQ concept).
- **Характер:** **Oxygen** = silky vocals, **Mercury** = master bus weight.
- **Ключевые параметры:** One-knob controls для обеих секций, **dry/wet mix** для parallel processing, **process order flip**.
- **Лучшее применение:** Everyday "go-to" для быстрого radio-ready sound.

---

## kiloHearts Snapins

### 24. kHs Gain (kiloHearts)
- **Что делает:** Простая gain utility — до **24 dB** boost/attenuation.
- **Snapin совместимость:** Phase Plant, Multipass, Snap Heap.
- **vs DAW fader:** Gain staging в начале chain, DAW faders остаются на unity (0 dB) для лучшей visual resolution.
- **Лучшее применение:** Fundamental building block в modular effects chains для precise level control между модулями.

### 25. kHs Haas (kiloHearts)
- **Что делает:** Stereo widening через **Haas effect (Precedence Effect)** — delay одного канала до **30ms**.
- **Ключевые параметры:** **Delay knob**, **Channel selector** (L/R).
- **Mono compatibility:** Осторожно — при слишком коротком delay signal может cancel при mono sum.
- **Snapin совместимость:** Полная.
- **Лучшее применение:** Widening mono synths или background guitars — простейший метод когда stereo info отсутствует.

### 26. kHs Resonator (kiloHearts)
- **Что делает:** Добавляет tonal character через **harmonic synthesis** — resonant band-pass filters подчёркивают конкретные гармоники.
- **Характер звука:** Metallic, vocal-like в зависимости от настроек.
- **Ключевые параметры:** **Pitch** (frequency of resonance), **Decay**, **Intensity**, **Timbre** (sawtooth vs square wave harmonic series).
- **Snapin совместимость:** Полная.
- **Лучшее применение:** Тональный характер к noise-based percussion — clap или hi-hat harmonically aligned с тональностью трека.

### 27. kHs Ring Mod (kiloHearts)
- **Что делает:** Ring modulation — умножение input на **internal carrier wave** (Sine/Noise) или sidechain input.
- **Характер звука:** Metallic, robotic, industrial.
- **Ключевые параметры:** **Frequency**, **Bias** (positive bias для secondary input), **Rectify** (rectification модулятора).
- **Snapin совместимость:** Полная.
- **vs MRingModulator:** kHs = simpler, high-speed industrial texture без complex multiband routing.
- **Лучшее применение:** Special effect transitions, добавление "edge" к Pop vocals.

### 28. kHs Stereo (kiloHearts)
- **Что делает:** Precision imaging — **M/S volume control** с visual **correlation meter**.
- **Ключевые параметры:** **Mid** (mono part volume), **Width** (stereo part volume), **Pan**.
- **Mono compatibility:** Integrated Stereo Meter — если в **red area**, сигнал out of phase и пропадёт в mono.
- **Snapin совместимость:** Полная.
- **Лучшее применение:** Финализация stereo image в конце chain.

### 29. kHs Tape Stop (kiloHearts)
- **Что делает:** Симуляция **spindown и speedup** аналоговой tape machine — organic, non-linear sound лучше стандартных digital pitch glides.
- **Ключевые параметры:** **Play button** (trigger motor), **Stop Time**, **Start Time**, **Curve** (speed curve).
- **Snapin совместимость:** Полная.
- **Signal Chain:** **Абсолютно последний эффект** на треке — чтобы все signals включая reverb tails были "stopped".
- **Лучшее применение:** DJ-style transitions в конце 4/8-bar phrases в Trap, Drill, Pop.
