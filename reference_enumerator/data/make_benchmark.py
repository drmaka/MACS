"""Construct explicitly synthetic 5-day benchmark. No engineering calibration."""
import json
from pathlib import Path
C=['oxygen','water','energy','ore','replacement']
def v(*x):return list(x)
def node(t,children,lossctrl=False,workers_lost=None,blocked=None,local_water=1):
    return {'t':t,'children':children,'supply':v(1,local_water,3,1,0),'loss':v(0,0,0,0,0),
            'asset_loss':{'controller':1} if lossctrl else {},'disabled':[],
            'workers_lost': workers_lost or [],'qa_fail':[],'blocked_cargo':blocked or [],
            'demand':{'incumbent_A':v(1,1,1,0,0),'incumbent_B':v(1,0,0,0,0)}}
def model():
    nodes={'n0':node(0,['n1']),'n1':node(1,['n2','f2'])}
    for prefix in ('n','f'):
        for t in range(2,5):
            nodes[f'{prefix}{t}']=node(t,[f'{prefix}{t+1}'] if t<4 else [],prefix=='f' and t==2)
    return {'title':'Synthetic 5-day benchmark, not Mars engineering data','commodities':C,
        'units':['toy oxygen unit','toy water unit','toy energy unit','toy ore unit','toy qualified part'],
        'initial_local':v(2,1,2,1,0),'initial_external':v(0,0,0,0,0),
        'capacity':v(9,6,9,8,4),'floor':v(0,0,0,0,0),'terminal':v(1,1,1,0,0),'weights':v(1,1,1,1,1),
        'assets':{'controller':1,'fabricator':0,'tool':0},
        'workers':{'operator':['operate','repair'],'maker':['fabricate','repair']},
        'recipes':[
          {'id':'oxygen-production','input':v(0,0,1,0,0),'output':v(2,0,0,0,0),'duration':1,'assets':{'controller':1},'skills':['operate'],'qa':True,'install':{}},
          {'id':'qualified-fabrication','input':v(0,0,1,1,0),'output':v(0,0,0,0,1),'duration':1,'assets':{'fabricator':1,'tool':1},'skills':['fabricate'],'qa':True,'install':{}},
          {'id':'controller-repair','input':v(0,0,1,0,1),'output':v(0,0,0,0,0),'duration':1,'assets':{'tool':1},'skills':['repair'],'qa':True,'install':{'controller':1}}
        ],
        'catalogue':[
          {'id':'oxygen-stock','mass':2,'volume':2,'cost':2,'max':1,'arrival':0,'stock':v(3,0,0,0,0),'assets':{}},
          {'id':'water-stock','mass':1,'volume':1,'cost':1,'max':1,'arrival':0,'stock':v(0,3,0,0,0),'assets':{}},
          {'id':'tool','mass':2,'volume':1,'cost':2,'max':1,'arrival':0,'stock':v(0,0,0,0,0),'assets':{'tool':1}},
          {'id':'fabricator','mass':3,'volume':3,'cost':4,'max':1,'arrival':0,'stock':v(0,0,0,0,0),'assets':{'fabricator':1}},
          {'id':'imported-spare','mass':1,'volume':1,'cost':1,'max':1,'arrival':0,'stock':v(0,0,0,0,1),'assets':{}},
          {'id':'backup-controller','mass':4,'volume':2,'cost':4,'max':1,'arrival':0,'stock':v(0,0,0,0,0),'assets':{'controller':1}}
        ],
        'nodes':nodes,'root':'n0','horizon':5,'replacement':v(0,0,0,0,1),'cutoff':0,'budgets':{'mass':10,'volume':10,'cost':12},
        'provenance':'All quantities, costs, failure branches, skills and weights are synthetic integer test design, not calibrated Mars values.'}
if __name__=='__main__':Path(__file__).with_name('benchmark.json').write_text(json.dumps(model(),indent=2)+'\n')
