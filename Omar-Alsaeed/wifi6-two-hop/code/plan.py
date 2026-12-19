"""V13 frozen job schedule. Channel losses come only from fresh Sionna RT files in channels/."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'C.json').read_text())
scenes=('G7','G8','G9','G10','G11')
CH={s:json.loads((ROOT/'channels'/f'{s}_channel.json').read_text()) for s in scenes}
radios=('fixed','minstrel')
core_arms=('healthy','wall','relay','external')
control_arms=('missing','hidden','mixed')
sens_arms={'ext10':10,'ext25':25,'ext55':55}
policies=('fixed','d100','track','hard','simple')
VAL=[62901]; EVAL=list(range(62001,62011)); SENS=list(range(62101,62106))
RELAY_MBPS=C['relay']['relayMbps']; EXTERNAL_MBPS=C['external']['externalMbps']; HIDDEN_MBPS=C['hidden']['externalMbps']
def onset(i): return 18500+int(hashlib.sha256(f'v13-onset/{i}'.encode()).hexdigest()[:16],16)%5500
def args(scene,radio,arm,i):
    ch=CH[scene]; x=dict(C['healthy'],run=i,eventStartMs=onset(i),eventDurationMs=36000,wallLoss=0,rateManager={'fixed':'constant','minstrel':'minstrel'}[radio])
    x.update(ch['ns3_visible']); real_wall=x['wallLoss']; x['wallLoss']=0
    if arm in('wall','mixed'): x['wallLoss']=real_wall
    if arm=='relay': x['relayMbps']=RELAY_MBPS
    if arm in('external','mixed'): x['externalMbps']=EXTERNAL_MBPS
    if arm in sens_arms: x['externalMbps']=sens_arms[arm]
    if arm=='missing': x['suppressReport']=1
    if arm=='hidden': x.update(ch['ns3_hidden_overrides']); x['externalMbps']=HIDDEN_MBPS
    return x
def jobs(mode):
    """mode: check (validation ID), full (evaluation IDs), smoke (two jobs)."""
    if mode=='smoke':
        for r in radios: yield f'62999_G10_{r}_wall_track',dict(args('G10',r,'wall',62999),policy='track')
        return
    if mode=='check':
        for i in VAL:
            for s in scenes:
                for r in radios:
                    for a in core_arms:
                        for k in policies: yield f'{i}_{s}_{r}_{a}_{k}',dict(args(s,r,a,i),policy=k)
                for a in control_arms:
                    for k in ('track','d100'): yield f'{i}_{s}_fixed_{a}_{k}',dict(args(s,'fixed',a,i),policy=k)
                for k in ('track',): yield f'{i}_{s}_fixed_ext25_{k}',dict(args(s,'fixed','ext25',i),policy=k)
        return
    for i in EVAL:
        for s in scenes:
            for r in radios:
                for a in core_arms:
                    for k in policies: yield f'{i}_{s}_{r}_{a}_{k}',dict(args(s,r,a,i),policy=k)
    for i in SENS:
        for s in scenes:
            for a in tuple(sens_arms)+control_arms:
                for k in policies: yield f'{i}_{s}_fixed_{a}_{k}',dict(args(s,'fixed',a,i),policy=k)
