"""
Player Data Collection and Feature Engineering
Fetches 12-man roster stats (starters + bench) per team and computes rolling averages.
"""

import pandas as pd
import numpy as np
import time
import os
from nba_api.stats.endpoints import leaguedashplayerstats, playergamelog

SEASON = '2025-26'
DATA_DIR = 'data'
PLAYER_STATS_PATH = f'{DATA_DIR}/player_stats.csv'

ROSTER_SIZE = 12   # starters (5) + bench (7)
STARTER_SIZE = 5   # top 5 by scoring = "starters"
WINDOW = 10        # rolling average window


def get_top_players_per_team(season=SEASON, roster_size=ROSTER_SIZE, min_games=8):
    """
    Get top `roster_size` players per team by points per game.
    min_games filters out injured players who barely played.
    """
    print("[PlayerData] Fetching league-wide player stats...")
    time.sleep(1)
    stats = leaguedashplayerstats.LeagueDashPlayerStats(
        season=season
    ).get_data_frames()[0]

    keep_cols = ['PLAYER_ID', 'PLAYER_NAME', 'TEAM_ID', 'TEAM_ABBREVIATION',
                 'GP', 'PTS', 'REB', 'AST', 'STL', 'BLK', 'FG_PCT', 'FG3_PCT', 'MIN']
    stats = stats[[c for c in keep_cols if c in stats.columns]]

    # Filter players with enough games played
    stats = stats[stats['GP'] >= min_games].copy()

    # Top roster_size per team by minutes played (best proxy for actual rotation role)
    # Use sort + head to avoid pandas groupby.apply column-drop issue
    top = (
        stats.sort_values('MIN', ascending=False)
        .groupby('TEAM_ABBREVIATION', group_keys=False)
        .head(roster_size)
        .reset_index(drop=True)
    )

    # Assign roster rank by minutes (1 = most minutes = most important)
    top = top.sort_values(['TEAM_ABBREVIATION', 'MIN'], ascending=[True, False])
    top['ROSTER_RANK'] = top.groupby('TEAM_ABBREVIATION').cumcount() + 1
    top = top.reset_index(drop=True)

    print(f"[PlayerData] {len(top)} key players across "
          f"{top['TEAM_ABBREVIATION'].nunique()} teams "
          f"(up to {roster_size} per team)")
    return top


def fetch_player_game_log(player_id, season=SEASON):
    """Fetch game-by-game stats for one player. Returns None on failure."""
    time.sleep(0.6)
    try:
        logs = playergamelog.PlayerGameLog(
            player_id=player_id,
            season=season
        ).get_data_frames()[0]
        return logs
    except Exception as e:
        print(f"[PlayerData] Error fetching player {player_id}: {e}")
        return None


def build_player_rolling_stats(season=SEASON, roster_size=ROSTER_SIZE, window=WINDOW):
    """
    Fetch game logs for every key player and compute rolling averages.
    Saves result to data/player_stats.csv. Returns the DataFrame.
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    top_players = get_top_players_per_team(season, roster_size=roster_size)
    all_logs = []

    total = len(top_players)
    for idx, player in top_players.iterrows():
        player_id   = int(player['PLAYER_ID'])
        player_name = player['PLAYER_NAME']
        team_abbr   = player['TEAM_ABBREVIATION']
        team_id     = int(player['TEAM_ID'])
        rank        = int(player['ROSTER_RANK'])

        print(f"[PlayerData] [{idx+1}/{total}] {player_name} ({team_abbr} #{rank})...")
        logs = fetch_player_game_log(player_id, season)

        if logs is None or len(logs) < 3:
            continue

        logs['GAME_DATE'] = pd.to_datetime(logs['GAME_DATE'])
        logs = logs.sort_values('GAME_DATE').reset_index(drop=True)

        # Rolling averages (shift 1 to prevent data leakage)
        for col in ['PTS', 'REB', 'AST', 'STL', 'BLK', 'FG_PCT', 'FG3_PCT']:
            if col in logs.columns:
                logs[f'ROLL_{col}'] = (
                    logs[col].rolling(window, min_periods=3).mean().shift(1)
                )

        # True Shooting %: TS% = PTS / (2 * (FGA + 0.44 * FTA))
        if all(c in logs.columns for c in ['PTS', 'FGA', 'FTA']):
            denom = 2 * (logs['FGA'] + 0.44 * logs['FTA'])
            logs['TS_PCT'] = np.where(denom > 0, logs['PTS'] / denom, 0)
            logs['ROLL_TS_PCT'] = logs['TS_PCT'].rolling(window, min_periods=3).mean().shift(1)

        logs['PLAYER_ID']        = player_id
        logs['PLAYER_NAME']      = player_name
        logs['TEAM_ABBREVIATION'] = team_abbr
        logs['TEAM_ID']          = team_id
        logs['ROSTER_RANK']      = rank

        all_logs.append(logs)

    if not all_logs:
        print("[PlayerData] No player data collected!")
        return pd.DataFrame()

    combined = pd.concat(all_logs, ignore_index=True)
    combined.to_csv(PLAYER_STATS_PATH, index=False)
    print(f"[PlayerData] Saved {len(combined)} player-game records to {PLAYER_STATS_PATH}")
    return combined


def load_player_stats():
    """Load saved player stats CSV. Returns empty DataFrame if not found."""
    if not os.path.exists(PLAYER_STATS_PATH):
        return pd.DataFrame()
    df = pd.read_csv(PLAYER_STATS_PATH)
    df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])
    return df


# ---------------------------------------------------------------------------
# Feature helpers
# ---------------------------------------------------------------------------

def _default_player_features():
    """League-average fallback values when data is missing."""
    return {
        'STAR_PTS':    22.0,
        'STAR_REB':     5.0,
        'STAR_AST':     4.0,
        'STAR_STL':     1.2,
        'STAR_FG_PCT':  0.46,
        'STAR_3P_PCT':  0.36,
        'STAR_TS_PCT':  0.57,
        'STARTER5_PTS': 85.0,   # top-5 combined pts
        'STARTER5_REB': 23.0,
        'STARTER5_AST': 18.0,
        'BENCH_PTS':    35.0,   # bench (6-12) combined pts
    }


def get_player_feature_names():
    """Ordered list of player feature names (prefix P_H_ / P_A_ added externally)."""
    return [
        'STAR_PTS', 'STAR_REB', 'STAR_AST', 'STAR_STL',
        'STAR_FG_PCT', 'STAR_3P_PCT', 'STAR_TS_PCT',
        'STARTER5_PTS', 'STARTER5_REB', 'STARTER5_AST',
        'BENCH_PTS',
    ]


def compute_team_player_features(team_abbr, game_date, team_groups,
                                  starter_size=STARTER_SIZE):
    """
    For a given team and game date, return aggregated rolling player features.
    team_groups: dict { team_abbr -> sorted DataFrame }
    """
    team_data = team_groups.get(team_abbr)
    if team_data is None or team_data.empty:
        return _default_player_features()

    # Only use games BEFORE this game_date (no leakage)
    pre = team_data[team_data['GAME_DATE'] < game_date]
    if pre.empty:
        return _default_player_features()

    # Latest rolling stats per player
    latest = (
        pre.sort_values('GAME_DATE')
        .groupby('PLAYER_ID')
        .last()
        .reset_index()
    )

    # Sort by roster rank (rank 1 = most minutes = most important player)
    latest = latest.sort_values('ROSTER_RANK')

    starters = latest.iloc[:starter_size]
    bench    = latest.iloc[starter_size:]

    def safe_sum(df, col): return float(df[col].sum()) if col in df.columns else 0.0
    def safe_val(row, col, default): return float(row[col]) if col in row.index and pd.notna(row[col]) else default

    features = {}

    # Star player (rank #1)
    if len(starters) >= 1:
        star = starters.iloc[0]
        features['STAR_PTS']    = safe_val(star, 'ROLL_PTS',    22.0)
        features['STAR_REB']    = safe_val(star, 'ROLL_REB',     5.0)
        features['STAR_AST']    = safe_val(star, 'ROLL_AST',     4.0)
        features['STAR_STL']    = safe_val(star, 'ROLL_STL',     1.2)
        features['STAR_FG_PCT'] = safe_val(star, 'ROLL_FG_PCT',  0.46)
        features['STAR_3P_PCT'] = safe_val(star, 'ROLL_FG3_PCT', 0.36)
        features['STAR_TS_PCT'] = safe_val(star, 'ROLL_TS_PCT',  0.57)
    else:
        for k, v in _default_player_features().items():
            if k.startswith('STAR_'):
                features[k] = v

    # Top-5 starters combined
    features['STARTER5_PTS'] = safe_sum(starters, 'ROLL_PTS')
    features['STARTER5_REB'] = safe_sum(starters, 'ROLL_REB')
    features['STARTER5_AST'] = safe_sum(starters, 'ROLL_AST')

    # Bench (6-12) combined scoring
    features['BENCH_PTS'] = safe_sum(bench, 'ROLL_PTS')

    return features


# ---------------------------------------------------------------------------
# Injury report
# ---------------------------------------------------------------------------

def get_injury_report():
    """
    Fetch the official NBA injury report.
    Returns a DataFrame with columns: PlayerName, Team, CurrentStatus.
    Returns empty DataFrame on failure.
    """
    try:
        from nba_api.data.endpoints import injuryreport
        time.sleep(0.5)
        report = injuryreport.InjuryReport()
        df = report.get_data_frames()[0]
        return df
    except Exception as e:
        print(f"[PlayerData] Injury report unavailable: {e}")
        return pd.DataFrame()


def compute_injury_adjustment(team_tricode, injury_df, team_groups, today):
    """
    Compute a win-probability adjustment (-1.0 to +1.0 scale, added to logit/prob).
    Penalty per absent player based on their roster rank.
    Returns a float to ADD to the home_win_probability.
    """
    if injury_df.empty or team_groups.get(team_tricode) is None:
        return 0.0

    # Map team tricode to full name isn't reliable; match by abbreviation or partial name
    # The injury report 'Team' column usually has team abbreviation or full name
    team_col = None
    for col in ['Team', 'TEAM', 'team', 'TEAM_ABBREVIATION']:
        if col in injury_df.columns:
            team_col = col
            break
    if team_col is None:
        return 0.0

    team_injuries = injury_df[
        injury_df[team_col].str.upper().str.contains(team_tricode, na=False)
    ]

    if team_injuries.empty:
        return 0.0

    # Find name column
    name_col = next((c for c in ['Player_Name', 'PlayerName', 'PLAYER_NAME', 'Name']
                     if c in injury_df.columns), None)
    status_col = next((c for c in ['Current_Status', 'CurrentStatus', 'STATUS']
                       if c in injury_df.columns), None)
    if not name_col or not status_col:
        return 0.0

    # Status weights (negative = bad for the team)
    STATUS_WEIGHT = {
        'out':          -1.0,
        'doubtful':     -0.75,
        'questionable': -0.35,
        'probable':     -0.10,
    }

    # Get latest player roster for this team
    team_data = team_groups.get(team_tricode, pd.DataFrame())
    if team_data.empty:
        return 0.0
    pre = team_data[team_data['GAME_DATE'] < today]
    if pre.empty:
        return 0.0
    latest = (pre.sort_values('GAME_DATE')
              .groupby('PLAYER_ID').last()
              .reset_index()
              .sort_values('ROSTER_RANK'))

    adjustment = 0.0
    # Penalty by roster rank: rank 1 is most impactful
    RANK_PENALTY = {1: 0.07, 2: 0.04, 3: 0.03, 4: 0.02, 5: 0.015,
                    6: 0.01, 7: 0.008, 8: 0.006, 9: 0.005,
                    10: 0.004, 11: 0.003, 12: 0.002}

    for _, inj_row in team_injuries.iterrows():
        inj_name   = str(inj_row[name_col]).lower()
        status_raw = str(inj_row[status_col]).lower()
        weight = next((v for k, v in STATUS_WEIGHT.items() if k in status_raw), 0.0)
        if weight == 0.0:
            continue

        # Match to a player in our roster (fuzzy: check if last name matches)
        for _, p in latest.iterrows():
            p_name = str(p.get('PLAYER_NAME', '')).lower()
            # Check if last name of injured player appears in roster name
            inj_last = inj_name.split()[-1] if inj_name.split() else ''
            if inj_last and inj_last in p_name:
                rank = int(p.get('ROSTER_RANK', 12))
                penalty = RANK_PENALTY.get(rank, 0.002)
                adjustment += weight * penalty
                break

    return round(adjustment, 4)
