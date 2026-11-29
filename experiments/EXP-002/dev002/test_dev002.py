import itertools
import json
import unittest

from engine import ARMS, Meter, apply, solve, Limit
from world import oracle, OPS, N, fixture, cases, DEPTH

class DevelopmentChecks(unittest.TestCase):
    def test_backends_agree(self):
        for drift in False,True:
            for word in itertools.product(OPS,repeat=3):
                self.assertEqual(tuple(apply(word,x,drift,Meter(4,4)) for x in range(N)),oracle(word,drift))
        self.assertNotEqual(oracle((0,1)),oracle((1,0)))

    def test_disjoint_and_constructively_solvable(self):
        for seed in range(1100,1110):
            catalog = fixture(seed)
            rows = [r for rows in catalog.values() for r in rows]
            self.assertEqual(len(rows),len({tuple(r["truth"]) for r in rows}))
            self.assertEqual(len(catalog["transfer"]),20)
            for row in rows:
                self.assertLessEqual(len(row["witness"]),DEPTH)
                self.assertEqual(oracle(row["witness"]),row["truth"])
            self.assertEqual(catalog,fixture(seed))

    def test_atomic_stop_and_serialized_boundary_restore(self):
        target = tuple(enumerate(oracle((0,1))))
        first,_,_,_,_ = solve([],target,False,Meter(2600,2600),"C-E",True,0)
        self.assertTrue(first)
        meter = Meter(4,2600)
        stopped,answer,status,_,delta = solve(first,target,True,meter,"C-E",True,51)
        self.assertIs(stopped,first)
        self.assertIsNone(answer)
        self.assertEqual(status,"cumulative")
        self.assertEqual(meter.used,sum(delta.values()))
        restored = json.loads(json.dumps(first))
        a = solve(first,target,False,Meter(2600,2600),"C-E",True,1)
        b = solve(restored,target,False,Meter(2600,2600),"C-E",True,1)
        self.assertEqual(json.dumps(a),json.dumps(b))

    def test_retrieval_cannot_restore_rejected_node(self):
        anchors = tuple(enumerate(oracle((0,1))))
        node = dict(id=0,word=(0,1),anchors=anchors,parents=[],version=0,epoch=0,active=True)
        for arm in ("C-R","T-R"):
            state,_,_,trace,_ = solve([node],anchors,True,Meter(2600,2600),arm,False,51)
            self.assertIn(0,trace["withdrawn"])
            self.assertEqual(trace["eligible"],0)

    def test_depth_bound_and_ledger(self):
        target = tuple(enumerate(oracle((0,1))))
        for arm in ARMS:
            m = Meter(3000,2600)
            _,answer,_,_,delta=solve([],target,False,m,arm,True,0)
            if answer:
                self.assertLessEqual(len(answer),DEPTH)
            self.assertEqual(m.used,sum(delta.values()))

    def test_charge_rejects_before_mutation(self):
        m = Meter(5,3)
        m.charge("x",2)
        with self.assertRaises(Limit):
            m.charge("x",2)
        self.assertEqual(m.count["x"],2)
