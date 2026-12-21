"""Isolated world model, real plan/physical actions/temporary save and loopback."""
from copy import deepcopy
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import build_opener,ProxyHandler
from threading import Thread
import json,os,sys

def load(path,name):
    spec=spec_from_file_location(name,path)
    m=module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def plateau(m, occupants=24, boards=18):
    m.s=m.load(reset=True);w=m.s
    w.update(day=249,clock_hours=249.*24+5,turn=1,houses=4,house_levels=[2]*4,done=True,progress=0,
             food=200,wood=24,boards=boards,gemma_enabled=True,threat=0,damage=0,gate=True,gate_closed=False,
             fence=16,defense=True,expand=False,frame58=False,community_build=None,
             next_plan=249*24+200,last_arrival_day=249,candidate=None,birth_rate=5,focus58='',ideas58={})
    w.pop('director',None);m.error='';m.busy=m.running=False
    seed=deepcopy(w['people'])
    w['people']=[]
    for i in range(occupants):
        q=deepcopy(seed[i%4])
        q.update(id=i,name=f'QA {i}',age=28,age_days=28*364,health=100,energy=100,hunger=0,where='home'+str(i//6),
                 home=i//6,carry=0,role=seed[i%4]['role'],partner=None,caregiver=False,day_off=False,parents=[],x=460,y=300)
        w['people'].append(q)
    w['next_id']=occupants
    a,b=w['people'][7:9];a.update(sex='f',partner=b['id'],birth_day=-10);b.update(sex='m',partner=a['id'])
    # Only this otherwise-ready household gives a preferred occupied site.
    w['people'][1]['age']=47
    for p in w['people']:p['day_off']=(w['day']+p['id']+1)%7==0
    return w,a,b

def accepted(m,before_accept=None,first="Начать жильё",second="Строить"):
    job,payload=m.make_request()
    assert 'Начать жильё' in job['fields'][6] and 'Строить' in job['fields'][7]
    text=json.loads(job['context'])['новое_жильё']
    assert 'дом № 2' in text and 'третий этаж' in text and '12' in text and '+2 места' in text
    values=[f[0] for f in job['fields']]
    values[:4]=['Жильё','отложить','пропуск','позже']
    values[5:8]=['По нужде',first,second]
    choices=['строительство' if p['role']=='строитель' and 'строительство' in opts else opts[0]
             for p,opts in zip(m.s['people'],job['menus'])]
    if before_accept: before_accept(m.s)
    m.accept_plan(job,[
        ' | '.join(values+['Семьям нужны свободные места.']),
        ' | '.join(['Жильё']+choices+[next(iter(job['recipients'])),'Перенеси доски к дому.'])
    ])

def state(m):
    m.state_cache=None;m.state_cache_at=0.0  # Direct test mutations bypass the real POST invalidation.
    with m.NovaHTTPServer(('127.0.0.1',0),m.H) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            url=f'http://127.0.0.1:{server.server_address[1]}/state'
            with build_opener(ProxyHandler({})).open(url,timeout=4) as r:return json.load(r)
        finally:server.shutdown();worker.join()

with TemporaryDirectory(prefix='genesis-third-floor-') as tmp:
    os.environ['HOME']=tmp
    old,new=(load(path,name) for path,name in zip(sys.argv[1:],['old','new']))
    w,_,_=plateau(old)
    assert old.capacity()==24 and old.housing_plan61() is None and 'Начать жильё' not in old.menu59()
    old.save();legacy_bytes=old.P.read_bytes()
    assert new.load()['house_levels']==[2,2,2,2] and old.P.read_bytes()==legacy_bytes
    # New writes are confined to a distinct test path; no overwrite of legacy file.
    new.P=Path(tmp)/'future-candidate-only.json'
    w,a,b=plateau(new,boards=11)
    assert new.need_housing() and new.housing_plan61() is None
    assert 'Начать жильё' not in new.menu59() and 'Строить' not in new.menu59()
    assert 'не хватает свободных досок: 1' in json.loads(new.make_request()[0]['context'])['новое_жильё']
    new.community_plan()
    assert new.capacity()==24 and w['community_build'] is None
    w['boards']=18;w['threat']=2;assert new.housing_plan61() is None
    w['threat']=0;w['projects']=[dict(done=False,material='boards',cost=7,progress=0)]
    assert new.housing_plan61() is None
    w['projects']=[];w['food']=40;assert new.housing_plan61() is None
    w,a,b=plateau(new,occupants=23)
    assert new.housing_plan61() is None and new.capacity()==24
    for invalid in (None,7,False):
        w,a,b=plateau(new);w['people'][-1]['home']=invalid
        assert new.housing_slots(w['people'])==24 and new.capacity()==24
        assert new.third_floor_site61() is None and new.housing_plan61() is None
        assert 'Начать жильё' not in new.menu59()
    w,a,b=plateau(new);w['people'][-1]['home']=1
    assert new.housing_plan61() is None
    w,a,b=plateau(new,occupants=23)
    w['people'][-1]['pregnancy52']={'due':260,'father':20,'name':'QA'}
    assert new.housing_slots(w['people'])==24 and new.third_floor_site61()==1
    w,a,b=plateau(new,boards=12)
    accepted(new,lambda w:w.update(boards=11))
    assert not w['queue59'] and w['community_build'] is None and w['boards']==11 and new.capacity()==24
    assert 'Третий этаж отложен · свободно досок 11 из 12' in w['last59']
    w,a,b=plateau(new,boards=12)
    accepted(new,lambda w:w.update(boards=11,community_build=dict(kind='school',cost=8,progress=3)))
    assert w['queue59']==['Строить'] and w['community_build']['kind']=='school' and w['boards']==11
    w,a,b=plateau(new,boards=12)
    accepted(new,lambda w:w.update(boards=11,community_build=dict(kind='floor',level=3,home=1,cost=12,progress=3)))
    assert w['queue59']==['Строить'] and w['community_build']['progress']==3 and w['boards']==11
    w,a,b=plateau(new,boards=12)
    w['food']=120
    accepted(new,lambda w:w.update(boards=11),second='Доставить еду')
    assert w['queue59']==['Доставить еду'] and w['community_build'] is None and w['boards']==11

    w,a,b=plateau(new)
    assert new.housing_plan61()==('third_floor',1)
    assert new.family_housing_block(a,b)=='Нет свободного места'
    placements={r['id']:r['home'] for r in w['people']}
    birth_count=w['births']
    ages={r['id']:r['age'] for r in w['people']}
    accepted(new)
    assert w['boards']==18 and new.capacity()==24 and w['house_levels']==[2,2,2,2]
    assert w['queue59']==['Строить'] and w['community_build']==dict(kind='floor',level=3,home=1,cost=12,progress=0,name='Дом № 2 · третий этаж')
    assert state(new)['community_build']==w['community_build']
    builder=next(p for p in w['people'] if p['role']=='строитель' and not p['day_off'])
    assert 'take' in [a for a,_,_ in new.options(builder)],(new.options(builder),w['focus58'],w['ideas58'],builder)
    trips=0
    while w['community_build'] is not None:
        builder.update(energy=100,hunger=0) # keep test on this worker, not on fatigue/roster
        before=w['boards']
        new.step(resident_id=builder['id'])
        assert not new.error and 0<builder['carry']<=4 and w['boards']==before-builder['carry'],new.error
        assert builder['where']=='mill'
        n=builder['carry'];prev=w['community_build']['progress']
        capacity_before=new.capacity()
        assert capacity_before==24 and new.options(builder)[-1][2]=='home1'
        new.step(resident_id=builder['id'])
        assert not new.error and not builder['carry'] and builder['where']=='home1'
        if prev+n<12:
            assert w['community_build']['progress']==prev+n and new.capacity()==24 and w['queue59']==['Строить']
        trips+=1
        if trips==1:
            new.save();saved=new.P.read_bytes();progress_before=w['community_build']['progress']
            new.s=new.load();w=new.s
            assert new.P.read_bytes()==saved and w['community_build']['progress']==progress_before and new.capacity()==24
            builder=next(p for p in w['people'] if p['id']==builder['id'])
        assert trips<=4
    assert w['boards']==6 and new.capacity()==26 and w['house_levels']==[2,3,2,2] and w['houses']==4
    assert w['community_stats']['upgrades']==1 and w['queue59']==[]
    assert w['births']==birth_count and {r['id']:r['age'] for r in w['people']}==ages
    assert {r['id']:r['home'] for r in w['people']}==placements
    assert not new.family_housing_block(next(q for q in w['people'] if q['id']==7),next(q for q in w['people'] if q['id']==8))
    assert new.housing_plan61() is None and 'Начать жильё' not in new.menu59()
    new.save();assert old.P.read_bytes()==legacy_bytes
    new.s=new.load();w=new.s
    assert state(new)['capacity']==26 and w['community_build'] is None and w['house_levels']==[2,3,2,2]
    for i in range(2):
        w['candidate']=dict(id=30+i,name=f'Приезжий {i}',sex='m',age=30,role='фермер',specialty='фермер',arrived=w['day'])
        assert not new.candidate_block()
        new.resolve_candidate(True,'QA','Есть место')
        assert len(w['people'])==25+i
    assert new.candidate_block()=='Нет свободного места' and len(w['people'])==new.MAX_PEOPLE==26

print('PASS: assigned occupancy, pregnancy reservation, stale 12→11 roof cleanup, preserved food/ongoing work.')
print('PASS: legacy 24/24 save read-only; credible 24/24 plateau plus both real Gemma plan steps; scarce/reserved/danger/23-bed negatives; three real pickup/delivery trips cost exactly 12 and keep capacity 24 until completion; pending/completed round-trip, fixed four homes, unchanged families, +2 admissible spots and cap 26.')
