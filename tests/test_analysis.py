import unittest
import pandas as pd
from src import analysis as a

class DraftAssistantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=a.load_archive()
        cls.prior=a.base_rate(cls.r)
        cls.slot=a.at_slot(cls.r,7)
    def test_population(self):
        self.assertEqual(len(self.r),466)
        self.assertEqual(int(self.r.top2_outcome.notna().sum()),462)
        self.assertEqual(int(self.r.top2_outcome.sum()),76)
        self.assertTrue((self.r.Core+self.r.QB+self.r.TE==20).all())
    def test_snake(self):
        self.assertEqual([a.overall_pick(7,i) for i in range(1,5)],[7,18,31,42])
        self.assertEqual((a.overall_pick(1,20),a.overall_pick(12,20)),(240,229))
    def test_grouping(self):
        self.assertEqual(a.group_path(("WR","RB","QB","TE")),("Core","Core","QB","TE"))
        self.assertEqual(a.goal_tuple(("WR","RB","QB","TE")),(2,1,1))
    def test_goals(self):
        goals=a.goal_table(self.slot,"Finish top 2",self.prior)
        self.assertEqual(int(goals.Resolved.sum()),int(self.slot.top2_outcome.notna().sum()))
        self.assertEqual(int(goals.Successes.sum()),int(self.slot.top2_outcome.sum()))
        self.assertEqual((goals.iloc[0].Core,goals.iloc[0].QB,goals.iloc[0].TE),(14,3,3))
        self.assertTrue((goals.Core+goals.QB+goals.TE==20).all())
    def test_first_round_context(self):
        out=a.choose_next(self.slot,(),"Finish top 2",self.prior)
        self.assertEqual(int(out["context"].Resolved.sum()),int(self.slot.top2_outcome.notna().sum()))
        self.assertEqual(out["used"],"All rosters (Round 1)")
    def test_four_wr_opening(self):
        p=("WR",)*4
        exact=self.slot.loc[self.slot.path.map(lambda v:v[:4]==p)]
        out=a.choose_next(self.slot,p,"Finish top 2",self.prior)
        self.assertEqual(int(out["exact"].Rosters.sum()),len(exact))
        context=a.context_sets(self.slot,p)[out["used"]]
        self.assertEqual(int(out["context"].Resolved.sum()),int(context.top2_outcome.notna().sum()))
        core=a.choose_next(self.slot,p,"Finish top 2",self.prior,premium=True)
        self.assertEqual(set(core["context"].Next),set(a.GROUPS))
        self.assertEqual(a.overall_pick(7,5),55)
    def test_feasibility(self):
        self.assertTrue(a.goal_feasible(("WR",)*4,(14,3,3)))
        self.assertFalse(a.goal_feasible(("WR",)*13,(14,3,3))) # still need 2 RBs
        self.assertFalse(a.candidate_feasible(("WR",)*12,"WR",(14,3,3)))
        self.assertFalse(a.candidate_feasible(("WR",)*4+("QB",)*3,"QB",(14,3,3)))
        self.assertFalse(a.lineup_feasible(("WR",)*19))
    def test_target_filter(self):
        p=("WR","WR")
        goal=(14,3,3)
        v=a.choose_next(self.r,p,"Finish top 2",self.prior,goal=goal)
        sub=a.goal_subset(a.context_sets(self.r,p)[v["used"]],goal)
        self.assertEqual(int(v["context"].Rosters.sum()),len(sub))
    def test_no_observations(self):
        empty=self.r.iloc[:0]
        res=a.choose_next(empty,("QB","QB","QB"),"Finish top 2",self.prior)
        self.assertFalse(res["context"]["Success rate"].notna().any())
        self.assertFalse(res["context"]["Evidence score"].notna().any())
        self.assertTrue(a.goal_table(empty,"Finish top 2",self.prior).empty)
    def test_goal_timing(self):
        p=("WR",)*4
        label,context=a.goal_context(self.r,p,"Finish top 2",5)
        t=a.future_premium_table(context,p,"Finish top 2",self.prior)
        self.assertEqual(t.Round.tolist(),list(range(5,21)))
        self.assertTrue(t["QB share"].between(0,1).all())
        self.assertEqual(int(t["QB picks"].sum()),sum(path[4:].count("QB") for path in context.path))
    def test_premium_milestones(self):
        prefix=("WR",)*4
        _,ctx=a.goal_context(self.r,prefix,"Finish top 2",5)
        goals=a.premium_milestones(ctx,prefix,"Finish top 2",self.prior,goal=(14,3,3))
        self.assertFalse(goals.empty)
        self.assertTrue(goals.Round.between(5,20).all())
        self.assertTrue(goals.Resolved.le(len(ctx)).all())
        self.assertLessEqual(set(goals.Premium),{"QB1","QB2","QB3","TE1","TE2","TE3"})
    def test_complete(self):
        p=tuple(self.r.iloc[0].path)
        self.assertTrue(a.choose_next(self.r,p,"Finish top 2",self.prior)["context"].empty)
    def test_unknown_excluded(self):
        test=pd.DataFrame({"top2_outcome":[1,0,float("nan")]})
        x=a.statistics(test,"Finish top 2",.2)
        self.assertEqual((x["Resolved"],x["Pending"],x["Successes"],x["Success rate"]),(2,1,1,.5))
if __name__=="__main__":unittest.main()
