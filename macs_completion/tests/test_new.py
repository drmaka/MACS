import copy, json,sys,unittest
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from graph_solver import Graph
from witness import verify
from schema import DataError,model_check
from fixtures import separate,clairvoyance,one_path,strict_capacity,long_case,cargo
class IndependentTests(unittest.TestCase):
    def test_joint_separate(self):
        m=separate()
        self.assertEqual(Graph(m,F(1),F(1)).solve([0])['status'],'FEASIBLE')
        self.assertEqual(Graph(m,F(0),F(0)).solve([0])['status'],'FEASIBLE')
        self.assertEqual(Graph(m,F(1),F(0)).solve([0])['status'],'INFEASIBLE')
        r=Graph(m,F(1),F(0)).solve([1]);self.assertTrue(verify(m,r,F(1),F(0))['verified'])
    def test_nonanticipativity(self):
        m=clairvoyance()
        self.assertEqual(Graph(m).solve([0])['status'],'INFEASIBLE')
        for k in ['a','b']:
            d=one_path(m,k);self.assertEqual(Graph(d).solve([0])['status'],'FEASIBLE')
        r=Graph(m).solve([1]);self.assertTrue(verify(m,r)['verified'])
    def test_strict_storage(self):
        m=strict_capacity();r=Graph(m).solve([1]);self.assertTrue(verify(m,r)['verified'])
        self.assertEqual(Graph(m,strict=True).solve([1])['status'],'INFEASIBLE')
        self.assertFalse(verify(m,r,strict=True)['verified'])
    def test_terminal_asset(self):
        m=separate();m['terminal_assets']={'machine':2}
        self.assertEqual(Graph(m,F(1),F(1)).solve([0])['status'],'INFEASIBLE')
        r=Graph(m).solve([1]);self.assertTrue(verify(m,r)['verified'])
    def test_missing_data(self):
        m=separate();m['recipes'][0]['qa']=None
        with self.assertRaises(DataError):Graph(m)
    def test_unknown_reference(self):
        m=separate();m['nodes']['l']['disabled']=['ghost']
        with self.assertRaises(DataError):Graph(m)
    def test_zero_denominator_path(self):
        m=clairvoyance();m['nodes']['a']['demand']['resident']=[0,0,0]
        with self.assertRaises(DataError):Graph(m)
    def test_tampered_missing_information_node(self):
        m=clairvoyance();r=Graph(m).solve([1]);del r['policy']['b'];self.assertFalse(verify(m,r)['verified'])
    def test_tampered_clairvoyant_choice(self):
        m=clairvoyance();r=Graph(m).solve([1]);r['manifest']=[0];r['mass']=r['cost']=0
        self.assertFalse(verify(m,r)['verified'])
    def test_tampered_leaf_metrics(self):
        m=separate();r=Graph(m).solve([1]);r['leaves']['l']['edi']='1/100'
        self.assertFalse(verify(m,r)['verified'])
    def test_tampered_duplicate_start(self):
        m=separate();r=Graph(m).solve([1]);r['policy']['r']=['food','part','part']
        self.assertFalse(verify(m,r)['verified'])
    def test_tampered_wrong_cost(self):
        m=separate();r=Graph(m).solve([1]);r['mass']=0
        self.assertFalse(verify(m,r)['verified'])
    def test_qa_fail(self):
        m=separate();m['nodes']['l']['qa_fail']=['part'];self.assertEqual(Graph(m).solve([1])['status'],'INFEASIBLE')
    def test_staff_capacity(self):
        m=separate();m['workers']={'w':['s']}
        for r in m['recipes']:r['skills']=['s']
        self.assertEqual(Graph(m).solve([1])['status'],'INFEASIBLE')
    def test_positive_worker_assignment(self):
        m=separate();m['workers']={'w':['s'],'v':['s']}
        for r in m['recipes']:r['skills']=['s']
        r=Graph(m).solve([1]);self.assertTrue(verify(m,r)['verified'])
    def test_cutoff(self):
        m=separate();m['catalogue'][0]['arrival']=1
        self.assertEqual(Graph(m).solve([1])['status'],'INFEASIBLE')
    def test_budget(self):
        m=separate();m['budgets']['cost']=1
        self.assertEqual(Graph(m).solve([1])['status'],'INFEASIBLE')
    def test_external_taint(self):
        m=separate();m['recipes'][1]['input']=[1,0];m['initial_external']=[2,0]
        # Imported material produces only external-dependent replacement.
        self.assertEqual(Graph(m).solve([1])['status'],'INFEASIBLE')
    def test_limit_unknown(self):
        self.assertEqual(Graph(separate()).solve([1],max_arcs=1)['status'],'UNKNOWN')
    def test_long_exact_short_fixture(self):
        m=long_case(30);r=Graph(m).solve([1]);self.assertTrue(verify(m,r)['verified'])
        self.assertEqual(r['leaves']['d29']['rici'],'1')
    def test_lexicographic_reserve_tie(self):
        m=separate();m['recipes'][1]['output']=[0,5]
        m['catalogue'].append(cargo('machine+food',2,2,{'machine':1},[2,0]))
        m['budgets']['mass']=2
        o=Graph(m,F(1),F(0)).optimize();self.assertEqual(o['mass_optima'],2)
        self.assertEqual(o['best']['manifest'],[0,1])
        self.assertEqual(o['best']['reserve'],'3/10')
        self.assertTrue(verify(m,o['best'],F(1),F(0))['verified'])
    def test_numerical_scale_unknown(self):
        m=separate();m['capacity']=[1009,1013]
        self.assertEqual(Graph(m).solve([1])['status'],'UNKNOWN')
    def test_seed_service(self):
        m=separate();r=Graph(m,F(1),F(1)).solve([0])
        self.assertEqual(r['leaves']['l']['edi'],'1')
        c=verify(m,r,F(1),F(1));self.assertTrue(c['verified']);self.assertEqual(c['diagnostics']['l']['max_positive_denominator_commodity_EDI'],'1')
if __name__=='__main__':unittest.main()
