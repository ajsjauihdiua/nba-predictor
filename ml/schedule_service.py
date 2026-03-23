"""
Schedule Service
Fetches today's NBA games and computes predictions using current rolling stats,
12-man roster player features, and NBA injury report adjustments.
"""

import pandas as pd
import numpy as np
import time
from datetime import datetime, timedelta
from nba_api.stats.endpoints import scoreboardv2
from nba_api.stats.static import teams as nba_teams_static

from player_data import (
    load_player_stats,
    compute_team_player_features,
    get_player_feature_names,
    get_injury_report,
    compute_injury_adjustment,
)

TEAM_ID_MAP = {
    'ATL': 1610612737, 'BOS': 1610612738, 'BKN': 1610612751,
    'CHA': 1610612766, 'CHI': 1610612741, 'CLE': 1610612739,
    'DAL': 1610612742, 'DEN': 1610612743, 'DET': 1610612765,
    'GSW': 1610612744, 'HOU': 1610612745, 'IND': 1610612754,
    'LAC': 1610612746, 'LAL': 1610612747, 'MEM': 1610612763,
    'MIA': 1610612748, 'MIL': 1610612749, 'MIN': 1610612750,
    'NOP': 1610612740, 'NYK': 1610612752, 'OKC': 1610612760,
    'ORL': 1610612753, 'PHI': 1610612755, 'PHX': 1610612756,
    'POR': 1610612757, 'SAC': 1610612758, 'SAS': 1610612759,
    'TOR': 1610612761, 'UTA': 1610612762, 'WAS': 1610612764,
}


def get_team_current_rolling_stats(data_path='data/games.csv', window=10):
    """
    Compute the most recent rolling team stats for every team from saved game data.
    Returns dict: { team_id -> { ROLL_PTS, ROLL_FG_PCT, ..., LAST_GAME_DATE } }
    """
    try:
        df = pd.read_csv(data_path)
        df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])
        df = df.sort_values('GAME_DATE')
    except FileNotFoundError:
        print("[Schedule] No game data found. Run train_model.py first.")
        return {}

    records = []
    for _, row in df.iterrows():
        records.append({
            'GAME_DATE': row['GAME_DATE'], 'TEAM_ID': row['TEAM_ID_HOME'],
            'PTS': row['PTS_HOME'], 'FG_PCT': row['FG_PCT_HOME'],
            'FG3_PCT': row['FG3_PCT_HOME'], 'REB': row['REB_HOME'],
            'AST': row['AST_HOME'], 'TOV': row['TOV_HOME'],
            'WIN': 1 if row['HOME_WIN'] == 1 else 0
        })
        records.append({
            'GAME_DATE': row['GAME_DATE'], 'TEAM_ID': row['TEAM_ID_AWAY'],
            'PTS': row['PTS_AWAY'], 'FG_PCT': row['FG_PCT_AWAY'],
            'FG3_PCT': row['FG3_PCT_AWAY'], 'REB': row['REB_AWAY'],
            'AST': row['AST_AWAY'], 'TOV': row['TOV_AWAY'],
            'WIN': 1 if row['HOME_WIN'] == 0 else 0
        })

    hist = pd.DataFrame(records).sort_values(['TEAM_ID', 'GAME_DATE'])
    stat_cols = ['PTS', 'FG_PCT', 'FG3_PCT', 'REB', 'AST', 'TOV', 'WIN']

    result = {}
    for team_id, grp in hist.groupby('TEAM_ID'):
        last_n = grp.tail(window)
        result[int(team_id)] = {f'ROLL_{c}': float(last_n[c].mean()) for c in stat_cols}

    # Also store last game date per team (for rest days)
    last_dates = hist.groupby('TEAM_ID')['GAME_DATE'].max()
    for team_id, last_date in last_dates.items():
        if int(team_id) in result:
            result[int(team_id)]['LAST_GAME_DATE'] = last_date

    return result


def get_team_recent_form_map(data_path='data/games.csv', window=10):
    """
    Returns dict: { team_id -> [1, 0, 1, ...] } — last N game results, oldest first.
    1 = win, 0 = loss.
    """
    try:
        df = pd.read_csv(data_path)
        df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])
        df = df.sort_values('GAME_DATE')
    except FileNotFoundError:
        return {}

    records = []
    for _, row in df.iterrows():
        records.append({'GAME_DATE': row['GAME_DATE'], 'TEAM_ID': row['TEAM_ID_HOME'], 'WIN': int(row['HOME_WIN'])})
        records.append({'GAME_DATE': row['GAME_DATE'], 'TEAM_ID': row['TEAM_ID_AWAY'], 'WIN': 1 - int(row['HOME_WIN'])})

    hist = pd.DataFrame(records).sort_values(['TEAM_ID', 'GAME_DATE'])
    form_map = {}
    for team_id, grp in hist.groupby('TEAM_ID'):
        form_map[int(team_id)] = grp.tail(window)['WIN'].tolist()
    return form_map


def get_rest_days(team_rolling, team_id):
    info = team_rolling.get(team_id, {})
    last_date = info.get('LAST_GAME_DATE')
    if last_date is None:
        return 2
    today = pd.Timestamp.now().normalize()
    delta = (today - pd.Timestamp(last_date)).days
    return max(1, min(delta, 10))


def _build_input_vector(h_stats, a_stats, h_player, a_player,
                        rest_h, rest_a, features):
    """
    Build the model input vector in the same column order as `features`.
    """
    stat_keys = ['PTS', 'FG_PCT', 'FG3_PCT', 'REB', 'AST', 'TOV', 'WIN']
    player_keys = get_player_feature_names()

    value_map = {}

    # Team rolling features (home)
    for k in stat_keys:
        value_map[f'ROLL_{k}_H'] = h_stats.get(
            f'ROLL_{k}',
            100 if k == 'PTS' else 0.45 if 'PCT' in k else 0.5
        )
    # Team rolling features (away)
    for k in stat_keys:
        value_map[f'ROLL_{k}_A'] = a_stats.get(
            f'ROLL_{k}',
            100 if k == 'PTS' else 0.45 if 'PCT' in k else 0.5
        )

    # Rest
    value_map['REST_DAYS_HOME'] = rest_h
    value_map['REST_DAYS_AWAY'] = rest_a
    value_map['REST_ADVANTAGE'] = rest_h - rest_a

    # Player features (home)
    for k in player_keys:
        value_map[f'P_H_{k}'] = h_player.get(k, 0.0)
    # Player features (away)
    for k in player_keys:
        value_map[f'P_A_{k}'] = a_player.get(k, 0.0)

    return [value_map.get(f, 0.0) for f in features]


def get_today_schedule(model, features, data_path='data/games.csv'):
    """
    Fetch tomorrow's NBA games and return predictions enriched with
    player-level features and injury adjustments.
    """
    # --- Tomorrow's scoreboard (Taiwan perspective) ---
    # Taiwan is UTC+8, NBA uses ET (UTC-5).
    # "Tomorrow morning" in Taiwan = "tonight" in ET → query today's ET date.
    try:
        from datetime import timezone
        et_now = datetime.now(timezone(timedelta(hours=-5)))
        game_date = et_now.strftime('%m/%d/%Y')
        print(f"[Schedule] Fetching games for ET date {game_date}...")
        time.sleep(0.6)
        board = scoreboardv2.ScoreboardV2(game_date=game_date)
        game_header = board.get_data_frames()[0].drop_duplicates(subset=['GAME_ID'])
        line_score  = board.get_data_frames()[1]  # LineScore (team info per game)
    except Exception as e:
        print(f"[Schedule] Error fetching scoreboard: {e}")
        return []

    if game_header.empty:
        return []

    # Build static team lookup: id -> {name, city, abbreviation}
    static_teams = {t['id']: t for t in nba_teams_static.get_teams()}

    # Build wins/losses from line_score (TEAM_WINS_LOSSES = "47-35")
    wl_map = {}
    for _, row in line_score.iterrows():
        tid  = int(row['TEAM_ID'])
        wl   = str(row.get('TEAM_WINS_LOSSES', '0-0'))
        parts = wl.split('-')
        wl_map[tid] = (int(parts[0]) if parts[0].isdigit() else 0,
                       int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0)

    # Convert game_header rows to our game format
    games = []
    for _, row in game_header.iterrows():
        h_id = int(row['HOME_TEAM_ID'])
        a_id = int(row['VISITOR_TEAM_ID'])
        h_meta = static_teams.get(h_id, {})
        a_meta = static_teams.get(a_id, {})
        h_wl = wl_map.get(h_id, (0, 0))
        a_wl = wl_map.get(a_id, (0, 0))

        game_time_est = str(row.get('GAME_STATUS_TEXT', 'TBD')).strip()

        # Convert ET → Taiwan time (ET = UTC-5, Taiwan = UTC+8, diff = +13h)
        try:
            clean = game_time_est.upper().replace(' ET', '').strip()
            t = datetime.strptime(clean, '%I:%M %p')
            tw_hour = (t.hour + 13) % 24
            game_time_str = f"{tw_hour:02d}:{t.minute:02d}"
        except Exception:
            game_time_str = game_time_est

        games.append({
            'gameId':     str(row.get('GAME_ID', '')),
            'gameStatus': 1,
            'gameStatusText': game_time_est,
            'homeTeam': {
                'teamId':       h_id,
                'teamName':     h_meta.get('nickname', ''),
                'teamCity':     h_meta.get('city', ''),
                'teamTricode':  h_meta.get('abbreviation', ''),
                'wins':         h_wl[0],
                'losses':       h_wl[1],
                'score':        0,
            },
            'awayTeam': {
                'teamId':       a_id,
                'teamName':     a_meta.get('nickname', ''),
                'teamCity':     a_meta.get('city', ''),
                'teamTricode':  a_meta.get('abbreviation', ''),
                'wins':         a_wl[0],
                'losses':       a_wl[1],
                'score':        0,
            },
            'gameTimeLocal': game_time_str,
        })

    # --- Static data sources ---
    team_rolling = get_team_current_rolling_stats(data_path)
    form_map = get_team_recent_form_map(data_path)

    player_df = load_player_stats()
    team_groups = {}
    if not player_df.empty:
        team_groups = {
            abbr: grp.sort_values('GAME_DATE')
            for abbr, grp in player_df.groupby('TEAM_ABBREVIATION')
        }

    injury_df = get_injury_report()
    today_ts  = pd.Timestamp.now().normalize()

    results = []
    for game in games:
        home = game['homeTeam']
        away = game['awayTeam']
        h_id      = int(home['teamId'])
        a_id      = int(away['teamId'])
        h_tricode = home.get('teamTricode', '')
        a_tricode = away.get('teamTricode', '')

        h_stats = team_rolling.get(h_id, {})
        a_stats = team_rolling.get(a_id, {})

        rest_h = get_rest_days(team_rolling, h_id)
        rest_a = get_rest_days(team_rolling, a_id)

        h_player = compute_team_player_features(h_tricode, today_ts, team_groups)
        a_player = compute_team_player_features(a_tricode, today_ts, team_groups)

        input_vector = _build_input_vector(
            h_stats, a_stats, h_player, a_player, rest_h, rest_a, features
        )

        prob = [0.5, 0.5]
        if model is not None:
            try:
                X = np.array(input_vector).reshape(1, -1)
                prob = model.predict_proba(X)[0].tolist()
            except Exception as e:
                print(f"[Schedule] Prediction error: {e}")

        if not injury_df.empty:
            h_adj = compute_injury_adjustment(h_tricode, injury_df, team_groups, today_ts)
            a_adj = compute_injury_adjustment(a_tricode, injury_df, team_groups, today_ts)
            prob[1] = float(np.clip(prob[1] + h_adj - a_adj, 0.05, 0.95))
            prob[0] = 1.0 - prob[1]

        results.append({
            'game_id':          game.get('gameId'),
            'game_status':      1,
            'game_status_text': game.get('gameStatusText', ''),
            'game_time':        game.get('gameTimeLocal', 'TBD'),
            'home_team': {
                'id':          h_id,
                'name':        home.get('teamName', ''),
                'city':        home.get('teamCity', ''),
                'tricode':     h_tricode,
                'wins':        home.get('wins', 0),
                'losses':      home.get('losses', 0),
                'score':       0,
                'recent_form': form_map.get(h_id, []),
            },
            'away_team': {
                'id':          a_id,
                'name':        away.get('teamName', ''),
                'city':        away.get('teamCity', ''),
                'tricode':     a_tricode,
                'wins':        away.get('wins', 0),
                'losses':      away.get('losses', 0),
                'score':       0,
                'recent_form': form_map.get(a_id, []),
            },
            'home_win_probability': round(prob[1], 4),
            'away_win_probability': round(prob[0], 4),
            'predicted_winner':     'home' if prob[1] >= 0.5 else 'away',
        })

    return results
