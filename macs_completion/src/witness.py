"""Separate witness validation, path-wise replay with explicit lot ledgers.
Imports schema only, no graph or reference transition functions.
"""
from fractions import Fraction as F
from itertools import permutations
from schema import model_check,manifest_check,targets,DataError

class Invalid(Exception):pass
def demand(ok,why):
    if not ok:raise Invalid(why)
def verify(m,result,rho=F(1),eps=F(1,8),strict=False):
    try:
        model_check(m);targets(rho,eps)
        demand(result['status']=='FEASIBLE','not a feasible witness')
        z=result['manifest'];demand(manifest_check(m,z),'manifest budgets')
        p=result['policy'];demand(isinstance(p,dict) and set(p)==set(m['nodes']),'missing or extra information-node actions')
        rec={r['id']:r for r in m['recipes']};n=len(m['commodities'])
        # List original paths, not selected transitions. Common information nodes
        # index the same single submitted action, so no clairvoyant choices.
        parents={m['root']:None};leaves=[]
        for k,q in m['nodes'].items():
            for ch in q['children']:parents[ch]=k
            if not q['children']:leaves.append(k)
        verified={};diagnostics={}
        for leaf in leaves:
            path=[];k=leaf
            while k is not None:path.append(k);k=parents[k]
            path.reverse()
            lots=[{'L':l,'E':e} for l,e in zip(m['initial_local'],m['initial_external'])]
            assets=dict(m['assets']);workers=set(m['workers']);pending=[];consumed=0;external=0
            added=[{'L':0,'E':0} for _ in range(n)]
            withdrawn=[{'L':0,'E':0} for _ in range(n)]
            spilled=[{'L':0,'E':0} for _ in range(n)]
            service_by=[0]*n;external_by=[0]*n
            def balance():
                return [a['L']+a['E'] for a in lots]
            def floors(f):
                demand(all(x>=v for x,v in zip(balance(),m[f])),f+' stock floor')
            def add(vector,tag):
                for i,v in enumerate(vector):
                    before=lots[i]['L']+lots[i]['E'];lots[i][tag]+=v;added[i][tag]+=v
                    overflow=max(0,before+v-m['capacity'][i])
                    demand(not strict or overflow==0,'pre-disposal storage')
                    for s in ('E','L'):
                        q=min(lots[i][s],overflow);lots[i][s]-=q;overflow-=q;spilled[i][s]+=q
                    demand(overflow==0,'spill accounting')
            def take(vector,service=False):
                nonlocal consumed,external
                used_external=0
                for i,required in enumerate(vector):
                    rest=required
                    for tag in ('L','E'):
                        q=min(rest,lots[i][tag]);lots[i][tag]-=q;rest-=q;withdrawn[i][tag]+=q
                        if tag=='E':
                            used_external+=q
                            if service:external+=q*m['weights'][i];external_by[i]+=q
                    demand(rest==0,'stock deficit')
                    if service:consumed+=required*m['weights'][i];service_by[i]+=required
                return used_external>0
            delivered=set()
            for key in path:
                q=m['nodes'][key];t=q['t'];floors('floor')
                for j,count in zip(m['catalogue'],z):
                    if count and j['arrival']==t and j['id'] not in q['blocked_cargo']:
                        demand(t<=m['cutoff'] and j['id'] not in delivered,'late or duplicate cargo')
                        delivered.add(j['id']);add([v*count for v in j['stock']],'E')
                        for a,v in j['assets'].items():assets[a]+=v*count
                for a,v in q.get('asset_loss',{}).items():assets[a]=max(0,assets[a]-v)
                workers-=set(q['workers_lost']);take(q['loss']);add(q['supply'],'L')
                bad=set(q['disabled'])
                for a in assets:
                    if sum(rec[j]['assets'].get(a,0) for j,_,_ in pending)>assets[a]:bad.add(a)
                carry=[]
                for j,finish,tag in pending:
                    r=rec[j]
                    if any(a in bad or assets[a]<v for a,v in r['assets'].items()):continue
                    if finish==t:
                        if r['qa'] and j not in q['qa_fail']:
                            add(r['output'],tag)
                            for a,v in r['install'].items():assets[a]+=v
                    else:
                        demand(finish>t,'overdue job');carry.append((j,finish,tag))
                pending=carry;floors('floor')
                for group in sorted(q['demand']):take(q['demand'][group],True);floors('floor')
                starts=p[key]
                demand(isinstance(starts,list) and all(j in rec for j in starts) and len(set(starts))==len(starts),'unknown/duplicate starts')
                # Order is part of the narrowed reference semantics.
                demand(starts==[r['id'] for r in m['recipes'] if r['id'] in starts],'noncanonical start order')
                active=[j for j,_,_ in pending]+starts
                for a in assets:
                    demand(sum(rec[j]['assets'].get(a,0) for j in active)<=(0 if a in q['disabled'] else assets[a]),'asset occupancy')
                skills=[skill for j in active for skill in rec[j]['skills']]
                demand(len(skills)<=len(workers) and any(all(s in m['workers'][w] for s,w in zip(skills,perm)) for perm in permutations(sorted(workers),len(skills))),'unqualified or overlapping labour')
                for j in starts:
                    r=rec[j];finish=t+r['duration'];demand(finish<m['horizon'],'job beyond horizon')
                    tag='E' if take(r['input']) else 'L';floors('floor');pending.append((j,finish,tag))
                demand(all(0<=x<=c for x,c in zip(balance(),m['capacity'])),'stock bounds')
            floors('terminal');demand(all(assets[k]>=v for k,v in m.get('terminal_assets',{}).items()),'productive terminal floor')
            d=[]
            for i,obligation in enumerate(m['replacement']):
                surplus=balance()[i]-m['terminal'][i];credit=min(obligation,lots[i]['L'],surplus);d.append(credit);lots[i]['L']-=credit;withdrawn[i]['L']+=credit
            floors('terminal');r=min(F(a,b) for a,b in zip(d,m['replacement']) if b)
            demand(consumed>0,'undefined EDI');e=F(external,consumed)
            demand(r>=rho and e<=eps,'joint terminal targets')
            margin=min(F(x-b,max(1,c)) for x,b,c in zip(balance(),m['terminal'],m['capacity']))
            verified[leaf]={'rici':str(r),'edi':str(e),'replacement':d,'reserve':str(margin)}
            for i in range(n):
                for tag,initial in [('L',m['initial_local'][i]),('E',m['initial_external'][i])]:
                    demand(initial+added[i][tag]-withdrawn[i][tag]-spilled[i][tag]==lots[i][tag],'tagged inventory balance')
            ratios={c:(str(F(e,t)) if t else None) for c,e,t in zip(m['commodities'],external_by,service_by)}
            diagnostics[leaf]={'commodity_service_EDI':ratios,'max_positive_denominator_commodity_EDI':str(max(F(v) for v in ratios.values() if v is not None)),'tagged_inventory_balance':True,'addition':added,'withdrawal':withdrawn,'spill':spilled,'final_lots':lots}
        demand(verified==result['leaves'],'leaf metric or replacement assertion mismatch')
        demand(str(min(F(r['reserve']) for r in verified.values()))==result['reserve'],'reserve assertion mismatch')
        demand(result['mass']==sum(q*j['mass'] for q,j in zip(z,m['catalogue'])) and result['cost']==sum(q*j['cost'] for q,j in zip(z,m['catalogue'])),'objective assertion mismatch')
        return {'verified':True,'paths':len(leaves),'nodes':len(p),'leaves':verified,'diagnostics':diagnostics}
    except (Invalid,DataError,KeyError,TypeError,ValueError,IndexError) as e:return {'verified':False,'reason':str(e)}
