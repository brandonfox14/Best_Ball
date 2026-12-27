"""Postseason screenshot ingestion. Opponent drafts are never inferred."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import statistics

SLOTS=("QB","RB","RB","WR","WR","WR","TE","FLEX")
POS=("QB","RB","WR","TE")
TEAM_FIELDS=["comparison_id","season","playoff_round","nfl_week","role","username","draft_id","slot","draft_link_status","points","rank","advance","payout","score_status","notes","QB","RB","WR","TE","QB_points","RB_points","WR_points","TE_points","FLEX_points","bench_points","zero_or_negative_players","zero_or_negative_starters","optimal_points"]
LINE_FIELDS=["comparison_id","season","playoff_round","nfl_week","role","username","draft_id","slot","rank","advance","lineup_slot","started","screenshot_row","board_name","player","player_key","position","dk_points","draft_round","overall_pick"]
MATCH_FIELDS=["comparison_id","season","playoff_round","nfl_week","draft_id","slot","draft_link_status","portfolio_points","portfolio_rank","portfolio_advance","opponent","opponent_points","opponent_rank","winner","winner_points","gap_to_first","comparison_margin","score_status"]
PLAYER_FIELDS=["season","playoff_round","nfl_week","group","player_key","player","position","observed_rosters","rostered","started","start_share","dk_points"]
ROUND_FIELDS=["season","playoff_round","nfl_week","reported_portfolio_entries","captured_comparisons","missing_comparisons","portfolio_firsts","portfolio_first_rate_captured","exact_draft_links","unmatched_portfolio_rosters","average_winner_points","median_winner_points","min_winner_points","max_winner_points","score_status"]
WEEK_FIELDS=["season","player_key","player","position","nfl_week","espn_ppr","dk_ppr","source","observations","score_status"]

def build_playoffs(raw, drafts, picks, canonical, key, write, issues):
    teams=[]; lineups=[]; matches=[]; rounds=[]; player_rows=[]; week_rows=[]
    roster_lookup={}
    for d in drafts:
        roster_lookup[d["draft_id"]]=[p for p in picks if p["draft_id"]==d["draft_id"] and p["slot"]==d["my_slot"]]
    for meta_file in sorted(raw.glob("*/playoffs/round_*.json")):
        meta=json.loads(meta_file.read_text())
        season=meta["season"]; rnd=meta["round"]; week=meta["nfl_week"]; status=meta["score_status"]
        blocks=meta_file.with_suffix(".txt").read_text().strip().split("\n\n")
        round_teams=[]; round_lines=[]; round_matches=[]
        for block in blocks:
            lines=[s.strip() for s in block.splitlines() if s.strip() and not s.startswith("#")]
            if not lines: continue
            seq,my_rank,my_total,my_payout,opponent,op_rank,op_total,op_payout=lines[0].split("|")
            cid=f"{season}-R{rnd:02d}-{seq}"
            assert len(lines)==21,cid
            vals=[[],[]]
            for idx,row in enumerate(lines[1:]):
                for side,cell in enumerate(row.split(";")):
                    name,pos,score=cell.split("|"); score=float(score)
                    assert pos in POS,(cid,row)
                    starter=idx<8
                    lineup=SLOTS[idx] if starter else "BN"
                    assert not starter or pos==lineup or (lineup=="FLEX" and pos!="QB"),(cid,idx,cell)
                    nm=canonical(name,pos)
                    vals[side].append(dict(screenshot_row=idx+1,lineup_slot=lineup,started=int(starter),board_name=name,player=nm,player_key=key(nm,pos),position=pos,dk_points=score))
            # Own entries linked only by a unique exact 20-player identity match.
            identities={x["player_key"] for x in vals[0]}
            found=[did for did,pp in roster_lookup.items() if len(pp)==20 and {p["player_key"] for p in pp}==identities]
            did=found[0] if len(found)==1 else None
            link_status="exact 20-player roster match" if did else "unmatched or ambiguous; draft unknown"
            my_slot=next(d["my_slot"] for d in drafts if d["draft_id"]==did) if did else None
            if did is None: issues.append(dict(draft_id=None,issue=f"{cid}: no unique complete portfolio draft match; original draft left blank."))
            draft_map={p["player_key"]:p for p in roster_lookup.get(did,[])}
            my_rank=int(my_rank); op_rank=int(op_rank); my_total=float(my_total); op_total=float(op_total)
            assert (my_rank==1 and op_rank==2) or (my_rank!=1 and op_rank==1),cid
            assert (my_total>op_total)==(my_rank==1),cid
            base=dict(comparison_id=cid,season=season,playoff_round=rnd,nfl_week=week)
            for side, (rank,total,payout,username) in enumerate([(my_rank,my_total,my_payout,"bfox_14"),(op_rank,op_total,op_payout,opponent)]):
                v=vals[side]
                assert len({x["player_key"] for x in v})==20,cid
                starter=v[:8]
                assert abs(sum(x["dk_points"] for x in starter)-total)<1e-6,(cid,username,total)
                ordered={p:sorted([x["dk_points"] for x in v if x["position"]==p],reverse=True) for p in POS}
                n={"QB":1,"RB":2,"WR":3,"TE":1}
                flex=max(z for p in ("RB","WR","TE") for z in ordered[p][n[p]:])
                optimum=round(sum(sum(ordered[p][:n[p]]) for p in POS)+flex,2)
                assert abs(optimum-total)<1e-6,(cid,username,optimum,total)
                role="portfolio" if side==0 else "opponent"
                common=dict(**base,role=role,username=username,draft_id=did if side==0 else None,slot=my_slot if side==0 else None,rank=rank,advance=int(rank==1))
                c=Counter(x["position"] for x in v)
                team=dict(**common,draft_link_status=link_status if side==0 else "opponent draft unknown",points=total,payout=float(payout),score_status=status,notes="Displayed first place implies advancement under reported rule; screenshot still in progress. Winnings not verified settled payout.",**{p:c[p] for p in POS},**{f"{p}_points":round(sum(x["dk_points"] for x in starter if x["lineup_slot"]==p),2) for p in POS},FLEX_points=starter[7]["dk_points"],bench_points=round(sum(x["dk_points"] for x in v[8:]),2),zero_or_negative_players=sum(x["dk_points"]<=0 for x in v),zero_or_negative_starters=sum(x["dk_points"]<=0 for x in starter),optimal_points=optimum)
                round_teams.append(team)
                for x in v:
                    pr=draft_map.get(x["player_key"],{}) if side==0 else {}
                    round_lines.append(dict(**common,**x,draft_round=pr.get("round"),overall_pick=pr.get("overall_pick")))
            winner="bfox_14" if my_rank==1 else opponent
            round_matches.append(dict(**base,draft_id=did,slot=my_slot,draft_link_status=link_status,portfolio_points=my_total,portfolio_rank=my_rank,portfolio_advance=int(my_rank==1),opponent=opponent,opponent_points=op_total,opponent_rank=op_rank,winner=winner,winner_points=max(my_total,op_total),gap_to_first=round(my_total-max(my_total,op_total),2),comparison_margin=round(my_total-op_total,2),score_status=status))
        teams.extend(round_teams); lineups.extend(round_lines);matches.extend(round_matches)
        winners=[t for t in round_teams if t["rank"]==1]
        n=len(round_matches)
        observed=meta.get("reported_portfolio_entries")
        if observed is not None and observed!=n:issues.append(dict(draft_id=None,issue=f"{season} Round {rnd}: {n} comparison screenshots captured of {observed} stated portfolio entries; missing entries not inferred."))
        rounds.append(dict(season=season,playoff_round=rnd,nfl_week=week,reported_portfolio_entries=observed,captured_comparisons=n,missing_comparisons=observed-n if observed is not None else None,portfolio_firsts=sum(m["portfolio_advance"] for m in round_matches),portfolio_first_rate_captured=sum(m["portfolio_advance"] for m in round_matches)/n,exact_draft_links=sum(m["draft_id"] is not None for m in round_matches),unmatched_portfolio_rosters=sum(m["draft_id"] is None for m in round_matches),average_winner_points=round(statistics.mean(t["points"] for t in winners),2),median_winner_points=statistics.median(t["points"] for t in winners),min_winner_points=min(t["points"] for t in winners),max_winner_points=max(t["points"] for t in winners),score_status=status))
        for group,pred in [("winner",lambda t:t["rank"]==1),("portfolio_nonwinner",lambda t:t["role"]=="portfolio" and t["rank"]!=1),("runner_up_comparison",lambda t:t["role"]=="opponent" and t["rank"]==2),("all_portfolio",lambda t:t["role"]=="portfolio")]:
            subset=[t for t in round_teams if pred(t)]
            if not subset: continue
            grouped=defaultdict(list)
            for x in round_lines:
                if pred(x): grouped[x["player_key"]].append(x)
            for pk,rows in sorted(grouped.items()):
                player_rows.append(dict(season=season,playoff_round=rnd,nfl_week=week,group=group,player_key=pk,player=rows[0]["player"],position=rows[0]["position"],observed_rosters=len(subset),rostered=len(rows),started=sum(r["started"] for r in rows),start_share=round(sum(r["started"] for r in rows)/len(subset),6),dk_points=rows[0]["dk_points"] if len({r["dk_points"] for r in rows})==1 else None))
    seen=defaultdict(list)
    for row in lineups: seen[(row["season"],row["nfl_week"],row["player_key"])].append(row)
    for (season,week,pk),group in sorted(seen.items()):
        values={x["dk_points"] for x in group}
        if len(values)>1:issues.append(dict(draft_id=None,issue=f"{season} Week {week} {pk}: conflicting displayed DK points {sorted(values)}; all lineup observations retained."))
        week_rows.append(dict(season=season,player_key=pk,player=group[0]["player"],position=group[0]["position"],nfl_week=week,espn_ppr=None,dk_ppr=next(iter(values)) if len(values)==1 else None,source="DraftKings playoff screenshots",observations=len(group),score_status="consistent screenshot points" if len(values)==1 else "conflicting screenshot points"))
    for name,rows,fields in [("playoffs",teams,TEAM_FIELDS),("playoff_matchups",matches,MATCH_FIELDS),("playoff_lineups",lineups,LINE_FIELDS),("playoff_players",player_rows,PLAYER_FIELDS),("playoff_rounds",rounds,ROUND_FIELDS),("player_weeks",week_rows,WEEK_FIELDS)]:
        write(name,rows,fields)
