import nflreadpy as nfl
import polars as pl

pbp = nfl.load_pbp(list(range(2000, 2027)))
ints = pbp.filter(pl.col("interception") == 1)

cols = ["season", "game_id", "posteam", "defteam", "qtr",
        "game_seconds_remaining", "score_differential", "down",
        "ydstogo", "yardline_100", "return_yards", "wp", "wpa", "epa"]
ints = ints.select(cols)

ints.write_csv("interceptions.csv")
print(ints.height, "interceptions saved")