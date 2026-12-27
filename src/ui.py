"""Shared controls and displays for Best Ball research pages."""
import pandas as pd
import streamlit as st
from src import analysis as a

COLORS={"RB":"#CBE8CE","WR":"#F8E5AA","QB":"#EFD0D2","TE":"#D0E5F5","Core":"#DCEBE9"}

@st.cache_data
def tables():
    return a.load_tables()

@st.cache_data
def load():
    d=tables();return a.prepare_rosters(d["room"],d["drafts"])

@st.cache_data
def results():
    d=tables();return a.prepare_results(d["room"],d["drafts"])

@st.cache_data
def players(r,picks,objective,mode,minimum):
    return a.player_distribution(r,picks,objective,mode,minimum)

def controls(r,*,slot=True,default_slot=None,interactive=False):
    with st.sidebar:
        st.subheader("Research settings")
        contest=st.selectbox("Contest",["All contests",*sorted(r.contest.dropna().unique())])
        objective=st.selectbox("Success definition",a.OBJECTIVES)
        mode=st.selectbox("Rank results by",a.METRICS,help="League rate: successes / capped opportunities across rooms. League hit rate: rooms with a success / eligible rooms. Team rate: successes / resolved teams.")
        pick=default_slot
        if slot:
            options=list(range(1,13)) if interactive else [None,*range(1,13)]
            pick=st.selectbox("Draft slot",options,index=options.index(default_slot if default_slot in options else options[0]),format_func=lambda x:"All slots" if x is None else f"Pick {x}")
        minimum=st.number_input("Minimum evaluated teams",min_value=5,max_value=100,value=5,step=1,help="Smaller samples always sort after supported groups. Unresolved outcomes are not counted as losses.")
        if st.button("Reload data",width="stretch"):
            st.cache_data.clear();st.rerun()
    return a.filter_contest(r,contest),objective,mode,pick,int(minimum)

def population_caption(r,objective):
    s=a.statistics(r,objective)
    st.caption(f"{s['Rosters']:,} rosters · {s['Resolved']:,} resolved team outcomes · {s['Evaluated leagues']} evaluated rooms · {s['Pending']} unresolved")
    st.caption("League rate = total actual successes ÷ sum of capped opportunities per room (up to 2 for advancement; 1 for an individual placement). League hit rate counts rooms with at least one success. Incomplete boards and unresolved matching outcomes are excluded from league rates. Historical results, not forecasts.")

def frame(df,*,height=None,key=None,select=False):
    if df.empty:
        st.info("No historical observations match these filters.");return None
    config={c:st.column_config.NumberColumn(format="percent") for c in df.columns if "rate" in c.lower() or "share" in c.lower() or c=="At/above goal"}
    for c in df.columns:
        if c in ["total_points","Mean","Minimum","Maximum","Median","Q1","Q3","PPG","Total points","Cutoff","Gap"]:
            config[c]=st.column_config.NumberColumn(format="%.2f")
    kw=dict(hide_index=True,width="stretch",column_config=config)
    if height is not None:kw["height"]=height
    if key:kw["key"]=key
    if select:kw.update(on_select="rerun",selection_mode="single-row")
    return st.dataframe(df,**kw)

def stats_frame(df,mode="League rate",**kwargs):
    descriptors=[c for c in df.columns if c not in a.STAT_COLS+["Sample"]]
    cols=descriptors+list(dict.fromkeys([mode,"Sample","Rosters","Advanced","First","Second","Third","League wins","League chances","League rate","League hit rate","Team rate","Evaluated teams","Evaluated leagues","Resolved","Pending","Leagues","Successes","Leagues with success"]))
    return frame(df[[c for c in cols if c in df]],**kwargs)

def display_examples(examples,slot=None,prefix=(),mode="League rate"):
    if not examples:
        st.info("No successful goal structure meets the minimum sample. Smaller observations remain in the table above.");return
    paths={}
    for i,(g,p) in enumerate(examples,1):
        with st.container(border=True):
            c1,c2=st.columns([2,1])
            c1.markdown(f"**{g['Goal']}**")
            c1.caption(f"{g['Sample']} · {int(g['Rosters'])} rosters · {int(g['League wins'])}/{int(g['League chances'])} league opportunities")
            c2.metric(mode,f"{g[mode]:.1%}" if pd.notna(g[mode]) else "—")
            st.write(f"**QB rounds:** {p['QB rounds']}  |  **TE rounds:** {p['TE rounds']}")
            st.caption(f"Illustrative actual path: {p['Sample']}, {p['Example draft']} / slot {p['Example slot']}. Not a recommended fixed sequence.")
            paths[f"{i}. {g['Goal']}"]=p["Example RB/WR sequence"].split(" · ")
    df=pd.DataFrame(paths)
    df.insert(0,"Round",list(range(1,21)))
    if slot:df.insert(1,"Overall pick",[a.overall_pick(slot,r) for r in range(1,21)])
    if prefix:df.insert(1,"Your picks",list(prefix)+["—"]*(20-len(prefix)))
    st.dataframe(df.style.map(lambda p:f"background-color:{COLORS[p]};color:#202B33" if p in COLORS else ""),hide_index=True,width="stretch",height=740)

def next_panel(name,result,mode):
    st.markdown(f"**{name}**")
    t=result["context"]
    support=t.loc[t["Fits your roster"]&t.Sample.eq("Supported")&t[mode].gt(0)]
    if not support.empty and not result["used"].startswith("Unconditional"):
        x=support.iloc[0]
        st.metric("Highest supported position",x.Next)
        st.caption(f"{mode}: {x[mode]:.1%} · {int(x['League wins'])}/{int(x['League chances'])} league opportunities · {int(x['Evaluated teams'])} evaluated teams")
    else:st.info("No adequately supported successful conditional position; review the observed samples below.")
    st.caption(f"Comparison: {result['used']} ({result['n']} evaluated teams)")
    stats_frame(t,mode)
    if result["used"]!=result["exact_label"]:
        with st.expander("Exact previous pick order",expanded=True):
            stats_frame(result["exact"],mode)
    if result["used"]!="Unconditional round benchmark" and result["used"]!="All rosters (Round 1)":
        with st.expander("Unconditional benchmark — not a continuation"):
            stats_frame(result["benchmark"],mode)

def roster_detail(r,picks,*,key,limit=25):
    top=a.best_rosters(r,limit)
    st.caption(f"{int(r.total_points.notna().sum())} of {len(r)} matching rosters have reported total points. Unknown totals are not ranked.")
    if top.empty:
        st.info("No known total points in this cohort.");return
    display=top[["draft_id","slot","username","finish","total_points","Core","RB","WR","QB","TE"]]
    event=frame(display,key=key+"_rows",select=True)
    row=event.selection.rows[0] if event is not None and event.selection.rows else 0
    row=min(row,len(top)-1)
    options=list(range(len(top)))
    choice=st.selectbox("Inspect draft",options,index=row,format_func=lambda x:f"{top.iloc[x].draft_id} · pick {int(top.iloc[x].slot)} · {top.iloc[x].username} · {top.iloc[x].total_points:.2f}",key=key+"_choice_"+str(row))
    selected=top.iloc[choice]
    p=picks.loc[picks.draft_id.eq(selected.draft_id)&picks.slot.eq(selected.slot)].sort_values("round")
    frame(p[["round","overall_pick","position","player","draft_day_adp"]])
