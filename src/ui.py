"""Shared Streamlit presentation for the three research pages."""
from __future__ import annotations
import pandas as pd
import streamlit as st
from src import analysis as a

COLORS={"RB":"#D3E8CF","WR":"#F8E5AA","QB":"#EFD0D2","TE":"#D0E5F5","Core":"#DCEBE9"}

@st.cache_data
def load():
    return a.load_archive()

def controls(r, *, slot=True, default_slot=None, interactive=False):
    """Consistent filters for research pages."""
    with st.sidebar:
        st.subheader("Research settings")
        contests=["All contests",*sorted(r.contest.dropna().unique())]
        contest=st.selectbox("Contest",contests)
        objective=st.selectbox("Success definition",["Finish top 2","Finish 1st"])
        order=st.selectbox("Rank results by",["Evidence score","Success rate"],
                           help="Evidence score shrinks raw rates toward the selected contest baseline using eight equivalent prior observations. Raw success rate does not adjust for sample size.")
        pick=default_slot
        if slot:
            if interactive:
                pick=st.selectbox("Draft slot",list(range(1,13)),index=(default_slot or 7)-1)
            else:
                options=[None,*range(1,13)]
                pick=st.selectbox("Draft slot",options,index=default_slot or 0,format_func=lambda x:"All slots" if x is None else f"Pick {x}")
        minimum=st.number_input("Minimum cohort sample",min_value=1,max_value=50,value=5,step=1,
                                help="The assistant falls back to broader historical cohorts if the exact context has fewer resolved rosters than this. Individual position samples can still be small.") if interactive else 5
        if st.button("Reload data",width="stretch"):
            st.cache_data.clear()
            st.rerun()
    dataset=a.filter_contest(r,contest)
    return dataset,objective,order,pick,int(minimum)

def population_caption(r,objective,prior):
    x=a.statistics(r,objective,prior)
    st.caption(f"{x['Rosters']:,} complete rosters · {x['Resolved']:,} resolved outcomes · {x['Pending']} pending · Historical baseline {prior:.1%}.")
    st.caption("Observed 2026 results only. Evidence score is a sample-adjusted ranking aid, not a probability forecast.")

def frame(df, *, selection=False, height=None):
    if df.empty:
        st.info("No historical observations match these filters.")
        return
    config={}
    for col in df.columns:
        if col in ("Success rate","Evidence score","QB share","TE share","QB success rate","TE success rate"):
            config[col]=st.column_config.NumberColumn(format="percent")
    kwargs=dict(hide_index=True,width="stretch",column_config=config)
    if height is not None:kwargs["height"]=height
    st.dataframe(df,**kwargs)

def filtered_stats(df):
    if df.empty:return df
    return df.drop(columns=["Pending"],errors="ignore") if "Pending" in df and not df.Pending.any() else df

def path_matrix(examples,slot=None,prefix=()):
    columns={}
    for i,(g,path) in enumerate(examples,1):
        example=path["Example RB/WR sequence"].split(" · ")
        columns[f"Goal {i} · {g['Core']}C / {g['QB']}QB / {g['TE']}TE"]=example
    if not columns:return
    rows=pd.DataFrame(columns)
    rows.index=[f"R{r:02d}"+(f" · #{a.overall_pick(slot,r)}" if slot else "") for r in range(1,21)]
    if prefix:rows.insert(0,"Your picks",list(prefix)+["—"]*(20-len(prefix)))
    st.dataframe(rows.style.map(lambda p:f"background-color:{COLORS.get(p,'#F5F6F7')};color:#20303C"),width="stretch",height=min(735,38+35*len(rows)))

def display_examples(examples,slot=None,prefix=()):
    if not examples:
        st.info("No observed successful historical goal paths. Try all slots or fewer filter constraints.")
        return
    for i,(g,path) in enumerate(examples,1):
        with st.container(border=True):
            c1,c2=st.columns([2,1])
            c1.markdown(f"**{i}. {g['Goal']}**")
            example=path["Example RB/WR sequence"].split(" · ")
            c1.caption(f"Example path split: {example.count('RB')} RB / {example.count('WR')} WR")
            rate=g["Success rate"]
            c2.metric("Observed success",f"{rate:.1%}" if pd.notna(rate) else "—",help="Successes divided by resolved outcomes in this goal.")
            st.caption(f"Goal: {int(g['Successes'])}/{int(g['Resolved'])} successful · Evidence score {g['Evidence score']:.1%}" if pd.notna(g["Evidence score"]) else "Goal: no resolved outcomes")
            st.write(f"**QB rounds:** {path['QB rounds']}  ·  **TE rounds:** {path['TE rounds']}")
            st.caption(f"Illustrative core/QB/TE path: {int(path['Successes'])}/{int(path['Resolved'])} successful · Example {path['Example draft']}, slot {path['Example slot']}.")
            if path["Resolved"]<5:st.caption("Small path sample; use as an example, not a reliable ranking of timing.")
    path_matrix(examples,slot,prefix)

def format_best(table):
    if table.empty:return "No picks remaining",None
    eligible=table.loc[table["Fits your roster"]&table.Successes.gt(0)]
    if eligible.empty:return "No observed successful feasible pick",None
    x=eligible.iloc[0]
    return str(x.Next),x

def next_panel(name, result):
    st.markdown(f"**{name}**")
    label,row=format_best(result["context"])
    if row is not None:
        st.metric("Highest-ranked feasible position",label)
        st.caption(f"{int(row.Successes)}/{int(row.Resolved)} successful · Raw rate {row['Success rate']:.1%} · Evidence score {row['Evidence score']:.1%}.")
        if row.Resolved<5:st.caption("Small position sample.")
    else:st.info(label)
    st.caption(f"Comparison used: {result['used']} ({result['n']} resolved).")
    frame(filtered_stats(result["context"]))
    if result["used"]!=result["exact_label"]:
        with st.expander(f"Exact comparison: {result['exact_label']}",expanded=True):
            frame(filtered_stats(result["exact"]))
    with st.expander("Comparison cohort sizes"):
        frame(pd.DataFrame([{"Comparison":k,"Rosters":v} for k,v in result["contexts"].items()]))
