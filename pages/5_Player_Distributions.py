import streamlit as st
from src import analysis as a,ui
st.title("Player Distributions")
r,obj,mode,slot,minimum=ui.controls(ui.load())
r=a.at_slot(r,slot);p=ui.tables()["picks"]
catalog=p.drop_duplicates("player_key").sort_values("player")
names={x.player_key:f"{x.player} ({x.position})" for x in catalog.itertuples()}
options=list(names)
c1,c2=st.columns(2)
excluded=c1.multiselect("Exclude teams with ANY selected player",options,format_func=names.get)
required=c2.multiselect("Require ALL selected players",options,format_func=names.get)
sub=a.roster_filter(r,p,excluded,required)
st.subheader("Filtered team results")
st.caption("Original room standings stay fixed after filters; excluded teams do not transfer their placements to remaining teams.")
s=a.statistics(sub,obj);all_s=a.statistics(r,obj)
for col,label,k in zip(st.columns(5),["Matching rosters","Advanced","1st","2nd","3rd"],["Rosters","Advanced","First","Second","Third"]):
    col.metric(label,s[k],delta=s[k]-all_s[k])
ui.population_caption(sub,obj)
st.subheader("Player results in filtered cohort")
d=ui.players(sub,p,obj,mode,minimum)
if not d.empty:
    event=ui.stats_frame(d.drop(columns="Player ID"),mode,key="player_results",select=True,height=450)
    row=event.selection.rows[0] if event is not None and event.selection.rows else 0
    selected=st.selectbox("Inspect player",d["Player ID"].tolist(),index=min(row,len(d)-1),format_func=names.get,key=f"selected_player_{row}")
    st.subheader(f"{names[selected]} — best reported scoring teams")
    ui.roster_detail(a.roster_filter(sub,p,required=[selected]),p,key=f"p_{selected}")
else:st.info("No players match these filters.")
st.subheader("Best scoring teams after your filters")
ui.roster_detail(sub,p,key="filtered_players")
st.subheader("Roster structures after your filters")
ui.stats_frame(a.goal_table(sub,obj,exact=True,mode=mode,min_support=minimum),mode)
