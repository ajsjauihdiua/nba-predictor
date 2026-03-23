"""
Flask ML Microservice
Serves NBA win probability predictions.
Run: python api.py
Port: 5050
"""

import json
import joblib
import numpy as np
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

MODEL_PATH = 'model/xgb_model.pkl'
FEATURES_PATH = 'model/features.pkl'
META_PATH = 'model/metadata.json'

model = None
features = None
metadata = None


def load_model():
    global model, features, metadata
    try:
        model = joblib.load(MODEL_PATH)
        features = joblib.load(FEATURES_PATH)
        with open(META_PATH) as f:
            metadata = json.load(f)
        print("[API] Model loaded successfully.")
    except FileNotFoundError:
        print("[API] WARNING: Model not found. Run train_model.py first.")


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'model_loaded': model is not None
    })


@app.route('/model/metadata', methods=['GET'])
def get_metadata():
    if metadata is None:
        return jsonify({'error': 'Model not loaded'}), 503
    return jsonify(metadata)


@app.route('/predict', methods=['POST'])
def predict():
    """
    Predict win probability for a matchup.
    Body (JSON):
    {
        "home_team_stats": { "ROLL_PTS": 112.3, "ROLL_WIN": 0.6, ... },
        "away_team_stats": { "ROLL_PTS": 108.1, "ROLL_WIN": 0.5, ... },
        "rest_days_home": 2,
        "rest_days_away": 1
    }
    """
    if model is None:
        return jsonify({'error': 'Model not loaded. Run train_model.py first.'}), 503

    data = request.json
    home = data.get('home_team_stats', {})
    away = data.get('away_team_stats', {})
    rest_h = data.get('rest_days_home', 2)
    rest_a = data.get('rest_days_away', 2)

    stat_keys = ['PTS', 'FG_PCT', 'FG3_PCT', 'REB', 'AST', 'TOV', 'WIN']
    input_vector = (
        [home.get(f'ROLL_{k}', 0) for k in stat_keys] +
        [away.get(f'ROLL_{k}', 0) for k in stat_keys] +
        [rest_h, rest_a, rest_h - rest_a]
    )

    X = np.array(input_vector).reshape(1, -1)
    prob = model.predict_proba(X)[0]

    return jsonify({
        'home_win_probability': round(float(prob[1]), 4),
        'away_win_probability': round(float(prob[0]), 4),
        'predicted_winner': 'home' if prob[1] >= 0.5 else 'away'
    })


@app.route('/predict/batch', methods=['POST'])
def predict_batch():
    """
    Predict multiple games at once.
    Body: { "games": [ { same as /predict body }, ... ] }
    """
    if model is None:
        return jsonify({'error': 'Model not loaded'}), 503

    games = request.json.get('games', [])
    results = []
    for game in games:
        home = game.get('home_team_stats', {})
        away = game.get('away_team_stats', {})
        rest_h = game.get('rest_days_home', 2)
        rest_a = game.get('rest_days_away', 2)

        stat_keys = ['PTS', 'FG_PCT', 'FG3_PCT', 'REB', 'AST', 'TOV', 'WIN']
        input_vector = (
            [home.get(f'ROLL_{k}', 0) for k in stat_keys] +
            [away.get(f'ROLL_{k}', 0) for k in stat_keys] +
            [rest_h, rest_a, rest_h - rest_a]
        )
        X = np.array(input_vector).reshape(1, -1)
        prob = model.predict_proba(X)[0]

        results.append({
            'game_id': game.get('game_id'),
            'home_team': game.get('home_team'),
            'away_team': game.get('away_team'),
            'home_win_probability': round(float(prob[1]), 4),
            'away_win_probability': round(float(prob[0]), 4),
            'predicted_winner': 'home' if prob[1] >= 0.5 else 'away'
        })

    return jsonify({'predictions': results})


@app.route('/teams/standings', methods=['GET'])
def teams_standings():
    """Compute real 2025-26 standings from games.csv"""
    import pandas as pd

    TEAM_META = {
        'ATL': ('Atlanta Hawks',    'East', 'Southeast'),
        'BOS': ('Boston Celtics',   'East', 'Atlantic'),
        'BKN': ('Brooklyn Nets',    'East', 'Atlantic'),
        'CHA': ('Charlotte Hornets','East', 'Southeast'),
        'CHI': ('Chicago Bulls',    'East', 'Central'),
        'CLE': ('Cleveland Cavaliers','East','Central'),
        'DAL': ('Dallas Mavericks', 'West', 'Southwest'),
        'DEN': ('Denver Nuggets',   'West', 'Northwest'),
        'DET': ('Detroit Pistons',  'East', 'Central'),
        'GSW': ('Golden State Warriors','West','Pacific'),
        'HOU': ('Houston Rockets',  'West', 'Southwest'),
        'IND': ('Indiana Pacers',   'East', 'Central'),
        'LAC': ('LA Clippers',      'West', 'Pacific'),
        'LAL': ('Los Angeles Lakers','West','Pacific'),
        'MEM': ('Memphis Grizzlies','West', 'Southwest'),
        'MIA': ('Miami Heat',       'East', 'Southeast'),
        'MIL': ('Milwaukee Bucks',  'East', 'Central'),
        'MIN': ('Minnesota Timberwolves','West','Northwest'),
        'NOP': ('New Orleans Pelicans','West','Southwest'),
        'NYK': ('New York Knicks',  'East', 'Atlantic'),
        'OKC': ('Oklahoma City Thunder','West','Northwest'),
        'ORL': ('Orlando Magic',    'East', 'Southeast'),
        'PHI': ('Philadelphia 76ers','East','Atlantic'),
        'PHX': ('Phoenix Suns',     'West', 'Pacific'),
        'POR': ('Portland Trail Blazers','West','Northwest'),
        'SAC': ('Sacramento Kings', 'West', 'Pacific'),
        'SAS': ('San Antonio Spurs','West', 'Southwest'),
        'TOR': ('Toronto Raptors',  'East', 'Atlantic'),
        'UTA': ('Utah Jazz',        'West', 'Northwest'),
        'WAS': ('Washington Wizards','East','Southeast'),
    }

    try:
        df = pd.read_csv('data/games.csv')
        df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])
        df = df[df['GAME_DATE'] >= '2025-10-01']  # 只看 2025-26 賽季
        records = []
        for _, row in df.iterrows():
            records.append({'abbr': row['TEAM_ABBREVIATION_HOME'], 'pts': row['PTS_HOME'],
                            'opp': row['PTS_AWAY'], 'win': int(row['HOME_WIN'])})
            records.append({'abbr': row['TEAM_ABBREVIATION_AWAY'], 'pts': row['PTS_AWAY'],
                            'opp': row['PTS_HOME'], 'win': 1 - int(row['HOME_WIN'])})

        stats = pd.DataFrame(records)
        grouped = stats.groupby('abbr').agg(
            wins=('win', 'sum'),
            games=('win', 'count'),
            ppg=('pts', 'mean'),
            opp_ppg=('opp', 'mean'),
        ).reset_index()
        grouped['losses'] = grouped['games'] - grouped['wins']
        grouped['win_rate'] = grouped['wins'] / grouped['games']

        result = []
        for _, row in grouped.iterrows():
            abbr = row['abbr']
            meta = TEAM_META.get(abbr, (abbr, 'Unknown', 'Unknown'))
            result.append({
                'abbreviation': abbr,
                'name': meta[0],
                'conference': meta[1],
                'division': meta[2],
                'wins': int(row['wins']),
                'losses': int(row['losses']),
                'winRate': round(float(row['win_rate']), 4),
                'pointsPerGame': round(float(row['ppg']), 1),
                'pointsAllowedPerGame': round(float(row['opp_ppg']), 1),
                'offensiveRating': round(float(row['ppg']), 1),
                'defensiveRating': round(float(row['opp_ppg']), 1),
            })

        conf = request.args.get('conference', 'all').lower()
        if conf != 'all':
            result = [t for t in result if t['conference'].lower() == conf]
        result.sort(key=lambda x: x['winRate'], reverse=True)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/schedule/today', methods=['GET'])
def schedule_today():
    """Get today's NBA games with win probability predictions."""
    from schedule_service import get_today_schedule
    from prediction_logger import save_predictions
    from datetime import datetime, timedelta, timezone
    try:
        games = get_today_schedule(model, features)
        et_date = datetime.now(timezone(timedelta(hours=-5))).strftime('%m/%d/%Y')
        save_predictions(games, et_date)
        return jsonify({'games': games, 'count': len(games)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/accuracy', methods=['GET'])
def accuracy():
    """Get prediction accuracy statistics."""
    from prediction_logger import get_accuracy_stats
    try:
        stats = get_accuracy_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    load_model()

    from apscheduler.schedulers.background import BackgroundScheduler
    import pytz

    def scheduled_daily_job():
        from schedule_service import get_today_schedule
        from prediction_logger import save_predictions, resolve_predictions
        from datetime import datetime, timedelta, timezone
        print("[Scheduler] Running daily job...")
        try:
            games = get_today_schedule(model, features)
            et_date = datetime.now(timezone(timedelta(hours=-5))).strftime('%m/%d/%Y')
            save_predictions(games, et_date)
            print(f"[Scheduler] Saved {len(games)} predictions for {et_date}")
        except Exception as e:
            print(f"[Scheduler] Save error: {e}")
        try:
            log = resolve_predictions()
            print(f"[Scheduler] Resolved: {sum(1 for e in log if e.get('actual_winner'))} total")
        except Exception as e:
            print(f"[Scheduler] Resolve error: {e}")

    scheduler = BackgroundScheduler(timezone=pytz.timezone('US/Eastern'))
    scheduler.add_job(scheduled_daily_job, 'cron', hour=14, minute=0)
    scheduler.start()
    print("[Scheduler] Started — runs daily at 14:00 ET")

    app.run(host='0.0.0.0', port=5050, debug=False)
