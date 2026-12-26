# Dental Smile | Capacity-aware forecasting

**Can higher demand cover the clinic’s accumulated loss?** The first trend model in the parent repository assumed that revenue could keep growing. This extension separates requests, appointment capacity, price and cost. It compares statistical forecasts and machine learning with simple benchmarks. The original workbook is private. No row-level records are distributed.

## Reproduce locally

Use Python 3.12 in a virtual environment. From this directory:

```bash
python -m pip install -r requirements.txt
python run.py "/path/to/Copy of GSheets_Project_DS.xlsx"
```

The optional argument defaults to the first XLSX under data/. Use one unmodified workbook. Output goes to results/. The five required sheets end in 2.3. REPORT holds months across columns B–M. BRANDING maps each client to one acquisition source, NEEDS provides the branded population, REQUESTS contains scheduling outcomes, and VISITS records service price, direct cost, feedback and doctor. No names are read. The loader checks client-period uniqueness, exact scheduled-to-visit matches and reconciliation to monthly financial totals.

## Model design

- Compare visit cohorts over equal windows. Observed revenue per client is a limited-horizon proxy for lifetime value. Advertising spend per first visitor assumes all marketing spend belongs to advertising.
- Use log-scaled, standardised RFM and silhouette selection. Isolation Forest flags days for review only. Doctor labels are anonymous and contribution excludes payroll.
- Predict next-month return from information available after a visit. Train on origin months 1–8 and evaluate origins 9–11. Compare AUC and Brier against historical prevalence. Known clients may recur. For daily revenue, use lagged observations only, train through September and score Q4 one active day ahead.
- Forecast monthly requests and revenue from six expanding origins with 1–3 steps. Rank demand models by equally weighted horizon MAE. Compare last observation, recent average, Ridge, damped Holt and ARIMA with drift. Limited overlapping windows do not provide independent validation of a six-month path. A single year cannot establish annual seasonality.
- Model visits as the lower of rounded requests and available slots. Unused demand is not carried forward. Use Q4 weighted price and unit cost, latest overhead and payroll, no price inflation. Service capacity and campaign uplift are assumptions. Review the staffing calendar before budgeting.

## Навигация

В частном комплекте есть выполненные ноутбуки 01–10. Для повторного запуска в Jupyter поместите исходную книгу в data/ либо задайте DENTAL_XLSX. Для просмотра сохранённых результатов исходник не нужен. Если открываете только код GitHub, используйте run.py и собственный экземпляр исходной книги.

- 01–02. Сверка и проверка необычных дней. Номера дней без привязки к календарю. Дни без записей неизвестны.
- 03–06. Когорты, каналы, нагрузка и сегментация. Пустые ячейки когорт означают отсутствие полного периода наблюдения.
- 07–08. Прогноз возврата, дневной выручки и месячных показателей. Чем ниже MAE, RMSE и Brier, тем лучше. Для ROC AUC направление обратное.
- 09–10. Варианты бюджета и чувствительность. В scenarios.csv показаны месяцы, в summary.csv — суммы за полугодие и остаток убытка. В stress.csv проверяются все модели спроса и разные графики. В budget_check.csv фиксированное правило проверяется без знания будущего штата.
- Пересчёт в калькуляторе меняет допущения локально. Он не переобучает модели. Числа в отчёте округлены после расчётов.

Проект предназначен для анализа учебного кейса. Данные 2026 года в исходной книге отсутствуют. Расчёты выполнены на конец декабря 2025 года.
