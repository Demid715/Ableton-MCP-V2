---
title: 808 Bass — Sound Design
tags: [beatmaking, 808, bass, serum, vital]
date: 2026-03-12
source: session
---

# 808 Bass Design

## Serum 808

### Базовый патч
1. **OSC A:** Sine wave, no unison
2. **Sub OSC:** On, -12 semitones, sine
3. **ENV:** Attack 0ms, Decay 2-3s, Sustain 0%, Release 200ms
4. **Filter:** LP 24dB, cutoff ~300Hz, envelope mod
5. **Distortion:** Tube, drive 20-40%
6. **Glide:** On, 50-100ms (для slides между нотами)

### Варианты
- **Clean 808:** Без distortion, чистый sine
- **Distorted 808:** Heavy tube/tape saturation, FabFilter Saturn
- **Melodic 808:** Longer decay (3-4s), slight pitch envelope

## Vital 808
- Аналогичный подход, но Vital имеет встроенный pitch warp
- Spectral warp для уникальных текстур

## Обработка в миксе
1. **EQ:** High-pass 25-30Hz (убрать sub-rumble), shelf boost 50-60Hz
2. **Compression:** FabFilter Pro-C 2, ratio 4:1, fast attack
3. **Saturation:** FabFilter Saturn — multiband, только выше 200Hz (чтобы бас был слышен на маленьких колонках)
4. **Sidechain:** От кика, -3 to -6dB duck

## Диапазон нот
- Оптимально: **C1–G2** (33–98 Hz)
- Ниже C1 — грязь, выше G2 — теряет вес
