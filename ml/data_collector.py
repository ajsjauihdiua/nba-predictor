"""
NBA Data Collector
Fetches team stats and game results from nba_api
"""

import pandas as pd
import time
from nba_api.stats.endpoints import (
    leaguegamelog,
    teamdashboardbygeneralsplits,
    leaguestandingsv3
)
from nba_api.stats.static import teams


def get_all_teams():
    """Return all NBA teams as a dict {team_id: abbreviation}"""
    nba_teams = teams.get_teams()
    return {t['id']: t['abbreviation'] for t in nba_teams}


def get_game_log(season: str = '2023-24') -> pd.DataFrame:
    """
    Fetch all regular season games for a given season.
    season format: '2023-24'
    """
    print(f"[DataCollector] Fetching game log for season {season}...")
    log = leaguegamelog.LeagueGameLog(
        season=season,
        season_type_all_star='Regular Season',
        direction='ASC'
    )
    df = log.get_data_frames()[0]
    print(f"[DataCollector] Fetched {len(df)} team-game rows.")
    return df


def build_game_dataset(season: str = '2023-24') -> pd.DataFrame:
    """
    Build a paired game dataset where each row = one game,
    with stats for home team and away team.
    Returns a DataFrame ready for feature engineering.
    """
    df = get_game_log(season)

    # Identify home vs away from MATCHUP column (e.g. 'BOS vs. MIA' = home, 'MIA @ BOS' = away)
    df['IS_HOME'] = df['MATCHUP'].apply(lambda x: 1 if 'vs.' in x else 0)

    home = df[df['IS_HOME'] == 1].copy()
    away = df[df['IS_HOME'] == 0].copy()

    # Merge on GAME_ID
    merged = home.merge(
        away,
        on='GAME_ID',
        suffixes=('_HOME', '_AWAY')
    )

    # Target: did home team win?
    merged['HOME_WIN'] = (merged['WL_HOME'] == 'W').astype(int)

    columns = [
        'GAME_ID', 'GAME_DATE_HOME',
        'TEAM_ID_HOME', 'TEAM_ABBREVIATION_HOME',
        'TEAM_ID_AWAY', 'TEAM_ABBREVIATION_AWAY',
        'PTS_HOME', 'PTS_AWAY',
        'FG_PCT_HOME', 'FG3_PCT_HOME', 'FT_PCT_HOME',
        'REB_HOME', 'AST_HOME', 'TOV_HOME', 'PLUS_MINUS_HOME',
        'FG_PCT_AWAY', 'FG3_PCT_AWAY', 'FT_PCT_AWAY',
        'REB_AWAY', 'AST_AWAY', 'TOV_AWAY', 'PLUS_MINUS_AWAY',
        'HOME_WIN'
    ]

    result = merged[columns].rename(columns={'GAME_DATE_HOME': 'GAME_DATE'})
    print(f"[DataCollector] Built dataset with {len(result)} games.")
    return result


def save_dataset(df: pd.DataFrame, path: str = 'data/games.csv'):
    """Save the dataset to CSV"""
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False)
    print(f"[DataCollector] Saved to {path}")


def build_multi_season_dataset(seasons: list, path: str = 'data/games.csv') -> pd.DataFrame:
    """Fetch and combine game data from multiple seasons."""
    import time
    frames = []
    for season in seasons:
        print(f"[DataCollector] Fetching season {season}...")
        df = build_game_dataset(season)
        frames.append(df)
        time.sleep(1)
    combined = pd.concat(frames, ignore_index=True)
    combined = combined.drop_duplicates(subset=['GAME_ID'])
    combined = combined.sort_values('GAME_DATE').reset_index(drop=True)
    save_dataset(combined, path)
    print(f"[DataCollector] Combined dataset: {len(combined)} games across {len(seasons)} seasons")
    return combined


if __name__ == '__main__':
    df = build_game_dataset('2025-26')
    save_dataset(df)
    print(df.head())
