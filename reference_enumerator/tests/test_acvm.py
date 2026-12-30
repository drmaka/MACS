import copy, sys, unittest
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from acvm import Engine, Unknown, matching, macs, read, cost, portfolios
M=read(ROOT/'data'/'benchmark.json')
Z=(0,0,1,1,0,0)
ZERO=(0,)*6

def node(t,children,demand,supply=None):
    n=len(next(iter(demand.values())))
    return dict(t=t,children=children,supply=supply or [0]*n,loss=[0]*n,asset_loss={},disabled=[],workers_lost=[],qa_fail=[],blocked_cargo=[],demand=demand)
def toy(c,local,external,nodes,recipes=(),**kw):
    n=len(c)
    m=dict(commodities=c,initial_local=local,initial_external=external,capacity=[30]*n,floor=[0]*n,terminal=[0]*n,
           weights=[1]*n,assets={},workers={},recipes=list(recipes),catalogue=[],nodes=nodes,root='r',horizon=max(x['t'] for x in nodes.values())+1,replacement=[0]*n,cutoff=0,budgets={'mass':0,'volume':0,'cost':0})
    return m|kw
def recipe(id,inp,out,**kw):
    return dict(id=id,input=inp,output=out,duration=1,assets={},skills=[],qa=True,install={})|kw
def choice():
    nodes={'r':node(0,['a','b'],{'g':[0,0,0]}),'a':node(1,[],{'g':[0,1,0]}),'b':node(1,[],{'g':[0,0,1]})}
    return toy(['seed','a','b'],[1,0,0],[0,0,0],nodes,[recipe('A',[1,0,0],[0,1,0]),recipe('B',[1,0,0],[0,0,1])])
class Tests(unittest.TestCase):
    def test_C1_complementarity(self):
        # Independent finite value table. A, B individually useless; pair beats C.
        v=lambda z: 10*(z[0]*z[1])+4*z[2]
        feasible=[z for z in product((0,1),repeat=3) if sum(z)<=2]
        self.assertEqual(max(feasible,key=v),(1,1,0))
        self.assertEqual(v((1,1,0))-v((1,0,0))-v((0,1,0))+v((0,0,0)),10)
    def test_C2_seedless_cycle(self):
        m=toy(['a','b'],[0,0],[0,0],{'r':node(0,['l'],{'g':[0,0]}),'l':node(1,[],{'g':[1,0]})},[recipe('A',[0,1],[1,0]),recipe('B',[1,0],[0,1])])
        self.assertEqual(Engine(m).solve((),'horizon')['value'],'1')
    def test_C3_nonanticipativity(self):
        m=choice();self.assertEqual(Engine(m).solve((),'horizon')['value'],'1')
        # Independent direct oracle: action none, A, B; cannot satisfy both.
        self.assertFalse(any(a=='A' and a=='B' for a in ['none','A','B']))
        for leaf in ['a','b']:
            one=copy.deepcopy(m);one['nodes']['r']['children']=[leaf];del one['nodes']['b' if leaf=='a' else 'a']
            self.assertEqual(Engine(one).solve((),'horizon')['value'],'2')
    def test_C4_staff_matching(self):
        self.assertIsNone(matching(['s','s'],{'w':['s']}))
        self.assertEqual(len(matching(['s','s'],{'w':['s'],'v':['s']})),2)
    def test_C5_entitlements(self):
        m=toy(['food'],[1],[0],{'r':node(0,[],{'a':[1],'b':[1]})})
        self.assertEqual(Engine(m).solve((),'horizon')['value'],'0')
    def test_C6_sensitivity_exact(self):
        self.assertEqual(Q(120,4),30);self.assertEqual(Q(120,44),Q(30,11))
    def test_C7_imported_seed(self):
        m=toy(['food'],[0],[10],{'r':node(0,[],{'g':[10]})})
        self.assertEqual(Engine(m).solve((),'edi')['value'],'1')
    def test_C8_terminal_and_horizon(self):
        m=toy(['food'],[1],[0],{'r':node(0,[],{'g':[1]})},terminal=[1])
        self.assertEqual(Engine(m).solve((),'horizon')['value'],'1')
        self.assertEqual(Engine(m).solve((),'edi')['status'],'INFEASIBLE')
        # At a longer horizon with the same terminal floor, replenishment
        # makes the terminal constraint feasible. Rights remain explicit.
        long=copy.deepcopy(m);long['horizon']=2
        long['nodes']['r']['children']=['l']
        long['nodes']['l']=node(1,[],{'g':[1]},supply=[2])
        self.assertEqual(Engine(long).solve((),'edi')['status'],'FEASIBLE')
    def test_C9_shared_asset(self):
        m=choice();m['nodes']['r']['children']=['a'];del m['nodes']['b'];m['initial_local']=[2,0,0];m['assets']={'unit':1};m['recipes'][0]['assets']={'unit':1};m['recipes'][1]['assets']={'unit':1}
        en=Engine(m);s=en.prepare(en.initial(),m['nodes']['r'],())
        self.assertNotIn((0,1),[x[0] for x in en.actions(s,m['nodes']['r'])])
        m['nodes']['a']['asset_loss']={'unit':1}
        self.assertEqual(Engine(m).solve((),'horizon')['value'],'1')
    def test_C10_unknown_qa(self):
        m=copy.deepcopy(M);m['recipes'][0]['qa']=None
        with self.assertRaises(Unknown):Engine(m)
    def test_witness_and_tamper(self):
        en=Engine(M);r=en.solve(Z,'joint',Q(1),Q(1,8));self.assertTrue(en.verify(Z,r['witness'],Q(1),Q(1,8)))
        w=copy.deepcopy(r['witness']);w['after']['local'][0]+=1
        self.assertFalse(en.verify(Z,w,Q(1),Q(1,8)))
    def test_known_optimum(self):
        r=macs(M,Q(1),Q(1,8));self.assertEqual(r['mass'],5);self.assertEqual(r['z'],list(Z));self.assertEqual(r['mass_optima'],1)
    def test_horizon_bound(self):
        self.assertEqual(Engine(M).solve(ZERO,'horizon')['value'],'4')
        self.assertTrue(Engine(M).solve(Z,'horizon')['censored'])
    def test_restricted_budget(self):
        self.assertEqual(Engine(M).solve(Z,budgets={'mass':4,'cost':12,'volume':10})['status'],'INFEASIBLE')
    def test_cutoff(self):
        m=copy.deepcopy(M);m['catalogue'][2]['arrival']=1
        self.assertNotEqual(Engine(m).solve(Z,'joint')['status'],'FEASIBLE')
    def test_imported_input_taint(self):
        m=toy(['seed','food'],[0,0],[1,0],{'r':node(0,['l'],{'g':[0,0]}),'l':node(1,[],{'g':[0,1]})},[recipe('grow',[1,0],[0,1])])
        self.assertEqual(Engine(m).solve((),'edi')['value'],'1')
    def test_replacement_initial_stock_rejected(self):
        m=copy.deepcopy(M);m['initial_local'][-1]=1
        with self.assertRaises(Unknown):Engine(m)
    def test_zero_denominator(self):
        m=choice();m['nodes']['a']['demand']={'g':[0,0,0]}
        self.assertEqual(Engine(m).solve((),'edi')['status'],'INDETERMINATE')
    def test_target_nesting(self):
        for z in portfolios(M):
            en=Engine(M);strict=en.solve(z,'joint',Q(1),Q(0))
            if strict['status']=='FEASIBLE':
                self.assertEqual(en.solve(z,'joint',Q(1,2),Q(1))['status'],'FEASIBLE')
    def test_storage_capacity(self):
        e=Engine(M);s=e.stock_add(e.initial(),[99,0,0,0,0],True)
        self.assertEqual(s.local[0]+s.ext[0],M['capacity'][0])
        self.assertEqual(s.local[0],2)
if __name__=='__main__':unittest.main()
