import unittest
import pandas as pd
from src import analysis as a

def room(finish,ids=None,complete=None):
    n=len(finish);d=pd.DataFrame({"draft_id":ids or ["A"]*n,"slot":range(1,n+1),"finish":finish,"board_complete":complete or [1]*n})
    d["top2_outcome"]=d.finish.isin([1,2]).astype(float).where(d.finish.notna())
    return d

class LeagueMetricTests(unittest.TestCase):
    def test_twelve_same(self):
        s=a.statistics(room(list(range(1,13))))
        self.assertEqual((s["League wins"],s["League chances"],s["League rate"]),(2,2,1))
        self.assertAlmostEqual(s["Team rate"],2/12)
    def test_six_strategies(self):
        r=room(list(range(1,13)));r["strategy"]=[i//2 for i in range(12)]
        t=a.aggregate(r,["strategy"])
        self.assertEqual(t.set_index("strategy").loc[0,"League rate"],1)
        self.assertEqual(t.set_index("strategy").loc[1,"League rate"],0)
    def test_one_winner_single(self):
        r=room(list(range(1,13)));r["strategy"]=["A"]+["B"]*11
        t=a.aggregate(r,["strategy"]).set_index("strategy")
        self.assertEqual(t.loc["A","League rate"],1)
        self.assertEqual(t.loc["B","League rate"],.5)
        self.assertEqual(t.loc["A","League chances"],1)
    def test_pooled(self):
        x=a.statistics(room([1,5,8,2,4,6],["A","A","A","B","C","C"]))
        self.assertEqual((x["League wins"],x["League chances"]),(2,5))
        self.assertAlmostEqual(x["League hit rate"],2/3)
    def test_pending_incomplete(self):
        x=a.statistics(room([1,None,2,5,1],["A","A","B","B","C"],[1,1,1,1,0]))
        self.assertEqual((x["League wins"],x["League chances"],x["Evaluated teams"]),(1,2,2))
        self.assertEqual(x["Pending"],1)
    def test_sample_order(self):
        r=room([1,4,5,6,7,8,1],["A"]*6+["B"]);r["strategy"]=["large"]*6+["small"]
        t=a.aggregate(r,["strategy"])
        self.assertEqual(t.iloc[0].strategy,"large")
        self.assertEqual(t.iloc[1]["League rate"],1)

class ArchiveAnalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=a.load_tables();cls.r=a.prepare_rosters(cls.d["room"],cls.d["drafts"])
        cls.results=a.prepare_results(cls.d["room"],cls.d["drafts"])
    def test_population(self):
        self.assertEqual(len(self.r),466);self.assertEqual(len(self.results),468)
        self.assertEqual(a.statistics(self.r)["Advanced"],76)
        self.assertEqual(a.statistics(self.r)["League rate"],1)
    def test_snake(self):
        self.assertEqual([a.overall_pick(7,i) for i in range(1,5)],[7,18,31,42])
    def test_goal_counts(self):
        for exact in (True,False):
            t=a.goal_table(self.r,exact=exact)
            self.assertEqual(t.Rosters.sum(),466)
            self.assertEqual(t.Advanced.sum(),76)
        self.assertFalse(a.goal_feasible(("WR",)*13,(14,3,3)))
        self.assertTrue(a.goal_feasible(("WR",)*4,(6,8,3,3)))
    def test_context(self):
        for prefix in [("WR",)*4,("RB",)*3,()]:
            x=a.choose_next(self.r,prefix)
            self.assertEqual(set(x["exact"].Next),set(a.POSITION))
            exact=self.r[self.r.path.map(lambda p:p[:len(prefix)]==prefix)]
            self.assertEqual(x["exact"].Rosters.sum(),len(exact))
        self.assertNotIn("core",a.choose_next(self.r,("WR",)*4)["used"].lower())
        self.assertEqual(set(a.choose_next(self.r,("WR",)*4,premium=True)["context"].Next),set(a.GROUPS))
    def test_goal_filter(self):
        goal=(6,8,3,3);p=("WR","WR")
        v=a.choose_next(self.r,p,goal=goal)
        ctx=a.goal_subset(a.context_sets(self.r,p)[v["used"]],goal)
        self.assertEqual(v["context"].Rosters.sum(),len(ctx))
    def test_openings(self):
        for n in (1,3,5,10):
            t=a.opening_table(self.r,n)
            self.assertEqual(t.Rosters.sum(),466)
            self.assertTrue(t.Opening.map(lambda p:len(p.split(" → "))==n).all())
    def test_rounds(self):
        t=a.round_table(self.r)
        self.assertEqual(len(t),80)
        self.assertTrue(t.groupby("Round").Rosters.sum().eq(466).all())
        self.assertTrue(t.groupby("Round").Advanced.sum().eq(76).all())
    def test_player_filter(self):
        p=self.d["picks"];key=p.player_key.iloc[0]
        include=a.roster_filter(self.r,p,required=[key]);exclude=a.roster_filter(self.r,p,excluded=[key])
        self.assertEqual(len(include)+len(exclude),466)
        self.assertEqual(include.top2_outcome.sum()+exclude.top2_outcome.sum(),76)
        self.assertEqual(len(a.roster_filter(self.r,p,required=[key],excluded=[key])),0)
    def test_premium_timing(self):
        prefix=("WR",)*4;_,sub=a.goal_context(self.r,prefix,"Finish top 2",5,premium=True)
        t=a.future_premium_table(sub,prefix)
        self.assertEqual(t.Round.tolist(),list(range(5,21)))
        self.assertEqual(t["QB picks"].sum(),sum(path[4:].count("QB") for path in sub.path))
    def test_points(self):
        t=a.total_scores(self.results,self.d["drafts"])
        self.assertFalse(t.duplicated(["draft_id","finish"]).any())
        self.assertTrue(t.loc[t.finish.eq(3),"slot"].isna().any())
        self.assertTrue(a.best_rosters(self.r).total_points.notna().all())
        w=a.weekly_scoring(self.results,self.d["weeks"])
        self.assertTrue(w.finish.isin([1,2]).all())
        self.assertTrue(a.weekly_summary(w).N.gt(0).all())
    def test_value(self):
        candidates=pd.DataFrame({"Player":["A","B","C"],"Position":["RB","WR","TE"],"Rank":[4,15,16]})
        prefix=("WR",)
        x=a.value_candidates(candidates,prefix,6,a.choose_next(a.at_slot(self.r,6),prefix),a.choose_next(self.r,prefix))
        self.assertEqual(x.iloc[0].Player,"A")
        self.assertEqual(x.iloc[0]["Pick minus rank"],15)
    def test_no_data(self):
        empty=self.r.iloc[:0];x=a.choose_next(empty,("QB",)*3)
        self.assertFalse(x["context"]["League rate"].notna().any())
        self.assertTrue(a.goal_table(empty).empty)
if __name__=="__main__":unittest.main()
