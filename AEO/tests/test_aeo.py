import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from aeo_cert import *
from checker import truth,exhaustive
from benchmarks import generate

class TestAEO(unittest.TestCase):
    def test_all_masks_and_cuts(self):
        for family in ("cover","vertex","complement","causal","threshold"):
            c=generate(family,7,123)
            for m in range(1<<c.n):
                v=truth(c,m)
                self.assertEqual(c.values(m)[c.root],v)
                for k in (1,4,8):
                    b=certs(c,m,k)
                    self.assertEqual(bool(b),not v)
                    self.assertLessEqual(len(b),k)
                    for x in b:
                        self.assertTrue(check_cut(c,x,m))
                        for z in range(1<<c.n):
                            if truth(c,z):self.assertTrue(z&x)
    def test_exact_optima(self):
        for family in ("cover","vertex","complement","causal","threshold"):
            c=generate(family,8,124)
            ref=exhaustive(c)[0]
            for method in ("downset","grow","single","batch","direct"):
                r=direct(c,10) if method=="direct" else search(c,method,10,10000)
                self.assertEqual(r["status"],"optimal",(family,method,r))
                self.assertEqual(r["objective"],ref)
    def test_infeasible_constant(self):
        c=Circuit(1,[("var",0),("false",None)],1,[1])
        self.assertEqual(search(c,"batch")["status"],"infeasible")
        self.assertEqual(direct(c)["status"],"infeasible")
    def test_true_constant(self):
        c=Circuit(1,[("var",0),("true",None)],1,[1])
        self.assertEqual(search(c,"batch")["objective"],0)
    def test_invalid_cut(self):
        c=Circuit(2,[("var",0),("var",1),("or",[0,1])],2,[1,1])
        self.assertFalse(check_cut(c,1,0))
        self.assertTrue(check_cut(c,3,0))
    def test_limit(self):
        c=generate("cover",8,5)
        self.assertEqual(search(c,"batch",max_calls=0)["status"],"limit")
    def test_invalid_gate(self):
        with self.assertRaises(ValueError):Circuit(1,[("var",0),("and",[1])],1,[1])
    def test_shared_action_counterexample(self):
        # Each terminal branch has a feasible option but no single action can meet both if
        # required opposing choices are represented by a false child.
        c=Circuit(1,[("var",0),("false",None),("and",[0,1]),("and",[1,0]),("or",[2,3])],4,[1])
        self.assertFalse(truth(c,1))
if __name__=="__main__":unittest.main()
