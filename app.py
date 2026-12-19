# streamlit turns this Python file into a website
import streamlit as st
# load_iir is the function in iir.py that calculates every rating
from iir import load_iir

st.set_page_config(page_title="Interception Impact Rating")

# switch the whole page to Times New Roman using a bit of CSS
css = """
html, body, h1, h2, h3, p, div, span, label, input {
    font-family: "Times New Roman", Times, serif !important;
}
"""
tag = "style"
st.markdown(f"<{tag}>{css}</{tag}>", unsafe_allow_html=True)

st.title("Interception Impact Rating")
st.write("100 = the most damaging interception of that season.")


# cache_data means the ratings are calculated once, not on every click
@st.cache_data
def get_data():
    data = load_iir()
    return data.dropna(subset=["qb_name"])


all_df = get_data()

# two pages: look up a QB, or see the top 10 picks of a season
tab_qb, tab_top = st.tabs(["QB lookup", "Top 10 by year"])

# ---------------- QB lookup ----------------
with tab_qb:
    # key="qb" makes Streamlit remember the QB when other filters change
    qbs = sorted(all_df["qb_name"].unique())
    qb = st.selectbox("Search QB", qbs, index=None,
                      placeholder="Type a QB's name", key="qb")

    if qb is not None:
        qb_ints = all_df[all_df["qb_name"] == qb]

        # new QB picked, so reset the year and team filters
        if st.session_state.get("last_qb") != qb:
            st.session_state["year"] = "All"
            st.session_state["team"] = "All"
            st.session_state["last_qb"] = qb

        cur_year = st.session_state.get("year", "All")
        cur_team = st.session_state.get("team", "All")

        # years he played for the chosen team
        year_pool = qb_ints if cur_team == "All" else qb_ints[qb_ints["posteam"] == cur_team]
        years = ["All"] + sorted(year_pool["season"].unique(), reverse=True)
        if cur_year not in years:
            cur_year = "All"
            st.session_state["year"] = "All"

        # teams he played for in the chosen year
        team_pool = qb_ints if cur_year == "All" else qb_ints[qb_ints["season"] == cur_year]
        teams = ["All"] + sorted(team_pool["posteam"].dropna().unique())
        if cur_team not in teams:
            st.session_state["team"] = "All"

        c1, c2, c3 = st.columns(3)
        year = c1.selectbox("Year", years, key="year")
        team = c2.selectbox("Team", teams, key="team")
        sort = c3.selectbox("Sort by", ["Date", "Most impactful"])

        ints = qb_ints
        if year != "All":
            ints = ints[ints["season"] == year]
        if team != "All":
            ints = ints[ints["posteam"] == team]

        if sort == "Date":
            ints = ints.sort_values(["season", "week"])
        else:
            ints = ints.sort_values("IIR", ascending=False)

        if len(ints) == 0:
            st.write("No interceptions for those filters.")
        else:
            st.subheader(f"{qb} - {len(ints)} INTs, avg IIR {ints['IIR'].mean():.1f}")

            # readable label for each pick, with its rating
            options = {}
            for i, row in ints.iterrows():
                options[i] = (f"{row.IIR} | {row.season} Week {row.week} "
                              f"vs {row.defteam} ({row.interception_player_name})")

            picked = st.radio("Select an interception", list(options),
                              format_func=options.get)
            p = ints.loc[picked]

            # the main number plus what went into it
            st.metric("IIR", p["IIR"])
            m1, m2, m3 = st.columns(3)
            m1.metric("WP lost", f"{p['wp_swing'] * 100:.1f}%")
            m2.metric("EP lost", f"{p['ep_swing']:.2f}")
            m3.metric("Return yds", int(p["return_yards"]))
            st.write(f"Quarter {int(p['qtr'])}, score diff {int(p['score_differential'])}")
            st.write(p["desc"])

# ---------------- Top 10 by year ----------------
with tab_top:
    season = st.selectbox("Season", sorted(all_df["season"].unique(), reverse=True))
    top = all_df[all_df["season"] == season].nlargest(10, "IIR")

    # one entry per pick so the full play text always shows
    for rank, (_, r) in enumerate(top.iterrows(), start=1):
        st.markdown(f"**{rank}. {r.IIR}** | {r.qb_name} ({r.posteam}) vs {r.defteam}, "
                    f"Week {r.week} | picked by {r.interception_player_name}")
        st.caption(r.desc)
        st.divider()