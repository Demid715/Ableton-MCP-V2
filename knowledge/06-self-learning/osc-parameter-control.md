---
title: "OSC Parameter Control — что работает, что нет"
tags: [osc, ableton, parameters, plugins, critical]
date: 2026-03-20
source: self-learning
session: cosmic-synth-track
---

## КРИТИЧЕСКИ ВАЖНО: Bulk vs Single Parameter Set

### НЕ РАБОТАЕТ (параметры не применяются):
```
/live/device/set/parameters/value [track_id, device_id, val0, val1, val2, ...]
```
Bulk-команда отправляет все параметры разом, но значения **не применяются к плагину**.
UI плагина не меняется, звук не меняется. Значения могут "приниматься" на уровне OSC,
но Ableton их игнорирует.

### РАБОТАЕТ (параметры применяются мгновенно):
```
/live/device/set/parameter/value [track_id, device_id, param_id, value]
```
Одиночная команда — **по одному параметру за раз**. Каждый вызов надёжно меняет
и значение, и UI плагина. Задержка 50ms между командами достаточна.

### Проверка что значение применилось:
```
/live/device/get/parameter/value [track_id, device_id, param_id]
→ возвращает (track_id, device_id, param_id, actual_value)
```

## Маппинг нормализованных значений (0.0–1.0)

Все параметры в AbletonOSC нормализованы от 0.0 до 1.0. Маппинг зависит от плагина.

### EQ Eight (Ableton native):
- **Filter Type**: целые числа (0=12dB LP, 1=24dB HP, 2=48dB HP, 3=Bell, 4=Notch, 5=High Shelf, 6=Low Shelf)
- **Frequency**: логарифмическая шкала (0.08≈40Hz, 0.33≈300Hz, 0.55≈2.5kHz, 0.77≈8kHz, 0.97≈18kHz)
- **Gain**: 0.0 = 0dB (НЕ минус!), 0.5 = 0dB середина, диапазон ±15dB. Примерно: 0.4≈-3dB, 0.57≈+2dB, 0.63≈+4dB
- **Output Gain**: 0.5 ≈ 0dB, 0.65 ≈ +3dB
- Каждый Band имеет 5 параметров (On, Type, Freq, Gain, Q) × 2 (A/B)
- Band N A-side начинается с param_id: 4 + (N-1)*10

### ShimmerVerb (Eventide):
- **Input/Output Level**: 0.75 ≈ 0dB (unity gain). 1.0 = слишком громко, 0.7 = чуть тише
- **Mix**: 0.45 → показывает "29" в UI (не линейный маппинг!)
- **Verb Decay/Size**: примерно линейные, 0.75/0.85 = длинный хвост
- **Pitch A/B**: 0.75 → 1193 cents (≈октава), 0.58 → 497 cents (≈квинта)
- **Feedback**: 0.5 = умеренный, осторожно выше 0.7 (может самовозбуждаться)

### EchoBoy (Soundtoys):
- **Output**: 0.5 ≈ 0dB (unity). 0.7 = слишком громко!
- **Mix**: 0.25 = 25% wet — хороший баланс для delay
- **Feedback**: 0.35 = умеренные повторы
- **Saturation**: 0.25 = тёплый, subtile
- **HighCut**: 0.6 = тёмные эхо (космический вайб)
- **BeatSync**: 1.0 = ON (синхронизация с темпом)

## Уровни громкости — золотые правила

1. **Никогда не ставь Input/Output в 1.0** — будет перегруз
2. **Unity gain** для большинства плагинов ≈ 0.5 (EQ Eight) или 0.75 (Eventide)
3. **После настройки эффектов ВСЕГДА проверяй громкость** — цепочка эффектов может усилить сигнал на 6-12 dB
4. **Безопасный подход**: начинай с низких значений Mix/Output, поднимай постепенно

## Шаблон быстрой настройки плагина через OSC

```python
from pythonosc.udp_client import SimpleUDPClient
import time

client = SimpleUDPClient('127.0.0.1', 11000)

def set_param(track, device, param_id, value):
    """Единственный надёжный способ установки параметра."""
    client.send_message('/live/device/set/parameter/value',
                        [track, device, param_id, float(value)])
    time.sleep(0.05)  # 50ms между командами

def get_param_names(track, device):
    """Сначала ВСЕГДА читай имена параметров — они разные у каждого плагина."""
    # /live/device/get/parameters/name [track, device]
    # → возвращает (track, device, name0, name1, name2, ...)
    pass

# АЛГОРИТМ:
# 1. get/parameters/name → узнать имена и индексы
# 2. set/parameter/value → по одному параметру
# 3. get/parameter/value → проверить что применилось
```

## VST плагины: доступность параметров

### НЕ РАБОТАЕТ — закрытые плагины (0-1 параметр через OSC):
- **Omnisphere** (VST2 и VST3) — только "Device On". Spectrasonics не пробрасывает параметры.
  Configure mode в Ableton НЕ помогает — ручки не добавляются.
- **Serum** (VST2 / Serum_x64) — только "Device On". Configure тоже не добавляет параметры.
  VST3 версия Serum не установлена у пользователя.

### РАБОТАЕТ — полный доступ:
- **Ableton native устройства** (EQ Eight, Wavetable, Drift, Compressor и т.д.) — ВСЕ параметры доступны автоматически.
  - EQ Eight: 84 параметра
  - Wavetable: 93 параметра
- **Eventide ShimmerVerb** (VST): 20 параметров — всё доступно
- **Soundtoys EchoBoy** (VST): 27 параметров — всё доступно

### Правило: для полного контроля через OSC используй Ableton native инструменты
- **Wavetable** — мощный wavetable синт, 93 параметра
- **Drift** — аналоговый синт
- **Operator** — FM синтез
- Если нужен VST (Omnisphere, Serum) — настройки только вручную

## EQ Eight — типы фильтров (ВНИМАНИЕ!)

### Filter Type значения:
- 0 = 12dB/oct Low Cut (HP)
- 1 = 24dB/oct Low Cut (HP)
- 2 = 48dB/oct Low Cut (HP)
- 3 = Bell
- 4 = Notch
- 5 = High Shelf
- **6 = Low Shelf — ОСТОРОЖНО! При неправильном gain работает как Low Pass и срезает верха!**
- 7 = 12dB/oct High Cut (LP)
- 8 = 24dB/oct High Cut (LP)

### БЕЗОПАСНЫЙ подход к EQ:
- **Используй Bell (type 3)** для бустов/катов — предсказуемый результат
- **Избегай Shelf (type 5, 6)** — маппинг gain непредсказуем, может резать весь спектр
- **Начинай с выключенных бэндов**, включай по одному, проверяй визуально
- **Gain 0.5 = 0dB**, ниже = cut, выше = boost. Но диапазон нелинейный

## Sound Design — что работало для космического пэда

### Wavetable — рабочая конфигурация "Cosmic Pad":
- **Osc 1 + Osc 2**: оба включены, разный detune (0.52 и 0.55) — хорус-эффект
- **Osc панорама**: Osc1 влево (0.35), Osc2 вправо (0.65) — стерео ширина
- **Amp Envelope**: Attack 0.75 (медленный), Sustain 0.95 (высокий), Release 0.85 (длинный) — плавность
- **LFO на WT Position**: медленный (rate 0.2), без ретриггера — живой дрейф звука
- **Unison 0.7** — широкий звук
- **Glide 0.5** — плавные переходы между нотами
- **Sub OFF** — добавляет кашу и тревожность, не подходит для эфирного пэда

### Что НЕ работало:
- **Sub осциллятор** для низов пэда — добавляет грязь и тревожное звучание
- **EQ буст на 150Hz** — у Wavetable пэда нет энергии в этом диапазоне, бустить нечего
- **EQ буст на 300Hz** — добавляет кашу
- **Агрессивные EQ каты** (-4dB на 400Hz, -2.5dB на 1kHz) — срезают всё полезное
- **Shelf фильтры** (type 5/6 в EQ Eight) — непредсказуемое поведение через OSC

### Рабочая цепочка эффектов:
1. **EQ Eight**: минимальный — только Bell +2dB на 10kHz (воздух). Остальное OFF
2. **ShimmerVerb**: Mix 55%, Size 0.9, Decay 0.85, Pitch A 0.85 (shimmer), Feedback 0.6 — "тарелка НЛО"
3. **EchoBoy**: Mix 30%, Feedback 40%, HighCut 0.55 (тёмные эхо), BeatSync ON

### Мелодия для космического пэда:
- **4 длинных ноты** за 4 такта (3-4 бита каждая) — много пространства
- **D dorian**: A4 → C5 → B4 → G4
- Длинные ноты + длинный release = ноты перетекают друг в друга
- Меньше нот = больше "космоса" между ними

## Эффекты тремоло/мерцания — что НЕ работало

### LFO внутри Wavetable для тремоло — ПЛОХО:
- LFO 2 с быстрым rate и синком к темпу — звук стал хуже, не тот эффект
- Wavetable LFO слишком грубый для тонкого мерцания
- Вывод: не трогай LFO Wavetable для ритмических эффектов, оставь для медленного дрейфа

### Auto Pan как тремоло — РАБОТАЕТ, но:
- Auto Pan в режиме Amplitude = ритмичный тремоло, синхронизированный с темпом
- Проблема: работает ПОСТОЯННО — нельзя включить только на конец лупа
- Для эффекта "только в конце" Auto Pan не подходит

### Быстрые MIDI ноты как замена тремоло — НЕ ТОТ ЭФФЕКТ:
- Добавление быстрых коротких нот (16th) вместо длинной ноты
- С медленным attack pad-синтезатора быстрые ноты не успевают "открыться"
- Мерцание не слышно — pad envelope слишком медленная
- Вывод: ритмические MIDI трюки не работают с pad-звуками

### Что могло бы работать (не пробовали):
- **Sidechain compression** от ghost kick — pump-эффект
- **Gate** с синком к темпу — чистое ритмическое мерцание
- **Clip automation** на volume в конце лупа — точечный контроль
- **Отдельный трек** с коротким synth stab поверх пэда в нужный момент

## Удаление нот из клипа — ОСТОРОЖНО!

### Формат remove/notes:
```
/live/clip/remove/notes [track, clip, pitch_min, pitch_max, time_start, time_end]
```
- pitch_min и pitch_max — это НЕ один pitch! Это ДИАПАЗОН
- `[5, 0, 36, 36, 0.0, 16.0]` удаляет pitch 36 — но может задеть соседние
- При удалении одного инструмента (kick) другие (clap, hh) могут пропасть
- **БЕЗОПАСНЫЙ подход**: после remove/notes ВСЕГДА проверять что осталось и добавлять потерянное

## AbletonOSC: не поддерживается

- `/live/device/delete` — НЕТ (удаление устройств)
- `/live/track/add/device` — НЕТ (загрузка устройств)
- `/live/song/get/master_volume` — НЕТ
- Arrangement View — НЕТ (только Session View клипы)
- Загрузка VST по имени — НЕТ (нужен .adg шаблон или ручная загрузка)

## Omnisphere STEAM — расположение пресетов

- Установка: `E:/Music/Spectrasonics Omnisphere 2.8.1c RePack by vkDanilov+Libraries+Sonic Extensions/`
- STEAM путь: `.../Spectrasonics/STEAM/Omnisphere/Settings Library/Patches/`
- Factory библиотеки: Omnisphere Library.db, Atmosphere Library.db, Hardware Library.db, Moog Tribute Library.db
- .db файлы = UTF-8 XML с индексом всех пресетов (можно грепать имена)
- .prt_omn = файлы пресетов в 3rd party папках
- Космические пресеты: "Interstellar Travels" (Atmosphere Library) — подтверждён рабочий
