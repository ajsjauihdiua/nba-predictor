"""
Feature Engineering
Creates rolling statistics and derived features for model training.
Includes team-level rolling stats, rest days, and player-level roster features.
"""

import pandas as pd
import numpy as np


def add_rolling_stats(df: pd.DataFrame, window: int = 10) -> pd.DataFrame:
    """
    For each team, compute rolling averages of key stats
    over the last N games before each matchup.
    """
    df = df.sort_values('GAME_DATE').copy()
    df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])

    # Build a per-team game history by combining home and away appearances
    records = []
    for _, row in df.iterrows():
        records.append({
            'GAME_DATE': row['GAME_DATE'],
            'GAME_ID': row['GAME_ID'],
            'TEAM_ID': row['TEAM_ID_HOME'],
            'PTS': row['PTS_HOME'],
            'FG_PCT': row['FG_PCT_HOME'],
            'FG3_PCT': row['FG3_PCT_HOME'],
            'REB': row['REB_HOME'],
            'AST': row['AST_HOME'],
            'TOV': row['TOV_HOME'],
            'WIN': row['HOME_WIN']
        })
        records.append({
            'GAME_DATE': row['GAME_DATE'],
            'GAME_ID': row['GAME_ID'],
            'TEAM_ID': row['TEAM_ID_AWAY'],
            'PTS': row['PTS_AWAY'],
            'FG_PCT': row['FG_PCT_AWAY'],
            'FG3_PCT': row['FG3_PCT_AWAY'],
            'REB': row['REB_AWAY'],
            'AST': row['AST_AWAY'],
            'TOV': row['TOV_AWAY'],
            'WIN': 1 - row['HOME_WIN']
        })

    team_history = pd.DataFrame(records).sort_values(['TEAM_ID', 'GAME_DATE'])

    # Compute rolling stats per team (shift by 1 to avoid data leakage)
    stat_fields = ['PTS', 'FG_PCT', 'FG3_PCT', 'REB', 'AST', 'TOV', 'WIN']
    for col in stat_fields:
        team_history[f'ROLL_{col}'] = (
            team_history.groupby('TEAM_ID')[col]
            .transform(lambda x: x.shift(1).rolling(window, min_periods=3).mean())
        )

    roll_cols = [f'ROLL_{c}' for c in stat_fields]

    # Merge rolling stats back to main df
    home_roll = team_history[['GAME_ID', 'TEAM_ID'] + roll_cols].copy()
    home_roll.columns = ['GAME_ID', 'TEAM_ID'] + [f'{c}_H' for c in roll_cols]

    away_roll = team_history[['GAME_ID', 'TEAM_ID'] + roll_cols].copy()
    away_roll.columns = ['GAME_ID', 'TEAM_ID'] + [f'{c}_A' for c in roll_cols]

    df = df.merge(
        home_roll, left_on=['GAME_ID', 'TEAM_ID_HOME'], right_on=['GAME_ID', 'TEAM_ID'], how='left'
    ).drop(columns='TEAM_ID')

    df = df.merge(
        away_roll, left_on=['GAME_ID', 'TEAM_ID_AWAY'], right_on=['GAME_ID', 'TEAM_ID'], how='left'
    ).drop(columns='TEAM_ID')

    return df


def add_rest_days(df: pd.DataFrame) -> pd.DataFrame:
    """Add days since last game for home and away teams."""
    df = df.sort_values('GAME_DATE').copy()
    df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])

    last_game = {}

    rest_home, rest_away = [], []
    for _, row in df.iterrows():
        h = row['TEAM_ID_HOME']
        a = row['TEAM_ID_AWAY']
        date = row['GAME_DATE']

        rest_home.append((date - last_game[h]).days if h in last_game else 7)
        rest_away.append((date - last_game[a]).days if a in last_game else 7)

        last_game[h] = date
        last_game[a] = date

    df['REST_DAYS_HOME'] = rest_home
    df['REST_DAYS_AWAY'] = rest_away
    df['REST_ADVANTAGE'] = df['REST_DAYS_HOME'] - df['REST_DAYS_AWAY']
    return df


def add_player_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add 12-man roster rolling stats as features.
    Requires data/player_stats.csv (built by player_data.py).
    If the file is missing, player features are filled with league-average defaults.
    """
    from player_data import (load_player_stats, compute_team_player_features,
                              get_player_feature_names, _default_player_features)

    player_df = load_player_stats()
    feature_names = get_player_feature_names()

    if player_df.empty:
        print("[FeatureEngineer] player_stats.csv not found — using default player features.")
        defaults = _default_player_features()
        for n in feature_names:
            df[f'P_H_{n}'] = defaults.get(n, 0.0)
            df[f'P_A_{n}'] = defaults.get(n, 0.0)
        return df

    # Pre-group player data by team for fast lookup
    team_groups = {
        abbr: grp.sort_values('GAME_DATE')
        for abbr, grp in player_df.groupby('TEAM_ABBREVIATION')
    }

    home_records, away_records = [], []

    for _, row in df.iterrows():
        game_date  = pd.Timestamp(row['GAME_DATE'])
        home_abbr  = row['TEAM_ABBREVIATION_HOME']
        away_abbr  = row['TEAM_ABBREVIATION_AWAY']

        h = compute_team_player_features(home_abbr, game_date, team_groups)
        a = compute_team_player_features(away_abbr, game_date, team_groups)

        home_records.append(h)
        away_records.append(a)

    for n in feature_names:
        df[f'P_H_{n}'] = [r.get(n, 0.0) for r in home_records]
        df[f'P_A_{n}'] = [r.get(n, 0.0) for r in away_records]

    print(f"[FeatureEngineer] Added {len(feature_names) * 2} player features.")
    return df


def get_feature_columns():
    """Return the feature column names used for training (order matters)."""
    from player_data import get_player_feature_names

    roll_stats = ['PTS', 'FG_PCT', 'FG3_PCT', 'REB', 'AST', 'TOV', 'WIN']
    home_team  = [f'ROLL_{s}_H' for s in roll_stats]
    away_team  = [f'ROLL_{s}_A' for s in roll_stats]
    rest       = ['REST_DAYS_HOME', 'REST_DAYS_AWAY', 'REST_ADVANTAGE']

    player_names = get_player_feature_names()
    home_player  = [f'P_H_{n}' for n in player_names]
    away_player  = [f'P_A_{n}' for n in player_names]

    return home_team + away_team + rest + home_player + away_player


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Full pipeline: team rolling stats + rest days + player features, drop nulls."""
    df = add_rolling_stats(df)
    df = add_rest_days(df)
    df = add_player_features(df)
    features = get_feature_columns()
    df = df.dropna(subset=features).reset_index(drop=True)
    print(f"[FeatureEngineer] {len(df)} games after dropping nulls.")
    return df
