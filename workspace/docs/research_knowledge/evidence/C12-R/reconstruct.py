"""Separate saved-ledger reconstruction. Usage: python reconstruct.py ROOT REPO OUTPUT."""
import csv,json,struct,sys
from pathlib import Path
import numpy as np
from scipy.stats import t
root,repo,out=map(Path,sys.argv[1:])
def rows(p):return list(csv.DictReader(p.open()))
def check(a,b):np.testing.assert_allclose(a,b,atol=1e-12,rtol=0,equal_nan=True)
def reconstruct(f,ev,periods):
    live=dict(enumerate(f));gts=list(f);delta=np.zeros((240,6),int);birth=death=0
    for (i,parent,g),p in zip(ev,periods,strict=True):
        assert g in (2,5) and 0<=p<240
        if parent==65535:
            assert live.pop(i)==g;delta[p,g]-=1;death+=1
        else:
            assert i==len(gts) and parent in live;live[i]=g;gts.append(g);delta[p,g]+=1;birth+=1
        assert len(live)<=120
    c=np.bincount(f,minlength=6)+delta.cumsum(axis=0);assert (c>=0).all() and (c.sum(axis=1)<=120).all()
    return c,np.array(gts),birth,death
act=np.dtype([('t','<u2'),('id','<u2'),('before','<i2'),('after','<i2'),('hidden','i1'),('site','i1'),('obs','i1'),('patch','i1'),('got','u1'),('returns','u1'),('prior','<f8'),('belief','<f8')])
locked=rows(repo/'workspace/experiments/c12_learning_cost_recovery/DESIGN.csv');summary={};worldrows=[]
for s in 'AB':
    d=root/s;design=rows(d/'raw/design.csv');ref=rows(d/'audit/worlds.csv');ix={(r['condition'],int(r['seed'])):i for i,r in enumerate(ref)};cond=[r for r in locked if r['study']==s];expected={(r['condition'],z):(i,r) for i,r in enumerate(cond) for z in range(int(r['eval_first']),int(r['eval_last'])+1)};assert len(ix)==len(design)==len(expected) and set(ix)==set(expected)=={(r['condition'],int(r['seed'])) for r in design}
    curves=np.load(d/'audit/curves.npy',allow_pickle=False);assert curves.shape==(len(design),240,13);M={};total=dict(worlds=len(design),replays=0,actions=0,births=0,deaths=0,extinct=0);null={}
    for r in design:
        key=r['condition'],int(r['seed']);i,l=expected[key];j=ix[key];a=ref[j];assert all(a[k]==v for k,v in r.items());assert r['study']==s and r['phase']=='evaluation' and r['path']==f'{i}_{key[1]}' and r['regime']=='0' and r['fee_ticks']=='5' and r['reward_ticks']=='128' and r['mutation_S']=='0' and r['fixture']=='-1'
        for k in ('q','arm','overhead_ticks','mutation_L','replays'):assert float(r[k])==float(l[k])
        assert r['founders']==['frozen','learning','mixed','mixed'][int(l['arm'])]
        p=d/'raw'/r['path'];f=list((p/'founders.bin').read_bytes());assert sorted(f)==([2]*60 if r['founders']=='frozen' else [5]*60 if r['founders']=='learning' else [2]*30+[5]*30)
        e=list(struct.iter_unpack('<HHHB',(p/'events.bin').read_bytes()));periods=[x[0] for x in e];assert periods==sorted(periods);ev=[x[1:] for x in e];c,gt,birth,death=reconstruct(f,ev,periods);np.testing.assert_array_equal(c,curves[j,:,:6]);pop=c.sum(axis=1);n=pop.sum();assert n>0;O=c[:,5].sum()/28800;U=n/28800;F=O/U;rp=int(r['replays']);ps=np.zeros_like(c);pv=[]
        for k in range(rp):
            pe=list(struct.iter_unpack('<HHB',(p/f'passive{k}.bin').read_bytes()));assert len(pe)==len(ev) and all((x[1]==65535)==(y[1]==65535) for x,y in zip(pe,ev));pc,*_=reconstruct(f,pe,periods);np.testing.assert_array_equal(pc.sum(axis=1),pop);ps+=pc;pv.append(pc[:,5].sum()/28800);check(pv[-1],float(a[f'passive_{k}']))
        np.testing.assert_array_equal(ps,curves[j,:,7:13]);pm=np.mean(pv) if rp else np.nan;D=O-pm;G=D/U;ext=int(pop[-1]==0);ep=int(np.flatnonzero(pop==0)[0]) if ext else 240
        x=np.fromfile(p/'actions.bin',act);ag=gt[x['id']];att=x['patch']>=0;cor=att&(x['patch']==x['hidden']);acc={}
        for g in (2,5):
            m=ag==g;ac=int((m&att).sum());co=int((m&cor).sum());check([ac,co,m.sum()],[float(a[f'{k}_g{g}']) for k in ('attempts','correct','exposure')]);acc.update({f'attempt{g}':ac,f'correct{g}':co})
        z=dict(U=U,active=O,F=F,delta=D,G=G,passive_mean=pm,births=birth,deaths=death,extinction=ep,final_population=int(pop[-1]),actions=len(x));
        for k,v in z.items():check(v,float(a[k]))
        if s=='A' and r['condition'] in ('B1-null','B2-null'):
            seed=key[1];em=[v[:3] for v in e];mapping=(p/'mapping.bin').read_bytes()
            if seed in null:
                old,oe,om=null.pop(seed);assert oe==em and om==mapping
                for field in act.names:
                    if field in ('prior','belief'):check(old[field],x[field])
                    else:np.testing.assert_array_equal(old[field],x[field])
            else:null[seed]=(x,em,mapping)
        M[key]={**z,**acc,'extinct':ext};worldrows.append(dict(study=s,condition=key[0],seed=key[1],**M[key]));
        for k,v in [('replays',rp),('actions',len(x)),('births',birth),('deaths',death),('extinct',ext)]:total[k]+=v
    assert not null
    seeds=range(62000,62064) if s=='A' else range(62100,62164)
    def v(c,k):return np.array([M[c,z][k] for z in seeds])
    if s=='A':
        prim={'A-P1':v('B2-informative','U')-v('B1-informative','U'),'A-P2':v('B3-informative','G')-v('B3-null','G')};sec={'B3_informative_G':v('B3-informative','G'),'B3_null_G':v('B3-null','G'),'B4_minus_B3_informative_G':v('B4-informative','G')-v('B3-informative','G'),'B4_minus_B3_null_G':v('B4-null','G')-v('B3-null','G'),'B2_minus_B1_null_U':v('B2-null','U')-v('B1-null','U'),'B2_minus_B1_informative_extinction_risk':v('B2-informative','extinct')-v('B1-informative','extinct')}
    else:
        prim={'B-P1':v('learner-ticks16','U')-v('learner-ticks0','U'),'B-P2':v('mixed-ticks16','G')-v('mixed-ticks0','G')};sec={}
        for k in (0,2,4,8,10,12,16,32):sec[f'learner_minus_frozen_U_ticks{k}']=v(f'learner-ticks{k}','U')-v('frozen','U');sec[f'mixed_G_ticks{k}']=v(f'mixed-ticks{k}','G')
    results={};sr=rows(d/'analysis/primary_seed_contrasts.csv');assert [int(r['seed']) for r in sr]==list(seeds)
    for name,x in prim.items():check(x,[float(r[name]) for r in sr])
    for source,contrasts in [('primary',prim),('secondary_contrasts',sec)]:
        rr={r['contrast']:r for r in rows(d/f'analysis/{source}.csv')};assert set(rr)==set(contrasts)
        for name,x in contrasts.items():
            m=x.mean();sd=x.std(ddof=1);h=t.ppf(.975,63)*sd/8;z=rr[name];check([m,sd,m-h,m+h],[float(z[k]) for k in ('mean','sd','lo95','hi95')]);q=dict(mean=float(m),lo95=float(m-h),hi95=float(m+h))
            if source=='primary':
                h=t.ppf(.9875,63)*sd/8;check([m-h,m+h],[float(z[k]) for k in ('adjusted_lo','adjusted_hi')]);q.update(adjusted_lo=float(m-h),adjusted_hi=float(m+h),positive=int((x>0).sum()),negative=int((x<0).sum()))
            results[name]=q
    condition={}
    for r in cond:
        c=r['condition'];condition[c]=dict(U=float(v(c,'U').mean()),births=float(v(c,'births').mean()),deaths=float(v(c,'deaths').mean()),extinct=int(v(c,'extinct').sum()))
        for g in (2,5):
            a=v(c,f'attempt{g}').sum();condition[c][f'accuracy_g{g}']=float(v(c,f'correct{g}').sum()/a) if a else None
    summary[s]={**total,'primary_seed_contrasts':len(prim)*64,'secondary_contrasts':len(sec),'results':results,'conditions':condition,'null_parity_pairs':64 if s=='A' else 0};print(s,total,flush=True)
(out/'reconstruction.json').write_text(json.dumps(summary,indent=2)+'\n')
with (out/'reconstructed_worlds.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(worldrows[0]));w.writeheader();w.writerows(worldrows)
