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

from urllib.request import Request
from urllib.error import HTTPError
def call(m,path,body=None):
    with m.NovaHTTPServer(('127.0.0.1',0),m.H) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            request=Request(f'http://127.0.0.1:{server.server_address[1]}{path}', data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
            with build_opener(ProxyHandler({})).open(request,timeout=4) as r:return r.read()
        finally:server.shutdown();worker.join()
def danger(w):
    w.update(clock_hours=w['clock_hours']+3,threat=2,gate_closed=True)
def step(m,p=None):
    p=p or next(p for p in m.s['people'] if p['role']=='строитель' and not p['day_off'])
    p.update(energy=100,hunger=0)
    m.step(resident_id=p['id'])
    assert not m.error,m.error
    return p
def pending(m,second='Строить'):
    w,*_=plateau(m,boards=37)
    if second=='Доставить еду': w['food']=120
    accepted(m,danger,second=second)
    if 'roof_intent62' not in w: print(w['last59'],w['queue59'],m.third_floor_site61(),m.roof_retry_status62(1),w['director'].get('fixes'),flush=True)
    ticket=w['roof_intent62']
    assert w['boards']==37 and w['community_build'] is None and m.capacity()==24
    assert ticket['home']==1 and ticket['until']-ticket['at']==24 and ticket['plan']==w['director']['id']
    assert 'волки 2' in w['last59'] and 'ворота закрыты' in w['last59']
    return w
def cancel_case(m, mutate, matching=None):
    w=pending(m);w.update(threat=0,damage=0)
    mutate(w)
    old_build=w['community_build']
    p=next(p for p in w['people'] if p['role']=='каменщик') if any(p['role']=='каменщик' for p in w['people']) else next(p for p in w['people'] if p['role']=='фермер')
    step(m,p)
    assert 'roof_intent62' not in w and w['community_build'] is old_build
    if matching: assert any(matching in str(x) for x in w['log']),w['log'][-12:]
with TemporaryDirectory(prefix='genesis62-roof-retry-') as tmp:
    os.environ['HOME']=tmp
    old,new=(load(path,name) for path,name in zip(sys.argv[1:],['old','new']))
    old.P=Path(tmp)/'untouched.json'; new.P=Path(tmp)/'candidate.json'
    w,*_=plateau(old,boards=37)
    accepted(old,danger)
    assert w['community_build'] is None and not w['queue59']
    w.update(threat=0,gate_closed=False)
    for _ in range(3): step(old)
    assert w['community_build'] is None and old.capacity()==24
    old.save(); legacy=old.P.read_bytes()
    w=pending(new)
    assert w['queue59']==[]
    step(new); assert 'roof_intent62' in w and w['boards']==37
    w.update(threat=0,damage=1,gate_closed=False)
    step(new); assert 'повреждения ограды 1' in w['roof_intent62']['reason']
    w.update(damage=0)
    turn=w['turn']; new.save()
    saved=new.P.read_bytes()
    assert json.loads(call(new,'/state'))['community_build'] is None
    new.step(auto=True)
    assert w['turn']==turn and w['community_build'] is None and new.P.read_bytes()==saved
    new.s=new.load();w=new.s
    assert w['turn']==turn and w['community_build'] is None and 'roof_intent62' in w
    assert new.P.read_bytes()==saved
    planid=w['director']['id']
    builder=step(new)
    assert w['community_build']['home']==1 and w['community_build']['progress']==0 and new.capacity()==24
    assert any(f'Gemma · план №{planid} · третий этаж' in str(x) for x in w['log'])
    assert builder['carry']==4 and w['boards']==33
    step(new,builder); assert w['community_build']['progress']==4 and new.capacity()==24
    for expected in (8,12):
        step(new,builder);assert new.capacity()==24 and builder['carry']==4
        step(new,builder)
        if expected<12: assert w['community_build']['progress']==expected and new.capacity()==24
    assert new.capacity()==26 and w['boards']==25 and w['house_levels']==[2,3,2,2]
    assert w['community_build'] is None and 'roof_intent62' not in w and old.P.read_bytes()==legacy
    w=pending(new,second='Доставить еду')
    assert w['queue59']==['Доставить еду']
    w.update(threat=0,gate_closed=False)
    step(new); assert w['queue59']==['Доставить еду'] and w['community_build']['home']==1
    w=pending(new);w.update(threat=0,gate_closed=False)
    w['people'][7]['age']=47
    assert new.housing_plan61()==('third_floor',0)
    step(new);assert w['community_build']['home']==1
    cancel_case(new,lambda w:w.update(clock_hours=w['roof_intent62']['until']),'ожидание решения Gemma завершено')
    cancel_case(new,lambda w:w.update(boards=11),'свободно досок 11 из 12')
    cancel_case(new,lambda w:w['people'].pop(),'изменилась занятость')
    cancel_case(new,lambda w:w.update(community_build=dict(kind='school',cost=8,progress=0)),'открыт другой проект')
    w=pending(new);w.update(threat=0,gate_closed=False)
    other=dict(w['director'],id=w['director']['id']+1)
    w['director']=other
    new.assign59(other,['Доставить еду'])
    step(new)
    assert w['community_build'] is None and 'roof_intent62' not in w and w['queue59']==['Доставить еду']
    for path,body in [('/gemma',{'enabled':False}),('/council_reset',{}),('/strategy',{'profile':'Проверка отмены'})]:
        w=pending(new);call(new,path,body)
        assert 'roof_intent62' not in w and w['community_build'] is None and w['boards']==37
    w=pending(new);new.s=new.load(reset=True)
    assert 'roof_intent62' not in new.s and new.s['community_build'] is None
    print('PASS exact d1cfa loses roof; candidate survives threats/save/pause, real three deliveries +2, expiry/shortage/census/project/replacement/control guards')
