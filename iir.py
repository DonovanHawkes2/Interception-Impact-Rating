import numpy as np
import pandas as pd


def load_iir(path="interceptions.csv"):
    df = pd.read_csv(path)
    df = df.dropna(subset=["wp", "wpa", "epa", "passer_player_name"])
    df["return_yards"] = df["return_yards"].fillna(0)

    # how much the pick hurt the offense
    df["wp_swing"] = (-df["wpa"]).clip(0, 1)   # win probability lost (0 to 1)
    df["ep_swing"] = -df["epa"]                # expected points lost
    ep_norm = (df["ep_swing"].clip(lower=0) / 10).clip(upper=1)

    # scoring threat: a pick at the opponent's 1 costs way more than at your own 20
    threat = 1 - df["yardline_100"].fillna(50) / 100

    core = 0.55 * df["wp_swing"] + 0.25 * ep_norm + 0.20 * threat

    # leverage: overtime is huge, otherwise close games late count more
    margin = df["score_differential"].abs()
    t = df["game_seconds_remaining"].clip(0, 3600)
    close_late = 0.8 + 0.4 * np.exp(-margin / 8) * np.sqrt(1 - t / 3600)
    leverage = np.where(df["qtr"] == 5, 1.35, close_late)

    # game-deciding: team had a real chance before, almost none after
    wp_after = df["wp"] + df["wpa"]
    deciding = np.where((df["wp"] >= 0.25) & (wp_after < 0.10), 1.25, 1.0)

    # playoff picks matter more
    if "season_type" in df.columns:
        playoff = np.where(df["season_type"] == "POST", 1.2, 1.0)
    else:
        playoff = 1.0

    # 4th down picks are a bit like punts
    down = np.where(df["down"] == 4, 0.85, 1.0)

    df["raw"] = core * leverage * deciding * playoff * down

    # 0 to 100: the worst pick of each season = 100.
    # the square root curve shrinks the gap at the top so one outlier
    # doesn't make every other pick look small.
    # CURVE is the dial: 1.0 = straight percentage, lower = tighter top end
    CURVE = 0.5
    season_max = df.groupby("season")["raw"].transform("max")
    df["IIR"] = (100 * (df["raw"] / season_max) ** CURVE).round(1)
    return df