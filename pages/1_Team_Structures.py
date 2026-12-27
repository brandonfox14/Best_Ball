import streamlit as st
from src import analysis as a
from src import ui

st.set_page_config(page_title="Team Structures | Best Ball",layout="wide")
st.title("Team Structures")
r=ui.load()
dataset,objective,mode,slot,_=ui.controls(r)
prior=a.base_rate(dataset,objective)
s=a.at_slot(dataset,slot)
ui.population_caption(s,objective,prior)

st.subheader("Core / QB / TE goals")
st.caption("Core = total RB + WR selections. The three-part goal measures roster composition without treating RB and WR as interchangeable lineup starters.")
g=a.goal_table(s,objective,prior,mode=mode)
ui.frame(g)
if not g.empty:
    chart=g.head(12).set_index("Goal")[["Success rate","Evidence score"]]
    st.bar_chart(chart,horizontal=True)

st.subheader("RB / WR / QB / TE breakdown")
st.caption("The same rosters grouped by exact positional counts, including each RB/WR split.")
ui.frame(a.aggregate(s,["Core","RB","WR","QB","TE"],objective,prior,mode))

st.subheader("How the core was split")
if not g.empty:
    goals=[(int(x.Core),int(x.QB),int(x.TE)) for _,x in g.iterrows()]
    goal=st.selectbox("Goal structure",goals,format_func=a.goal_label)
    ui.frame(a.aggregate(a.goal_subset(s,goal),["RB","WR"],objective,prior,mode))
