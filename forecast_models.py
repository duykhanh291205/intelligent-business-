"""Shared optional regression models and honest temporal-holdout metrics."""
from functools import lru_cache
import math

EXTRA_MODELS = ("Decision Tree Regression", "SVR")


@lru_cache(maxsize=1)
def extra_model_status():
    try:
        from sklearn.tree import DecisionTreeRegressor
        from sklearn.svm import SVR
        from sklearn.preprocessing import StandardScaler
        from sklearn.pipeline import make_pipeline
        from sklearn.compose import TransformedTargetRegressor
    except Exception as exc:
        return (), f"{type(exc).__name__}: {exc}"
    return EXTRA_MODELS, None


def fit_extra(name, x, y):
    from sklearn.tree import DecisionTreeRegressor
    from sklearn.svm import SVR
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    from sklearn.compose import TransformedTargetRegressor
    if name == EXTRA_MODELS[0]:
        model = DecisionTreeRegressor(max_depth=5, min_samples_leaf=5, random_state=42)
    elif name == EXTRA_MODELS[1]:
        model = TransformedTargetRegressor(
            regressor=make_pipeline(StandardScaler(), SVR(C=10, epsilon=0.1, kernel="rbf", gamma="scale")),
            transformer=StandardScaler(),
        )
    else:
        raise ValueError(f"Unknown regression model: {name}")
    return model.fit(x, y)


def predict_extra(model, row):
    value = float(model.predict([row])[0])
    if not math.isfinite(value):
        raise ValueError("Non-finite forecast")
    return value


def score(actual, predicted, *, percent_scale=1.0):
    if len(actual) != len(predicted) or not actual:
        raise ValueError("Evaluation requires equal non-empty series")
    if not all(math.isfinite(v) for series in (actual, predicted) for v in series):
        raise ValueError("Evaluation requires finite values")
    errors = [abs(a - p) for a, p in zip(actual, predicted)]
    total = sum(abs(a) for a in actual)
    relative = [((a - p) / a) ** 2 for a, p in zip(actual, predicted) if a > 0]
    return {
        "mae": sum(errors) / len(errors),
        "rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
        "wape": sum(errors) / total * percent_scale if total else None,
        "rmspe": math.sqrt(sum(relative) / len(relative)) * percent_scale if relative else None,
    }


def rank_models(metrics_by_name, preferred):
    if not metrics_by_name:
        raise ValueError("No models to compare")
    key = preferred if all(m.get(preferred) is not None and math.isfinite(m[preferred])
                           for m in metrics_by_name.values()) else "mae"
    return sorted(metrics_by_name, key=lambda name: metrics_by_name[name][key]), key


def percent_text(value, *, scale=1.0, digits=1):
    return "N/A" if value is None else f"{value * scale:.{digits}f}%"


def minimum_periods(max_lag, horizon):
    n = max(15, max_lag + 8)
    while n - min(max(3, horizon), max(3, n // 5)) - max_lag < 5:
        n += 1
    return n


def contiguous_start(observed):
    if not observed or not observed[-1]:
        raise ValueError("Cửa hàng không có bản ghi tại ngày cuối dữ liệu; hãy chọn cửa hàng khác.")
    start = len(observed) - 1
    while start > 0 and observed[start - 1]:
        start -= 1
    return start
