---
title: Стандарты громкости для стриминга 2026
tags: [mastering, loudness, lufs, streaming]
date: 2026-03-12
source: session
---

# Streaming Loudness Standards 2026

## Целевая громкость по платформам

| Платформа | Target LUFS | Ceiling | Примечание |
|-----------|-------------|---------|------------|
| Spotify | **-14 LUFS** | -1.0 dBTP | Нормализация включена по умолчанию |
| Apple Music | **-16 LUFS** | -1.0 dBTP | Sound Check |
| YouTube | **-14 LUFS** | -1.0 dBTP | Нормализует вниз |
| Tidal | **-14 LUFS** | -1.0 dBTP | HiFi |
| SoundCloud | Нет нормализации | -0.3 dBTP | Можно громче |

## Рекомендация
- Мастер на **-14 LUFS** — оптимально для большинства платформ
- True Peak ceiling: **-1.0 dBTP** (защита от клиппинга при кодировании)
- Dynamic range (crest factor): **6-10 dB** для R&B/Pop

## Mastering Chain (FabFilter)

### 1. EQ (Pro-Q 3)
- HP 20Hz steep
- Low shelf +1dB at 100Hz (вес)
- Air shelf +1dB at 12kHz

### 2. Glue Compression (Pro-C 2)
- Style: Bus
- Ratio: 2:1
- Attack: 30ms
- Release: auto
- GR: 1-2dB max

### 3. Multiband (Pro-MB)
- 4 bands
- Ratio: 1.5:1 per band
- GR: 1-2dB per band
- Цель: выровнять частотный баланс

### 4. Stereo (Ozone Imager)
- Mono below 200Hz
- Slight widen 200Hz-2kHz
- Natural above 2kHz

### 5. Limiter (Pro-L 2)
- Style: Modern
- Target: -14 LUFS
- Ceiling: -1.0 dBTP
- Lookahead: 2ms

## Частотный баланс — R&B референс

| Полоса | Диапазон | Уровень (отн.) |
|--------|----------|----------------|
| Sub | 20-60 Hz | -8 dB |
| Low | 60-250 Hz | -4.5 dB |
| Low Mid | 250-500 Hz | -6 dB |
| Mid | 500-2000 Hz | -5 dB |
| High Mid | 2-4 kHz | -8 dB |
| High | 4-12 kHz | -10 dB |
| Air | 12-20 kHz | -18 dB |

## Что проверять перед релизом
- [ ] LUFS в диапазоне -13...-15
- [ ] True Peak < -1.0 dBTP
- [ ] Нет клиппинга
- [ ] Моно-совместимость (проверить phase)
- [ ] Stereo width адекватный
- [ ] Низ не грязный (проверить на наушниках + мониторах)
