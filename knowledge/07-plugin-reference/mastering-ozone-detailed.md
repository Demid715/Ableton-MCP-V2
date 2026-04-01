---
title: "Mastering — iZotope Ozone 10 Detailed Reference"
tags: [plugins, mastering, ozone, reference]
source: NotebookLM Deep Research (fb8787d0-7650-4e07-9691-a0c9b6a43749)
date: 2026-03-19
---

# iZotope Ozone 10 — Mastering Suite (17 модулей)

Развёртывается как "Mothership" (все фичи + Master Assistant) или как 17 независимых "Component" плагинов для **экономии CPU**.

---

## I. Core Digital Modules

### Maximizer (Limiter)
- **Sound Character:** Прозрачный и мощный; конкурентная громкость без слышимого "pumping".
- **Key Features:** **IRC (Intelligent Release Control)** алгоритмы; **IRC IV Modern** — стандарт для громкого, агрессивного звука Trap и Drill.
- **Параметры:** Threshold (с Learn функцией), IRC Modes, **Soft Clip** (пре-лимитер сатурация), **Transient Emphasis**.
- **Best Use:** Финальная стадия master bus.
- **Genre Trick:** **Soft Clip** (Light/Moderate) — срезает транзиенты перед лимитированием для большей плотности в Trap.
- **vs:** Конкурирует с FabFilter Pro-L 2.

### Stabilizer (Adaptive EQ)
- **Sound Character:** Интеллектуальный, реактивный; сглаживает тональные дисбалансы в реальном времени.
- **Механизм:** Адаптивный EQ, который укрощает/усиливает частоты по жанровым target'ам.
- **Best Use:** Укрощение жёстких hi-hats в Drill или сглаживание "boxy" резонансов в R&B вокале.
- **vs:** Работает аналогично **Soothe**.

### Impact (Micro-dynamics)
- **Sound Character:** Усиливает ритм и "snap" трека.
- **Механизм:** Контроль микро-динамики по 4 полосам; вверх = expand (панч), вниз = compress (склейка).
- **Best Use:** Добавление "knock" к Trap ударным или когерентности к динамичным Pop миксам.

### Low End Focus
- **Sound Character:** Хирургический; определяет отношение sub-bass/kick.
- **Механизм:** **"Contrast"** — разница между тихим и громким контентом в низах, без артефактов EQ.
- **Режимы:** **Punchy** = короткие транзиенты (Trap/Drill 808s), **Smooth** = сустейн (R&B басовые линии).

### Imager
- **Sound Character:** Точный мультибэнд стерео widening.
- **Key Features:** **Stereoize** (моно-совместимая ширина через 1-20ms delay), **Recover Sides** (сохраняет громкость при сужении).
- **Genre Trick:** Частоты **ниже 150 Hz = моно** для Trap фундамента, расширение верхов для "expensive" R&B звука.

### Match EQ
- **Sound Character:** Прозрачный спектральный профиль-мэтчинг.
- **Механизм:** **8,000+ полос** для снапшота частотного ответа референса.
- **Workflow:** **Smoothing ~30%, Amount ≤50%** — иначе получаются неестественные фильтры.

### Exciter
- **Sound Character:** Гармоническая сатурация от "Warm Tape" до "Crisp Tube".
- **Genre Trick:** **Mid/Side mode** — excitement только на "Sides" для натурального стерео-раскрытия.

### Master Rebalance
- **Sound Character:** Чистая source separation.
- **Механизм:** Регулировка громкости **Vocals, Drums или Bass** в забаунсенном стерео-файле.
- **Best Use:** Фикс "buried" вокала или чрезмерных 808, когда оригинальная сессия микса недоступна.

### Spectral Shaper
- **Sound Character:** Таргетированное подавление высокочастотных резонансов.
- **Best Use:** Укрощение brittle hi-hats или жёсткой сибилянтности на всём Pop мастере.

### Dynamic EQ
- **Sound Character:** Прозрачный гибрид компрессора и EQ.
- **Параметры:** Threshold, Attack/Release, **Up/Down modes**.
- **Best Use:** Укрощение случайных 808 "бумов" в Trap без утончения всего трека.
- **CPU:** Digital mode = больше CPU, но linear phase processing.

### Equalizer
- **Sound Character:** Чистый и хирургический.
- **Key Features:** **Digital mode** = **Linear Phase**, критично для сохранения мощности низов в мастере.
- **vs:** Часто сравнивают с FabFilter Pro-Q 3.

### Dynamics (Compressor)
- **Sound Character:** Универсальный мультибэнд компрессор и экспандер.
- **Key Features:** **"Learn"** — авто-расстановка crossover точек по спектру входного сигнала.

---

## II. Vintage Modules (Analog Flavor)

### Vintage Tape
Богатая сатурация, колоризация и фазовые эффекты аналоговой ленты. Идеален для "склейки" **R&B** или **Boom-Bap**.

### Vintage Compressor
Feedback компрессор с "аналоговым теплом" и окрашенной динамикой.

### Vintage Limiter
Модель **Fairchild 670**:
- **Analog mode** — подчёркивает low-end транзиенты, сохраняя гладкость.
- **Tube mode** — переменный характер с более широким диапазоном.

### Vintage EQ
Эмуляция **Pultec EQP-1A/MEQ-5**. Классический **"Pultec trick"** (одновременный boost/cut на одной частоте) для тёплых, тяжёлых **808s** без мутности.

---

## III. AI Master Assistant & Streaming Optimization

### AI Master Assistant Workflow
1. **Analysis:** Нажми assistant (значок кружков) → проиграй самую громкую часть песни.
2. **Targets:** Выбери из **10 жанровых target'ов** или загрузи 20-сек референс для матчинга тонального баланса, ширины и громкости.
3. **Optimization:** AI автоматически настраивает Stabilizer, EQ, Imager, Impact и Maximizer.

### Streaming-Optimized Masters (-14 LUFS)

| Параметр | Значение |
|----------|----------|
| Интегрированная громкость | **-14 LUFS** (Spotify, YouTube) |
| True Peak ceiling | **-1.0 dBTP** (предотвращает искажения при кодировании) |
| Громкие жанры (Trap/Drill) | **-8 до -10 LUFS** с ceiling **-2.0 dBTP** |

### Таблица жанровых targets

| Sub-Genre | LUFS-I | Max True Peak | Crest Factor | Low-Band Correlation (<150Hz) |
|-----------|--------|---------------|-------------|-------------------------------|
| 808-Heavy Trap | -8 to -10 | -2.0 dBTP | 6-9 dB | Strongly Mono |
| Melodic Trap | -9 to -11 | -1.0 dBTP | 7-10 dB | Mostly Mono |
| Soulful R&B | -12 to -14 | -1.0 dBTP | 10-14 dB | Mostly Mono |
| Contemporary Pop R&B | -10 to -12 | -1.0 dBTP | 8-11 dB | Strongly Mono |
| UK/NY Drill | -8 to -10 | -2.0 dBTP | 6-9 dB | Strongly Mono |

---

## Mastering Chain Archetypes

### Archetype 1: "Clean" Chain (Transparency & Punch)
**Для:** хорошо смикшированные треки, soulful R&B, лирический рэп.
1. Corrective EQ (FabFilter Pro-Q 3) — HPF + узкие вырезы
2. "Glue" Compressor (SSL G-Master Bus) — ratio 2:1, slow attack, 1-2 dB GR
3. Dynamic EQ / Multiband (FabFilter Pro-MB) — по необходимости
4. Limiter (FabFilter Pro-L 2, Modern/Transparent mode)

### Archetype 2: "Hyped" Chain (Excitement & Impact)
**Для:** Trap, Drill, high-energy треки.
1. Mid-Side EQ — моно лоу-энд, boost sides hi-freq
2. Multiband Exciter/Saturator (Ozone Exciter, Saturn 2)
3. Multiband Compression
4. Clipper (StandardCLIP, KClip) — срезает транзиенты
5. Aggressive Limiter (Pro-L 2, Aggressive mode)

### Archetype 3: "Warm" Chain (Cohesion & Analog Character)
**Для:** soulful R&B, boom-bap, vintage характер.
1. Analog-Modeled EQ (Pultec emulation)
2. Tube/Vari-Mu Compressor (Fairchild 670 emulation)
3. Tape Saturation (Softube Tape, Slate VTM)
4. Vintage Limiter (Ozone Vintage Limiter)
