"""
Model Training Script
Trains an XGBoost classifier to predict NBA home team wins.
Run: python train_model.py
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
from xgboost import XGBClassifier

from data_collector import build_game_dataset, save_dataset
from feature_engineer import prepare_features, get_feature_columns

MODEL_DIR = 'model'
DATA_PATH = 'data/games.csv'
SEASONS = ['2023-24', '2024-25', '2025-26']   # 多賽季訓練
SEASON  = SEASONS[-1]                          # 球員數據仍用最新賽季

PLAYER_STATS_PATH = 'data/player_stats.csv'


def load_or_fetch_player_data():
    """Collect player rolling stats if not already cached."""
    if os.path.exists(PLAYER_STATS_PATH):
        print(f"[Train] Loading cached player stats from {PLAYER_STATS_PATH}")
        return
    print("[Train] Collecting 12-man roster stats (this takes ~3-5 min, NBA API rate limits)...")
    from player_data import build_player_rolling_stats
    build_player_rolling_stats(SEASON)


def load_or_fetch_data() -> pd.DataFrame:
    if os.path.exists(DATA_PATH):
        print(f"[Train] Loading cached data from {DATA_PATH}")
        return pd.read_csv(DATA_PATH)
    print(f"[Train] Fetching data for seasons: {SEASONS}...")
    from data_collector import build_multi_season_dataset
    return build_multi_season_dataset(SEASONS, DATA_PATH)


def train():
    # 0. Collect player data (if not cached)
    load_or_fetch_player_data()

    # 1. Load team game data
    raw = load_or_fetch_data()

    # 2. Feature engineering
    df = prepare_features(raw)
    features = get_feature_columns()
    X = df[features].values
    y = df['HOME_WIN'].values

    # 3. Time-series cross-validation (no data leakage)
    tscv = TimeSeriesSplit(n_splits=5)

    model = XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric='logloss',
        random_state=42
    )

    cv_scores = cross_val_score(model, X, y, cv=tscv, scoring='accuracy')
    print(f"\n[Train] Cross-validation accuracy: {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

    # 4. Final training on full dataset
    model.fit(X, y)

    # 5. Evaluate on full training set (in-sample)
    y_pred = model.predict(X)
    y_prob = model.predict_proba(X)[:, 1]
    acc = accuracy_score(y, y_pred)
    auc = roc_auc_score(y, y_prob)
    print(f"[Train] Training accuracy: {acc:.4f} | AUC: {auc:.4f}")
    print(classification_report(y, y_pred, target_names=['Away Win', 'Home Win']))

    # 6. Feature importance
    importance = dict(zip(features, model.feature_importances_.tolist()))
    top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:10]
    print("\n[Train] Top 10 features:")
    for feat, imp in top_features:
        print(f"  {feat}: {imp:.4f}")

    # 7. Save model and metadata
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, f'{MODEL_DIR}/xgb_model.pkl')
    joblib.dump(features, f'{MODEL_DIR}/features.pkl')

    meta = {
        'season': SEASON,
        'n_games': int(len(df)),
        'features': features,
        'cv_accuracy_mean': float(cv_scores.mean()),
        'cv_accuracy_std': float(cv_scores.std()),
        'train_accuracy': float(acc),
        'auc': float(auc),
        'top_features': [{'name': f, 'importance': float(i)} for f, i in top_features]
    }
    with open(f'{MODEL_DIR}/metadata.json', 'w') as f:
        json.dump(meta, f, indent=2)

    print(f"\n[Train] Model saved to {MODEL_DIR}/")
    return model, features


if __name__ == '__main__':
    train()
