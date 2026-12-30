import unittest
from cargo import check_cargo

def node(k='r',p=None,t=0,d=0,o='same',a=0):
    return dict(id=k,parent=p,time=t,delivery={'A':d},observation=o,action=a)
class CargoTests(unittest.TestCase):
    def run_case(self,nodes,z=2,limits=None):
        return check_cargo({'A':dict(mass=2,volume=3,cost=4)},{'A':z},limits or dict(mass=4,volume=6,cost=8),1,nodes)
    def test_boundary(self): self.run_case([node(d=2)])
    def test_branch(self): self.run_case([node(),node('a','r',1,2,'a'),node('b','r',1,2,'b')])
    def test_limits(self):
        for r in ('mass','volume','cost'):
            limits=dict(mass=4,volume=6,cost=8); limits[r]-=1
            with self.assertRaisesRegex(ValueError,r): self.run_case([node()],limits=limits)
    def test_cutoff(self):
        with self.assertRaisesRegex(ValueError,'cutoff'): self.run_case([node(),node('a','r',2,1)])
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,'duplicate'): self.run_case([node(d=1),node('a','r',1,2)])
    def test_causal(self):
        with self.assertRaisesRegex(ValueError,'nonanticipativity'): self.run_case([node(),node('a','r',1,a=1),node('b','r',1,a=2)])
    def test_revealed(self): self.run_case([node(),node('a','r',1,o='a',a=1),node('b','r',1,o='b',a=2)])
    def test_fractional(self):
        with self.assertRaisesRegex(ValueError,'integer'): self.run_case([node()],z=1.5)
