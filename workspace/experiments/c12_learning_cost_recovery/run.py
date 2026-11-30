"""Exact locked design, historical C11 action/ledger audit. Evaluation withheld by default."""
import argparse,csv,subprocess,json,importlib.util
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('c11audit',HERE/'../c11_learning_confirmation/audit.py'); old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
def manifest(study,phase):
    out=[]
    for i,r in enumerate(x for x in csv.DictReader((HERE/'DESIGN.csv').open()) if x['study']==study):
        for seed in range(int(r[('eval' if phase=='evaluation' else 'smoke')+'_first']),int(r[('eval' if phase=='evaluation' else 'smoke')+'_last'])+1):
            arm=int(r['arm']);out.append(dict(study=study,phase=phase,condition=r['condition'],seed=seed,regime=0,q=float(r['q']),fee_ticks=5,reward_ticks=128,overhead_ticks=int(r['overhead_ticks']),founders=['frozen','learning','mixed','mixed'][arm],mutation_L=float(r['mutation_L']),mutation_S=0,replays=int(r['replays']),fixture=-1,path=f'{i}_{seed}',arm=arm))
    if phase=='fixtures':
        out=[]
        for i in range(4):
            seed=(61960 if study=='A' else 61964)+i
            out.append(dict(study=study,phase=phase,condition=f'fixture{i}',seed=seed,regime=0,q=.85,fee_ticks=5,reward_ticks=128,overhead_ticks=0 if study=='A' else 16,founders='mixed',mutation_L=0 if i==0 else .02,mutation_S=0,replays=8,fixture=i,path=f'{i}_{seed}',arm=3))
    return out

def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def audit(root,out,rows):
    out.mkdir();stats=[];curves=[];accounts=[]
    for r in rows:
        path=root/r['path'];assert set(x.name for x in path.iterdir())=={'founders.bin','mapping.bin','actions.bin','events.bin'}|{f'passive{i}.bin' for i in range(r['replays'])}
        for fn,d in [('actions.bin',old.ACTION),('events.bin',old.EVENT)]+[(f'passive{i}.bin',old.PASSIVE) for i in range(r['replays'])]:assert (path/fn).stat().st_size%d.itemsize==0
        info,tr,acc=old.verify_world(path,{**r,'study':'B'},True);info['study']=r['study']
        a=np.fromfile(path/'actions.bin',old.ACTION); e=np.fromfile(path/'events.bin',old.EVENT);gt=np.r_[np.fromfile(path/'founders.bin','u1'),e['gt'][e['parent']!=old.DEAD]];learn=gt[a['id']]>=3
        info['actual_maintenance_ticks']=int(np.minimum(a['before'],16+learn*r['overhead_ticks']).sum());info['actual_extra_ticks']=int(np.minimum(np.maximum(a['before']-16,0),learn*r['overhead_ticks']).sum())
        assert abs(info['delta']-info['U']*info['G'])<1e-12 or r['replays']==0
        exposure=np.bincount(a['id'],minlength=len(gt));dead=np.zeros(len(gt),dtype=bool);dead[e['id'][e['parent']==old.DEAD]]=True
        for g in (2,5):
            mask=gt==g; selected=gt[a['id']]==g
            info[f'deaths_g{g}']=int((mask&dead).sum())
            info[f'completed_exposure_g{g}']=int(exposure[mask&dead].sum())
            info[f'censored_exposure_g{g}']=int(exposure[mask&~dead].sum())
            info[f'actual_extra_ticks_g{g}']=int(np.minimum(np.maximum(a['before'][selected]-16,0),learn[selected]*r['overhead_ticks']).sum())
        stats.append(info);curves.append(tr);accounts.append(acc)
    if rows[0]['study']=='A' and rows[0]['phase']!='fixtures':
        for seed in {r['seed'] for r in rows}:
            m={r['condition']:root/r['path'] for r in rows if r['seed']==seed};a,b=m['B1-null'],m['B2-null'];assert (a/'mapping.bin').read_bytes()==(b/'mapping.bin').read_bytes()
            x,y=[np.fromfile(z/'actions.bin',old.ACTION) for z in (a,b)]
            for f in old.ACTION.names:
                if f in ('prior','belief'):assert np.allclose(x[f],y[f],atol=1e-12,rtol=0)
                else:assert np.array_equal(x[f],y[f])
            x,y=[np.fromfile(z/'events.bin',old.EVENT) for z in (a,b)]
            for f in ('t','id','parent'):assert np.array_equal(x[f],y[f])
            for cue in ('informative','null'):assert (m[f'B3-{cue}']/'founders.bin').read_bytes()==(m[f'B4-{cue}']/'founders.bin').read_bytes()
    write(out/'worlds.csv',stats);np.save(out/'curves.npy',np.array(curves,dtype='i2'));np.save(out/'accounting.npy',np.array(accounts,dtype='i2'))
    print(json.dumps(dict(worlds=len(rows),replays=sum(r['replays'] for r in rows),actions=sum(r['actions'] for r in stats),status='PASS')))
def main():
    p=argparse.ArgumentParser();p.add_argument('study',choices=['A','B']);p.add_argument('phase',choices=['smoke','fixtures','evaluation']);p.add_argument('root',type=Path);p.add_argument('binary',type=Path);p.add_argument('--release',action='store_true');a=p.parse_args()
    if a.phase=='evaluation' and not a.release:p.error('Evaluation requires separate release')
    if a.root.exists():p.error('Output exists')
    a.root.mkdir();rows=manifest(a.study,a.phase);raw=a.root/'raw';subprocess.run([str(a.binary.resolve()),str(raw)],input=''.join(f"{r['path']} {r['seed']} {r['arm']} {r['overhead_ticks']} {r['q']} {r['fixture']}\n" for r in rows),text=True,check=True);write(raw/'design.csv',rows);audit(raw,a.root/'audit',rows)
if __name__=='__main__':main()
