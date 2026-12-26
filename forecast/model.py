"""Run with python forecast/model.py. All amounts in euros."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent


def history():
    """Read the chart already distributed with the case study."""
    from zipfile import ZipFile
    from io import BytesIO
    from openpyxl import load_workbook

    deck = ROOT.parent / "Dental_Smile_Light.pptx"
    with ZipFile(deck) as ppt:
        chart = ppt.read("ppt/embeddings/Microsoft_Excel_Sheet1.xlsx")
    rows = list(load_workbook(BytesIO(chart), data_only=True).active.values)
    if rows[0][1] != "Доходы, €" or [r[0] for r in rows[1:]] != (
            "Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек".split()):
        raise ValueError("Check slide 4 labels and date order")
    data = pd.DataFrame({"revenue": [row[1] for row in rows[1:]]},
                        index=pd.period_range("2025-01", periods=12, freq="M"))
    assert data.revenue.notna().all() and (data.revenue >= 0).all()
    return data


def predict(y, steps):
    """Fixed alpha, time as the only feature. Refit scaler within each fold."""
    t = np.arange(len(y) + steps).reshape(-1, 1)
    model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    model.fit(t[:len(y)], y)
    return {"Last": np.repeat(y[-1], steps),
            "Mean3": np.repeat(y[-3:].mean(), steps),
            "Ridge": model.predict(t[len(y):]).clip(min=0)}


def backtest(data):
    rows = []
    for end in range(6, len(data)):
        train = data.iloc[:end]
        test = data.iloc[end:end+3]
        for name, preds in predict(train.revenue.to_numpy(), len(test)).items():
            for h, (period, val) in enumerate(test.revenue.items(), 1):
                rows.append([train.index[-1], period, h, name, val, preds[h-1]])
    folds = pd.DataFrame(rows, columns=["origin","target","h","model","actual","estimate"])
    assert (folds.origin < folds.target).all()
    error = folds.estimate - folds.actual
    scores = (folds.assign(absolute=error.abs(), squared=error**2)
              .groupby(["h","model"]).agg(n=("actual","size"),
                  MAE=("absolute","mean"), MSE=("squared","mean")))
    scores["RMSE"] = np.sqrt(scores.pop("MSE"))
    return folds, scores


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    df = history()
    folds, scores = backtest(df)
    print("Rolling errors in EUR by lead (h, months)")
    print(scores.round(2))
    predictions = pd.DataFrame(predict(df.revenue.to_numpy(), 6),
                               index=pd.period_range("2026-01", periods=6, freq="M"))
    print("Revenue paths, EUR. Months 4–6 are untested extrapolations.")
    print(predictions.round())
    ax = df.revenue.plot(label="2025 case data", marker="o", figsize=(10, 5))
    predictions.plot(ax=ax, linestyle="--", marker="o")
    ax.set(title="Dental Smile | Monthly revenue scenarios", ylabel="EUR")
    ax.legend()
    plt.tight_layout()
    plt.savefig(ROOT / "revenue.png", dpi=150)
