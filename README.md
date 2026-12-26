# Dental Smile — Financial & Business Performance Analysis

**Author:** Iryna Vodolazska | Data Analytics Portfolio

[View presentation (PDF)](Dental_Smile_Light.pdf) · [Download editable PowerPoint](Dental_Smile_Light.pptx)

## Revenue forecasting • Python & scikit-learn

[Run the analysis](forecast/model.py) with the existing PowerPoint file in the repository root.

```bash
python -m pip install -r forecast/requirements.txt
python forecast/model.py
```

The script reads slide 4's embedded workbook, prints error metrics and revenue paths, and saves a local chart in `forecast/revenue.png`. No extra data download is needed.

**Decision:** use the first quarter for short-term planning and refresh monthly. Ridge had the lowest mean absolute error across one-, two- and three-month leads, but beat the last observed month in just three of six one-step tests. The upward trend may reflect changes in clinic capacity.

The forecast uses a December 2025 cutoff. Each expanding window starts with at least six observations. At each origin we refit a standardised time trend with Ridge (alpha 1) and compare it with the latest month and the preceding three-month mean. There are 6, 5 and 4 errors by horizon. One year cannot establish yearly seasonality. April–June 2026 are untested extrapolations. The model forecasts revenue only and cannot validate the original savings or profitability assumptions.

## Project overview

Business case assessing the financial and operational performance of a dental clinic in 2025 and exploring growth scenarios for the first half of 2026.

## Analytical approach

- Revenue, expense, profit and cumulative loss analysis
- Customer conversion funnel and demand analysis
- Capacity constraints and staff cost-effectiveness assessment
- Baseline versus optimization scenario forecasting
- Management recommendations and data storytelling

## Key findings

| Metric | Result |
|---|---:|
| Cumulative loss at December 2025 | €70,558 |
| Need-to-request conversion in December | 19% |
| Average excess of appointment demand over visits (as reported) | 20% |

The analysis identifies conversion of existing demand and operational capacity as potential growth levers.

## Recommendations

- Reactivate existing patients through reminders and personalized offers.
- Simplify appointment booking and improve response times.
- Strengthen patient trust through transparent information about treatment and clinicians.
- Review staffing capacity and cost-effectiveness while preserving quality of care.

## Scenario outlook

The presentation explores a potential 18% increase in requests and a 68% reduction in cumulative loss relative to the baseline, with a projected return to monthly profitability by June 2026. These are scenario estimates, not realized outcomes. The underlying financial model and source dataset are not included in this repository; forecasts have not been independently validated.

---

## О проекте

Аналитический кейс по оценке финансовой и операционной эффективности стоматологической клиники за 2025 год и прогнозированию результатов на первое полугодие 2026 года.

### Прогноз выручки на Python

[Скрипт](forecast/model.py) читает данные из диаграммы на слайде 4. Команды запуска приведены выше. На каждом шаге модель обучается заново только на доступных к тому моменту данных. Сравниваются линейный тренд с регуляризацией Ridge, последнее значение и среднее за три месяца.

У Ridge ниже средняя абсолютная ошибка на горизонтах от одного до трёх месяцев. При прогнозе на один месяц она опередила последнее значение только в трёх случаях из шести. Для планирования стоит обновлять расчёт ежемесячно. Прогноз второго квартала 2026 года иллюстрирует продолжение тренда. Эффект оптимизации из презентации требует отдельной проверки.

### Методология

- Анализ доходов, расходов, прибыли и накопленного убытка.
- Анализ воронки конверсии и клиентского спроса.
- Оценка пропускной способности и эффективности затрат на персонал.
- Сопоставление базового сценария и сценария оптимизации.
- Подготовка управленческих рекомендаций.

### Основные результаты

| Показатель | Значение |
|---|---:|
| Накопленный убыток на конец 2025 года | €70 558 |
| Конверсия потребности в заявку в декабре | 19% |
| Среднее превышение спроса над визитами (по данным презентации) | 20% |

### Рекомендации

Активизация текущей клиентской базы, упрощение записи, повышение доверия пациентов, оптимизация распределения нагрузки и затрат на персонал с сохранением качества обслуживания.

### Прогноз

Сценарий оптимизации предполагает потенциальный прирост заявок на 18%, сокращение накопленного убытка на 68% относительно базового сценария и выход на месячную прибыль к июню 2026 года. Это прогнозные оценки, а не фактически достигнутые результаты. Исходные данные и финансовая модель пока не опубликованы; независимая проверка прогноза не проводилась.

[Презентация PDF](Dental_Smile_Light.pdf) · [Редактируемая презентация PPTX](Dental_Smile_Light.pptx)
