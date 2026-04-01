---
title: AbletonOSC API Reference
tags: [ableton, osc, api, abletonosc, midi, control]
date: 2026-03-17
source: github-ideoforms/AbletonOSC
---

# AbletonOSC — Полный справочник API

## 1. Общие сведения

AbletonOSC — MIDI Remote Script для Ableton Live 11+, предоставляющий OSC-интерфейс ко всей [Live Object Model](https://docs.cycling74.com/max8/vignettes/live_object_model) API. Это **НЕ Max for Live** device, а именно Remote Script (папка Python-скриптов).

- **Порт отправки:** UDP `11000` (клиент → Ableton)
- **Порт ответов:** UDP `11001` (Ableton → клиент)
- **Статус:** beta, активно развивается
- **Репо:** `ideoforms/AbletonOSC`

---

## 2. Установка и настройка

1. Скачать zip репозитория, переименовать `AbletonOSC-master` → `AbletonOSC`
2. Скопировать в:
   - **Windows:** `\Users\[username]\Documents\Ableton\User Library\Remote Scripts`
   - **macOS:** `Macintosh HD/Users/[username]/Music/Ableton/User Library/Remote Scripts`
3. Перезапустить Ableton Live
4. `Preferences > Link / Tempo / MIDI` → Control Surface → выбрать **AbletonOSC**
5. Должно появиться: "AbletonOSC: Listening for OSC on port 11000"

Логи пишутся в `logs/abletonosc.log` внутри папки скрипта.

---

## 3. Application API

| Адрес | Параметры | Описание |
|-------|-----------|----------|
| `/live/test` | — | Тест соединения, возвращает 'ok' |
| `/live/application/get/version` | — | Версия Ableton (major, minor) |
| `/live/api/reload` | — | Перезагрузить код AbletonOSC (dev) |
| `/live/api/get/log_level` | — | Текущий уровень логов |
| `/live/api/set/log_level` | log_level | Уставить уровень: debug/info/warning/error/critical |
| `/live/api/show_message` | message | Показать сообщение в статус-баре Ableton |

**Автоматические уведомления:**
- `/live/startup` — при запуске AbletonOSC
- `/live/error` — при ошибках (+ детали в логах)

---

## 4. Song / Transport API

### Методы (действия)

| Адрес | Параметры | Описание |
|-------|-----------|----------|
| `/live/song/start_playing` | — | Старт воспроизведения |
| `/live/song/stop_playing` | — | Стоп |
| `/live/song/continue_playing` | — | Продолжить (resume) |
| `/live/song/stop_all_clips` | — | Остановить все клипы |
| `/live/song/capture_midi` | — | Захватить MIDI (Capture) |
| `/live/song/trigger_session_record` | — | Запись в Session |
| `/live/song/undo` | — | Отменить (Undo) |
| `/live/song/redo` | — | Повторить (Redo) |
| `/live/song/tap_tempo` | — | Tap Tempo |
| `/live/song/jump_by` | time (beats) | Прыгнуть на N битов |
| `/live/song/jump_to_next_cue` | — | К следующему cue marker |
| `/live/song/jump_to_prev_cue` | — | К предыдущему cue marker |
| `/live/song/cue_point/jump` | name/index | Прыгнуть к cue point |
| `/live/song/cue_point/add_or_delete` | — | Добавить/удалить cue point |
| `/live/song/cue_point/set/name` | index, name | Переименовать cue point |

### Создание/удаление треков и сцен

| Адрес | Параметры | Описание |
|-------|-----------|----------|
| `/live/song/create_midi_track` | index (-1=конец) | Создать MIDI трек |
| `/live/song/create_audio_track` | index (-1=конец) | Создать Audio трек |
| `/live/song/create_return_track` | — | Создать Return трек |
| `/live/song/create_scene` | index (-1=конец) | Создать сцену |
| `/live/song/delete_track` | track_index | Удалить трек |
| `/live/song/delete_return_track` | track_index | Удалить return трек |
| `/live/song/delete_scene` | scene_index | Удалить сцену |
| `/live/song/duplicate_track` | track_index | Дублировать трек |
| `/live/song/duplicate_scene` | scene_index | Дублировать сцену |

### Свойства Song (GET/SET)

**Чтение (GET):**

| Свойство | Описание |
|----------|----------|
| `tempo` | Темп (BPM) |
| `is_playing` | Играет ли сейчас |
| `current_song_time` | Текущая позиция (beats) |
| `song_length` | Длина arrangement (beats) |
| `signature_numerator` | Числитель размера |
| `signature_denominator` | Знаменатель размера |
| `loop` | Loop вкл/выкл |
| `loop_start` | Начало loop |
| `loop_length` | Длина loop |
| `metronome` | Метроном вкл/выкл |
| `record_mode` | Режим записи |
| `session_record` | Session Record вкл/выкл |
| `session_record_status` | Статус записи сессии |
| `arrangement_overdub` | Overdub в Arrangement |
| `groove_amount` | Groove Amount |
| `midi_recording_quantization` | Квантизация при записи MIDI |
| `clip_trigger_quantization` | Квантизация запуска клипов |
| `root_note` | Корневая нота |
| `scale_name` | Название гаммы |

**Запись (SET):** Все перечисленные выше свойства также доступны для записи через `/live/song/set/...`

**Bulk-запрос данных:**
```
/live/song/get/track_data 0 12 track.name clip.name clip.length
```
Запрашивает свойства треков 0-11 одним запросом — полезно для инициализации состояния.

### Beat Events

```
/live/song/start_listen/beat   → слушать каждый бит
/live/song/stop_listen/beat    → прекратить
```
Ответ приходит в `/live/song/get/beat` с номером бита.

---

## 5. View API (UI)

| Адрес | R/W | Описание |
|-------|-----|----------|
| `/live/view/get/selected_scene` | R | Выбранная сцена |
| `/live/view/get/selected_track` | R | Выбранный трек |
| `/live/view/get/selected_clip` | R | Выбранный клип (track, scene) |
| `/live/view/get/selected_device` | R | Выбранный девайс (track, device) |
| `/live/view/set/selected_scene` | W | Установить выбранную сцену |
| `/live/view/set/selected_track` | W | Установить выбранный трек |
| `/live/view/set/selected_clip` | W | Установить выбранный клип |
| `/live/view/set/selected_device` | W | Установить выбранный девайс |

Поддерживает `start_listen`/`stop_listen` для `selected_scene` и `selected_track`.

---

## 6. Track API

### Свойства треков (GET/SET)

| Свойство | GET | SET | Описание |
|----------|-----|-----|----------|
| `name` | ✅ | ✅ | Имя трека |
| `color` / `color_index` | ✅ | ✅ | Цвет трека |
| `volume` | ✅ | ✅ | Громкость (0.0-1.0) |
| `panning` | ✅ | ✅ | Панорама (-1.0 - 1.0) |
| `send` | ✅ | ✅ | Send (track_id, send_id, value) |
| `mute` | ✅ | ✅ | Мьют (1=on, 0=off) |
| `solo` | ✅ | ✅ | Соло (1=on, 0=off) |
| `arm` | ✅ | ✅ | Запись arm (1=on, 0=off) |
| `current_monitoring_state` | ✅ | ✅ | Мониторинг |
| `fold_state` | ✅ | ✅ | Свёрнута ли группа |
| `input_routing_type` | ✅ | ✅ | Тип входа |
| `input_routing_channel` | ✅ | ✅ | Канал входа |
| `output_routing_type` | ✅ | ✅ | Тип выхода |
| `output_routing_channel` | ✅ | ✅ | Канал выхода |

**Только чтение:**

| Свойство | Описание |
|----------|----------|
| `can_be_armed` | Можно ли arm трек |
| `has_audio_input/output` | Есть ли аудио вход/выход |
| `has_midi_input/output` | Есть ли MIDI вход/выход |
| `is_foldable` | Это группа? |
| `is_grouped` | Внутри группы? |
| `is_visible` | Виден ли трек |
| `playing_slot_index` | Текущий играющий слот |
| `fired_slot_index` | Запущенный слот |
| `output_meter_left/right/level` | Уровни выхода (для VU-метров) |

### Информация о клипах и девайсах трека

| Адрес | Описание |
|-------|----------|
| `/live/track/get/clips/name` | Имена всех клипов |
| `/live/track/get/clips/length` | Длины всех клипов |
| `/live/track/get/clips/color` | Цвета всех клипов |
| `/live/track/get/arrangement_clips/name` | Клипы в Arrangement |
| `/live/track/get/num_devices` | Кол-во девайсов |
| `/live/track/get/devices/name` | Имена девайсов |
| `/live/track/get/devices/type` | Типы девайсов |
| `/live/track/get/devices/class_name` | Class names девайсов |
| `/live/track/stop_all_clips` | Стоп всех клипов на треке |

---

## 7. Clip Slot API

| Адрес | Описание |
|-------|----------|
| `/live/clip_slot/fire` | Запустить слот (track, clip) |
| `/live/clip_slot/create_clip` | Создать клип (track, clip, length) |
| `/live/clip_slot/delete_clip` | Удалить клип |
| `/live/clip_slot/get/has_clip` | Есть ли клип в слоте |
| `/live/clip_slot/get/has_stop_button` | Есть ли кнопка стоп |
| `/live/clip_slot/set/has_stop_button` | Установить кнопку стоп |
| `/live/clip_slot/duplicate_clip_to` | Дублировать клип в другой слот |

---

## 8. Clip API — КЛЮЧЕВОЙ для нашего проекта

### Основные операции

| Адрес | Описание |
|-------|----------|
| `/live/clip/fire` | Запуск клипа |
| `/live/clip/stop` | Остановка клипа |
| `/live/clip/duplicate_loop` | Дублировать loop |

### MIDI ноты — КРИТИЧНО

| Адрес | Параметры | Описание |
|-------|-----------|----------|
| `/live/clip/get/notes` | track_id, clip_id, [start_pitch, pitch_span, start_time, time_span] | Получить ноты |
| `/live/clip/add/notes` | track_id, clip_id, pitch, start_time, duration, velocity, mute, ... | **Добавить ноты** |
| `/live/clip/remove/notes` | [start_pitch, pitch_span, start_time, time_span] | Удалить ноты |

**Формат нот:** pitch (MIDI 0-127), start_time (beats float), duration (beats float), velocity (0-127), mute (bool)

### Свойства клипов (GET/SET)

| Свойство | GET | SET | Описание |
|----------|-----|-----|----------|
| `name` | ✅ | ✅ | Имя клипа |
| `color` / `color_index` | ✅ | ✅ | Цвет (0-69) |
| `gain` | ✅ | ✅ | Усиление |
| `pitch_coarse` | ✅ | ✅ | Транспонирование (semitones) |
| `pitch_fine` | ✅ | ✅ | Тонкая подстройка (cents) |
| `loop_start` | ✅ | ✅ | Начало loop |
| `loop_end` | ✅ | ✅ | Конец loop |
| `position` | ✅ | ✅ | Позиция (LoopStart) |
| `start_marker` | ✅ | ✅ | Начальный маркер (beats) |
| `end_marker` | ✅ | ✅ | Конечный маркер (beats) |
| `warping` | ✅ | ✅ | Warp вкл/выкл |
| `warp_mode` | ✅ | ✅ | 0=Beats, 1=Tones, 2=Texture, 3=Re-Pitch, 4=Complex, 6=Pro |
| `launch_mode` | ✅ | ✅ | 0=Trigger, 1=Gate, 2=Toggle, 3=Repeat |
| `launch_quantization` | ✅ | ✅ | 0=Global, 1=None, 5=1Bar, 8=1/4, 12=1/16 etc. |
| `ram_mode` | ✅ | ✅ | RAM Mode |
| `legato` | ✅ | ✅ | Legato режим |
| `muted` | ✅ | ✅ | Mute клипа |
| `velocity_amount` | ✅ | ✅ | Velocity Amount (0.0-1.0) |

**Только чтение:**

| Свойство | Описание |
|----------|----------|
| `length` | Длина клипа |
| `sample_length` | Длина сэмпла |
| `start_time` | Время старта |
| `file_path` | Путь к файлу (audio) |
| `is_audio_clip` | Audio клип? |
| `is_midi_clip` | MIDI клип? |
| `is_playing` | Играет? |
| `is_recording` | Записывается? |
| `is_overdubbing` | Overdub? |
| `playing_position` | Текущая позиция воспроизведения |
| `has_groove` | Есть groove? |

**Listening:** `/live/clip/start_listen/playing_position` — отслеживание позиции в реальном времени.

---

## 9. Scene API

| Адрес | Описание |
|-------|----------|
| `/live/scene/fire` | Запустить сцену |
| `/live/scene/fire_as_selected` | Запустить и выбрать следующую |
| `/live/scene/fire_selected` | Запустить выбранную сцену |

### Свойства сцен (GET/SET)

| Свойство | GET | SET | Описание |
|----------|-----|-----|----------|
| `name` | ✅ | ✅ | Имя сцены |
| `color` / `color_index` | ✅ | ✅ | Цвет |
| `tempo` | ✅ | ✅ | Темп сцены |
| `tempo_enabled` | ✅ | ✅ | Темп включён |
| `time_signature_numerator` | ✅ | ✅ | Размер (числитель) |
| `time_signature_denominator` | ✅ | ✅ | Размер (знаменатель) |
| `time_signature_enabled` | ✅ | ✅ | Размер включён |
| `is_empty` | ✅ | — | Пустая сцена? |
| `is_triggered` | ✅ | — | В состоянии triggered? |

---

## 10. Device API

| Адрес | Описание |
|-------|----------|
| `/live/device/get/name` | Имя девайса |
| `/live/device/get/class_name` | Class name (Operator, Reverb, PluginDevice...) |
| `/live/device/get/type` | Тип: 1=audio_effect, 2=instrument, 4=midi_effect |
| `/live/device/get/num_parameters` | Кол-во параметров |
| `/live/device/get/parameters/name` | Имена всех параметров |
| `/live/device/get/parameters/value` | Значения всех параметров |
| `/live/device/get/parameters/min` | Минимумы параметров |
| `/live/device/get/parameters/max` | Максимумы параметров |
| `/live/device/get/parameters/is_quantized` | Дискретные ли параметры (int/bool) |
| `/live/device/set/parameters/value` | Установить ВСЕ параметры |
| `/live/device/get/parameter/value` | Получить ОДИН параметр |
| `/live/device/get/parameter/value_string` | Значение как строка (напр. "2500 Hz") |
| `/live/device/set/parameter/value` | Установить ОДИН параметр |

**Listening:** `/live/device/start_listen/parameter/value track device param` — отслеживать изменения параметра.

**Типы class_name для VST:** `PluginDevice` (VST2/VST3), `AuPluginDevice` (AU), `InstrumentGroupDevice` (Rack)

---

## 11. MidiMap API

| Адрес | Описание |
|-------|----------|
| `/live/midimap/map_cc` | Маппинг CC → параметр (track, device, param, channel, cc) |

**Важно:** MIDI каналы нумеруются с 0 (channel 1 = index 0).

---

## 12. Listener Pattern (подписки на изменения)

AbletonOSC поддерживает pattern подписок для большинства свойств:

```
/live/<object>/start_listen/<property> [id]    → начать слушать
/live/<object>/stop_listen/<property> [id]     → перестать слушать
```

Ответы приходят в `/live/<object>/get/<property>` с текущим значением при каждом изменении.

**Поддерживается для:** Song, Track, Scene, Device parameter, Clip (playing_position), View (selected_scene/track).

---

## 13. Wildcard Queries

Можно запросить все свойства объекта одним сообщением:
```
/live/clip/get/* 0 0   → все свойства клипа (track 0, clip 0)
```

---

## 14. Ограничения AbletonOSC — что НЕ может делать

### Невозможно через OSC:
1. **Загрузка VST/AU плагинов** — нет API для загрузки инструментов/эффектов
2. **Создание Instrument/Effect Racks** — только чтение существующих
3. **Drag & Drop операции** — перемещение клипов между треками
4. **Экспорт/рендеринг** — нет Export Audio/MIDI
5. **Browser API** — нет доступа к браузеру Ableton
6. **Automation записей** — нельзя записывать автоматизацию в clips напрямую
7. **Warp markers** — нельзя добавлять/перемещать варп-маркеры
8. **Groove файлы** — нельзя загружать groove templates
9. **Max for Live patches** — нельзя создавать/редактировать M4L
10. **MIDI learn** — только MidiMap CC, не все типы MIDI mapping
11. **Session View follow actions** — нет API для настройки follow actions на клипах
12. **Сайдчейн роутинг** — нельзя настроить sidechain source через OSC
13. **Freeze/Flatten** — нет доступа

### Частично доступно:
- **Автоматизация:** Можно менять параметры в реальном времени (device/set/parameter/value), но нельзя записать automation clips
- **VST параметры:** Можно читать/менять через Device API, но не видеть GUI
- **Groups:** Можно fold/unfold, но не создавать группы

---

## 15. Workarounds для нашего проекта

### Загрузка VST плагинов
**Проблема:** AbletonOSC не может загружать плагины
**Решение:** Создавать `.adg` пресеты (gzip XML) и предлагать пользователю drag & drop из Browser

### Автоматизация
**Проблема:** Нельзя записать automation clip
**Решение:** Непрерывная отправка `device/set/parameter/value` с временными задержками (pseudo-automation). Или: записать MIDI CC в клип через `clip/add/notes`, если параметр замаплен через MidiMap.

### Sidechain
**Проблема:** Нет API для sidechain routing
**Решение:** Создать .adg пресет с уже настроенным sidechain (Compressor с external sidechain), пользователь загрузит его

### Follow Actions
**Проблема:** Нет API для настройки follow actions
**Решение:** Использовать Scene launching из кода — последовательный запуск `/live/scene/fire` по таймеру

### Цепочки эффектов
**Проблема:** Нельзя добавлять устройства через OSC
**Решение:** .adg пресеты с полными цепочками (из recommender.py/templates.py)

---

## 16. Команды, используемые в нашем проекте

### osc_client.py использует:
- Transport: `start_playing`, `stop_playing`, `set/tempo`, `set/signature_*`
- Tracks: `create_midi_track`, `set/name`, `set/volume`, `set/panning`, `set/mute`, `set/solo`, `set/send`
- Clips: `create_clip`, `add/notes`, `get/notes`, `remove/notes`, `fire`
- Devices: `get/parameters/name`, `get/parameter/value`, `set/parameter/value`
- View: `get/selected_track`, `set/selected_track`

### Потенциально полезные, но не используемые пока:
- `capture_midi` — захват сыгранного MIDI без записи
- `start_listen/beat` — синхронизация с битами
- `start_listen/parameter/value` — отслеживание изменений параметров
- `get/track_data` — bulk запрос для инициализации
- `output_meter_level` — VU-метры для анализа
- `cue_point/*` — маркеры для навигации
- `scene/fire_as_selected` — автоматический переход по сценам

---

## 17. Утилиты

В репозитории есть `run-console.py` — CLI для быстрых OSC-запросов:
```
>>> /live/song/set/tempo 123.0
>>> /live/song/get/tempo
(123.0,)
>>> /live/song/get/track_names
('1-MIDI', '2-MIDI', '3-Audio', '4-Audio')
```
