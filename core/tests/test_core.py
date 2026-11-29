import json, unittest
from tdsi.core import *
from tdsi.experiment import make_case, exact_hidden

class TestCore(unittest.TestCase):
    def test_prior_and_update(self):
        self.assertAlmostEqual(beta_lower(0,0),.05,places=10)
        self.assertAlmostEqual(beta_lower(8,0),.05**(1/9),places=10)
        self.assertLess(beta_lower(8,1),beta_lower(8,0))
    def test_budget(self):
        m=Meter(2);m.charge('x',2)
        with self.assertRaises(Exhausted): m.charge('y')
        self.assertEqual(m.used,2)
    def test_learning_and_reuse(self):
        a=Agent('D');w=World();p,h=make_case(('step','double'),1)
        sol,m=a.solve(p,w,1800);self.assertTrue(exact_hidden(a,sol,h,w)[0]);self.assertEqual(len(a.nodes),1)
        sol2,m2=a.solve(p,w,1800);self.assertTrue(exact_hidden(a,sol2,h,w)[0]);self.assertTrue(any(s not in PRIMS for s in sol2))
    def test_dependency_revocation(self):
        a=Agent('D');w=World();p,h=make_case(('step','double'),3);a.solve(p,w,1800)
        p2,h2=make_case(('step','double','square'),4);a.solve(p2,w,1800)
        self.assertTrue(any(n.deps for n in a.nodes.values()))
        w.drift=True; a.prepare(w,Meter(10000))
        self.assertTrue(any(e['action']=='revoke' for e in a.events));self.assertTrue(all(n.status=='LAU' for n in a.nodes.values() if 'step' in n.primitive_versions))
    def test_snapshot(self):
        a=Agent('D');p,h=make_case(('step','double'),3);a.solve(p,World(),1800)
        b=Agent.restore(json.loads(json.dumps(a.snapshot())));self.assertEqual(a.snapshot(),b.snapshot())
    def test_splits(self):
        p,h=make_case(('square','step'),42);a,b,c=({x for x,y in z} for z in (p.train,p.validation,h))
        self.assertFalse((a&b)|(a&c)|(b&c));self.assertEqual(len(a|b|c),97)
    def test_A_no_library(self):
        a=Agent('A');p,h=make_case(('step','double'),3);sol,m=a.solve(p,World(),1800);self.assertTrue(exact_hidden(a,sol,h,World())[0]);self.assertFalse(a.nodes)
    def test_no_duplicate_evidence(self):
        a=Agent('D');p,h=make_case(('step','double'),3);a.solve(p,World(),1800);n=next(iter(a.nodes.values()));a.audit(n,World(),Meter(10000));self.assertEqual(len(n.evidence),8)

    def test_budget_interrupt_then_resume(self):
        a=Agent('D');w=World();p,h=make_case(('step','double'),3);a.solve(p,w,1800)
        w.drift=True
        a.solve(p,w,1)
        symbols=a.prepare(w,Meter(10000))
        self.assertEqual(a.epoch,1)
        self.assertFalse(any(n in symbols for n in a.nodes if 'step' in a.nodes[n].primitive_versions and a.nodes[n].status=='LAU'))
    def test_exhausted_reset_is_retried(self):
        a=Agent('C');w=World()
        for p in (('step','double'),('square','step')): a.solve(make_case(p,4)[0],w,1800)
        w.drift=True; a.solve(make_case(('step','double'),5)[0],w,1)
        self.assertEqual(a.epoch,0)
        a.prepare(w,Meter(10000));self.assertEqual(a.epoch,1)

if __name__=='__main__':unittest.main()
