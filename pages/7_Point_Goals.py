import altair as alt
import pandas as pd
import streamlit as st
from src import analysis as a,ui
st.title("Point Goals")
raw=ui.tables();r=ui.results()
contest=st.sidebar.selectbox("Contest",["All contests",*sorted(r.contest.unique())])
goal=st.sidebar.number_input("Weekly goal",min_value=1.0,max_value=400.0,value=150.0,step=5.0)
which=st.radio("Weekly scoring cohort",["Advancing teams (1st + 2nd)","First place","Second place","Third place"],horizontal=True)
positions={"Advancing teams (1st + 2nd)":(1,2),"First place":(1,),"Second place":(2,),"Third place":(3,)}[which]
provisional=st.checkbox("Include provisionally aligned weekly scores",value=False)
weeks=a.weekly_scoring(r,raw["weeks"],contest,positions,provisional)
summary=a.weekly_summary(weeks,goal)
def box_chart(df,x,target,axis_title):
    data=df.loc[df.N.gt(0)]
    if data.empty:st.info("No known scores for this cohort.");return
    base=alt.Chart(data).encode(x=alt.X(f"{x}:O",sort=data[x].tolist(),title=axis_title),tooltip=[x,"N",*[alt.Tooltip(c,format=".1f") for c in ("Minimum","Q1","Median","Q3","Maximum","Mean")]])
    whiskers=base.mark_rule(color="#8B949E").encode(y=alt.Y("Minimum:Q",title="Points",scale=alt.Scale(zero=False)),y2="Maximum:Q")
    boxes=base.mark_bar(size=20,color="#69A998").encode(y="Q1:Q",y2="Q3:Q")
    median=base.mark_tick(color="#183A44",thickness=2,size=20).encode(y="Median:Q")
    mean=base.mark_point(filled=True,color="#E3AF44",size=65).encode(y="Mean:Q")
    rule=alt.Chart(pd.DataFrame({"Goal":[target]})).mark_rule(color="#E38A5A",strokeDash=[7,5],strokeWidth=2).encode(y="Goal:Q")
    st.altair_chart((whiskers+boxes+median+mean+rule).properties(height=355),width="stretch")
st.subheader("Weekly scoring distribution")
st.caption("Whiskers = actual minimum and maximum; box = middle 50%; line = median; gold dot = mean; dashed line = weekly goal. Sample sizes vary by week. Missing scores are not imputed.")
box_chart(summary,"Week",goal,"NFL week")
ui.frame(summary)
totals=a.total_scores(r,raw["drafts"],contest)
target=goal*14
st.subheader("Total points by final placement")
st.metric("14-week points goal",f"{target:,.0f}")
t=pd.DataFrame([{"Placement":name,**a.distribution_summary(totals.loc[totals.finish.eq(rank),"total_points"],target)} for rank,name in [(1,"1st"),(2,"2nd — cutoff"),(3,"3rd — just missed")]])
box_chart(t,"Placement",target,"Placement")
ui.frame(t)
st.caption("Second place is the room's advancement cutoff. Third-place totals include known scores even if the corresponding draft slot is not identified.")
seconds=totals.loc[totals.finish.eq(2),"total_points"];thirds=totals.loc[totals.finish.eq(3),"total_points"]
c1,c2=st.columns(2)
c1.metric("Known cutoffs at or below goal",f"{seconds.le(target).mean():.1%}" if len(seconds) else "—",help=f"{len(seconds)} reported second-place scores. Ties are not guaranteed advancement.")
c2.metric("Known third-place scores below goal",f"{thirds.lt(target).mean():.1%}" if len(thirds) else "—")
if len(totals):
    wide=totals.pivot(index="draft_id",columns="finish",values="total_points").rename(columns={1:"First",2:"Cutoff",3:"Third"}).reset_index()
    if {"Cutoff","Third"}.issubset(wide.columns):wide["Gap"]=wide.Cutoff-wide.Third
    st.subheader("Room-by-room cutoff and third place")
    ui.frame(wide)
