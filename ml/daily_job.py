"""
Daily Job — 可獨立執行，不需要 Flask 運行中
Windows 工作排程器每天自動呼叫此腳本
"""

import os
import sys

# 確保工作目錄是 ml/
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import joblib
from datetime import datetime, timedelta, timezone

print(f"[DailyJob] Starting at {datetime.now()}")

# 載入模型
try:
    model    = joblib.load('model/xgb_model.pkl')
    features = joblib.load('model/features.pkl')
    print("[DailyJob] Model loaded.")
except FileNotFoundError:
    print("[DailyJob] ERROR: Model not found. Run train_model.py first.")
    sys.exit(1)

# 儲存今天的預測
try:
    from schedule_service import get_today_schedule
    from prediction_logger import save_predictions

    games   = get_today_schedule(model, features)
    et_date = datetime.now(timezone(timedelta(hours=-5))).strftime('%m/%d/%Y')
    save_predictions(games, et_date)
    print(f"[DailyJob] Saved {len(games)} predictions for {et_date}")
except Exception as e:
    print(f"[DailyJob] Error saving predictions: {e}")

# 核對昨天的結果
try:
    from prediction_logger import resolve_predictions

    log      = resolve_predictions()
    resolved = sum(1 for e in log if e.get('actual_winner'))
    print(f"[DailyJob] Total resolved: {resolved}")
except Exception as e:
    print(f"[DailyJob] Error resolving predictions: {e}")

print("[DailyJob] Done.")
