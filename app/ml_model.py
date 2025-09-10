import os
import warnings
from datetime import datetime, timedelta
from typing import Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBRegressor
except Exception:  # pragma: no cover
    XGBRegressor = None  # type: ignore

from .config import Config
from .data_fetcher import fetch_and_save_data


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def _load_local_csv() -> Optional[pd.DataFrame]:
    """Load a CSV named 'aqi_history.csv' from data directory if present.

    Expected columns: ['timestamp','aqi','temperature','humidity','wind_speed','pressure']
    If no CSV exists, attempts to fetch data from external sources.
    """
    csv_path = os.path.join(DATA_DIR, "aqi_history.csv")
    
    # If CSV doesn't exist, try to fetch from external sources
    if not os.path.exists(csv_path):
        print("No local data found. Attempting to fetch from external sources...")
        try:
            # Try to fetch data from external APIs
            success = fetch_and_save_data()
            if not success:
                print("Failed to fetch external data. Will use synthetic data.")
                return None
        except Exception as e:
            print(f"Error fetching external data: {e}. Will use synthetic data.")
            return None
    
    # Load the CSV file
    try:
        df = pd.read_csv(csv_path)
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            df = df.dropna(subset=["timestamp"]).sort_values("timestamp")
        
        # Ensure required columns exist
        required_cols = ['aqi', 'temperature', 'humidity', 'wind_speed', 'pressure']
        for col in required_cols:
            if col not in df.columns:
                print(f"Warning: Missing column '{col}' in data. Using default values.")
                if col == 'aqi':
                    df[col] = 75.0
                elif col == 'temperature':
                    df[col] = 25.0
                elif col == 'humidity':
                    df[col] = 55.0
                elif col == 'wind_speed':
                    df[col] = 2.0
                elif col == 'pressure':
                    df[col] = 1013.0
        
        print(f"Loaded {len(df)} records from {csv_path}")
        return df
        
    except Exception as e:
        print(f"Error loading CSV file: {e}")
        return None


def _create_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer lag features and basic date-time features."""
    work = df.copy()
    if "timestamp" in work.columns:
        work["hour"] = work["timestamp"].dt.hour
        work["dayofweek"] = work["timestamp"].dt.dayofweek
    for lag in [1, 3, 6, 12, 24]:
        work[f"aqi_lag_{lag}"] = work["aqi"].shift(lag)
    work = work.dropna().reset_index(drop=True)
    return work


def _split_features_labels(features: pd.DataFrame, horizon_hours: int) -> Tuple[pd.DataFrame, pd.Series]:
    """Create y as future AQI by shifting backwards (negative shift)."""
    target = features["aqi"].shift(-horizon_hours)
    X = features.drop(columns=["aqi", "timestamp"], errors="ignore")
    valid = target.notna()
    return X.loc[valid], target.loc[valid]


def train_and_save_model(config: Config = Config(), horizon_hours: int = 24) -> str:
    """Train baseline models and persist the best one. Returns saved model path."""
    os.makedirs(config.MODELS_DIR, exist_ok=True)
    model_path = os.path.join(config.MODELS_DIR, f"{horizon_hours}h_" + config.MODEL_FILENAME)

    df = _load_local_csv()
    if df is None or df.empty:
        # Create a tiny synthetic dataset as a bootstrap so the app works out-of-box
        rng = pd.date_range(end=datetime.utcnow(), periods=500, freq="H")
        data = pd.DataFrame({
            "timestamp": rng,
            "aqi": np.clip(50 + np.sin(np.arange(500) / 24.0) * 30 + np.random.randn(500) * 5, 10, 300),
            "temperature": 20 + np.random.randn(500) * 5,
            "humidity": 50 + np.random.randn(500) * 10,
            "wind_speed": np.abs(np.random.randn(500) * 2),
            "pressure": 1013 + np.random.randn(500) * 3,
        })
        df = data

    df = df.dropna(subset=["aqi"]).reset_index(drop=True)
    df_features = _create_features(df)
    X, y = _split_features_labels(df_features, horizon_hours)
    if len(X) < 50:
        warnings.warn("Insufficient data for robust training; model quality may be poor.")

    numeric_cols = list(X.columns)
    pre = ColumnTransformer([
        ("scale", StandardScaler(), numeric_cols),
    ], remainder="drop")

    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, shuffle=False)

    candidates = []
    rf = Pipeline([
        ("pre", pre),
        ("model", RandomForestRegressor(n_estimators=200, random_state=42))
    ])
    candidates.append(("RandomForest", rf))

    if XGBRegressor is not None:
        xgb = Pipeline([
            ("pre", pre),
            ("model", XGBRegressor(
                n_estimators=300,
                learning_rate=0.05,
                max_depth=6,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                n_jobs=4,
            ))
        ])
        candidates.append(("XGBoost", xgb))

    best_name = None
    best_model = None
    best_mae = float("inf")
    for name, pipe in candidates:
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_val)
        mae = mean_absolute_error(y_val, pred)
        if mae < best_mae:
            best_mae = mae
            best_model = pipe
            best_name = name

    if best_model is None:
        # Fallback trivial model
        best_model = rf.fit(X_train, y_train)
        best_name = "RandomForest"

    joblib.dump({"model": best_model, "features": list(X.columns), "horizon_hours": horizon_hours, "model_name": best_name}, model_path)
    return model_path


def _load_model(config: Config = Config(), horizon_hours: int = 24):
    model_path = os.path.join(config.MODELS_DIR, f"{horizon_hours}h_" + config.MODEL_FILENAME)
    if not os.path.exists(model_path):
        train_and_save_model(config, horizon_hours)
    return joblib.load(model_path)


def predict_aqi(hours_ahead: int = 24, config: Config = Config()) -> float:
    """Predict AQI for the requested horizon using saved model.

    If no recent data available, use the last row of features or synthetic last-point.
    """
    bundle = _load_model(config, hours_ahead)
    model = bundle["model"]
    feature_names = bundle["features"]

    df = _load_local_csv()
    if df is None or df.empty:
        now = datetime.utcnow()
        last_row = {
            "timestamp": now,
            "aqi": 75.0,
            "temperature": 25.0,
            "humidity": 55.0,
            "wind_speed": 2.0,
            "pressure": 1013.0,
        }
        df = pd.DataFrame([last_row])

    df_features = _create_features(df)
    if df_features.empty:
        # fabricate minimal features vector with correct columns
        latest = df.iloc[-1].to_dict()
        latest_df = pd.DataFrame([{
            "temperature": latest.get("temperature", 25.0),
            "humidity": latest.get("humidity", 55.0),
            "wind_speed": latest.get("wind_speed", 2.0),
            "pressure": latest.get("pressure", 1013.0),
            "hour": datetime.utcnow().hour,
            "dayofweek": datetime.utcnow().weekday(),
            "aqi_lag_1": latest.get("aqi", 75.0),
            "aqi_lag_3": latest.get("aqi", 75.0),
            "aqi_lag_6": latest.get("aqi", 75.0),
            "aqi_lag_12": latest.get("aqi", 75.0),
            "aqi_lag_24": latest.get("aqi", 75.0),
        }])

        # align columns exactly to what model expects
        X_latest_df = latest_df.reindex(columns=feature_names, fill_value=0)
    else:
        # use the last available row aligned to model features
        X_latest_df = df_features[feature_names].iloc[[-1]]

    # ✅ keep it a DataFrame, not .values
    pred = float(model.predict(X_latest_df)[0])
    return max(0.0, pred)



