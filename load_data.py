import nflreadpy as nfl
import polars as pl

# every play from 2000 to 2026, keeping only interceptions
pbp = nfl.load_pbp(list(range(2000, 2027)))
ints = pbp.filter(pl.col("interception") == 1)

cols = ["season", "week", "season_type", "game_id", "posteam", "defteam", "qtr",
        "game_seconds_remaining", "score_differential", "down",
        "ydstogo", "yardline_100", "return_yards", "wp", "wpa", "epa",
        "interception_player_name", "passer_player_name", "passer_player_id", "desc"]
ints = ints.select(cols)

# look up each QB's full name (e.g. "Tom Brady") using their player id
players = nfl.load_players().select(["gsis_id", "display_name"])
ints = ints.join(players, left_on="passer_player_id", right_on="gsis_id", how="left")

# if a full name is missing, fall back to the short one
ints = ints.with_columns(
    pl.coalesce("display_name", "passer_player_name").alias("qb_name")
)

ints.write_csv("interceptions.csv")
print(ints.height, "interceptions saved")