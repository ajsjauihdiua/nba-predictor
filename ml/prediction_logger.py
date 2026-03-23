"""
Prediction Logger
Saves tomorrow's predictions and resolves actual results after games are played.
"""

import json
import os
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

LOG_FILE = 'data/prediction_log.json'


def _et_now():
    return datetime.now(timezone(timedelta(hours=-5)))


def load_log():
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, 'r') as f:
        raw = json.load(f)
    # Deduplicate by (date, home_team) — keeps first occurrence
    seen = set()
    deduped = []
    for e in raw:
        key = (e.get('date', ''), e.get('home_team', ''))
        if key not in seen:
            seen.add(key)
            deduped.append(e)
    if len(deduped) < len(raw):
        _save_log(deduped)
        print(f"[PredLog] Cleaned {len(raw) - len(deduped)} duplicate entries")
    return deduped


def _save_log(log):
    os.makedirs('data', exist_ok=True)
    with open(LOG_FILE, 'w') as f:
        json.dump(log, f, indent=2)


def save_predictions(games, et_date_str):
    """Save predictions for a given ET date. Skips if already logged for that date."""
    log = load_log()
    existing_keys = {(e['date'], e['home_team']) for e in log}
    new_entries = []

    for game in games:
        home = game.get('home_team', {})
        away = game.get('away_team', {})
        h_tricode = home.get('tricode', '')
        a_tricode = away.get('tricode', '')

        if (et_date_str, h_tricode) in existing_keys:
            continue

        h_prob = game.get('home_win_probability', 0.5)
        a_prob = game.get('away_win_probability', 0.5)
        max_prob = max(h_prob, a_prob)
        confidence = 'high' if max_prob >= 0.65 else 'medium' if max_prob >= 0.55 else 'low'

        new_entries.append({
            'date': et_date_str,
            'game_id': game.get('game_id', ''),
            'home_team': h_tricode,
            'away_team': a_tricode,
            'predicted_winner': h_tricode if game.get('predicted_winner') == 'home' else a_tricode,
            'home_prob': round(h_prob, 4),
            'away_prob': round(a_prob, 4),
            'confidence': confidence,
            'actual_winner': None,
            'logged_at': datetime.now().isoformat(),
        })

    if new_entries:
        log.extend(new_entries)
        _save_log(log)
        print(f"[PredLog] Saved {len(new_entries)} predictions for {et_date_str}")


def _resolve_game(entry):
    """Fetch actual winner for one unresolved entry. Returns tricode or None."""
    from nba_api.stats.endpoints import scoreboardv2

    game_date = entry['date']  # MM/DD/YYYY
    try:
        game_dt = datetime.strptime(game_date, '%m/%d/%Y')
    except ValueError:
        return None

    if game_dt.date() >= _et_now().replace(tzinfo=None).date():
        return None  # Not played yet

    try:
        time.sleep(0.6)
        board = scoreboardv2.ScoreboardV2(game_date=game_date)
        line_score = board.get_data_frames()[1]
        if line_score.empty:
            return None

        home = entry['home_team']
        away = entry['away_team']

        for game_id in line_score['GAME_ID'].unique():
            rows = line_score[line_score['GAME_ID'] == game_id]
            abbrs = set(rows['TEAM_ABBREVIATION'].tolist())
            if {home, away} != abbrs:
                continue
            scores = {r['TEAM_ABBREVIATION']: r['PTS'] for _, r in rows.iterrows()}
            h_pts = scores.get(home)
            a_pts = scores.get(away)
            if h_pts is None or a_pts is None:
                return None
            try:
                return home if float(h_pts) > float(a_pts) else away
            except (ValueError, TypeError):
                return None
    except Exception as e:
        print(f"[PredLog] Resolve error {game_date} {entry['home_team']}: {e}")
    return None


def resolve_predictions():
    """Fill in actual_winner for all unresolved past entries. Returns full log."""
    log = load_log()
    updated = False
    for entry in log:
        if entry.get('actual_winner') is not None:
            continue
        winner = _resolve_game(entry)
        if winner:
            entry['actual_winner'] = winner
            updated = True
    if updated:
        _save_log(log)
    return log


def get_accuracy_stats():
    """Resolve pending predictions then compute accuracy statistics."""
    log = resolve_predictions()
    resolved = [e for e in log if e.get('actual_winner') is not None]

    base = {
        'total_predictions': len(log),
        'resolved': len(resolved),
        'correct': 0,
        'accuracy': None,
        'by_confidence': {},
        'recent_results': [],
        'daily_accuracy': [],
    }

    if not resolved:
        return base

    correct = sum(1 for e in resolved if e['predicted_winner'] == e['actual_winner'])
    base['correct'] = correct
    base['accuracy'] = round(correct / len(resolved) * 100, 1)

    for tier in ('high', 'medium', 'low'):
        entries = [e for e in resolved if e.get('confidence') == tier]
        if entries:
            c = sum(1 for e in entries if e['predicted_winner'] == e['actual_winner'])
            base['by_confidence'][tier] = {
                'total': len(entries),
                'correct': c,
                'accuracy': round(c / len(entries) * 100, 1),
            }

    recent = sorted(resolved, key=lambda x: x['date'])[-30:]
    base['recent_results'] = [
        {
            'date': e['date'],
            'home': e['home_team'],
            'away': e['away_team'],
            'predicted': e['predicted_winner'],
            'actual': e['actual_winner'],
            'correct': e['predicted_winner'] == e['actual_winner'],
            'confidence': e.get('confidence', 'medium'),
            'home_prob': round(e.get('home_prob', 0.5) * 100, 1),
            'away_prob': round(e.get('away_prob', 0.5) * 100, 1),
        }
        for e in recent
    ]

    daily = defaultdict(lambda: {'correct': 0, 'total': 0})
    for e in resolved:
        d = e['date']
        daily[d]['total'] += 1
        if e['predicted_winner'] == e['actual_winner']:
            daily[d]['correct'] += 1

    base['daily_accuracy'] = [
        {
            'date': d,
            'accuracy': round(daily[d]['correct'] / daily[d]['total'] * 100, 1),
            'total': daily[d]['total'],
            'correct': daily[d]['correct'],
        }
        for d in sorted(daily.keys())
    ]

    return base
