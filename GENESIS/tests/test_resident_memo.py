from copy import deepcopy
import importlib.util
import os,sys,json
from pathlib import Path
from tempfile import TemporaryDirectory

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    return m

def setup(m):
    m.s=m.load(reset=True)
    m.s.update(clock_hours=4.,day=0,food=70,wood=2,done=True,houses=2,house_levels=[2,2],threat=0,gemma_enabled=True,focus58='',ideas58={})
    for q in m.s['people']:
        q.update(health=100,energy=95,hunger=0,day_off=False,caregiver=False,heard51=10,guide_day50=-1,carry=0)
    return m.s

def capture(m,p):
    for q in m.s['people']:q['heard51']=10
    p['heard51']=-1
    before=deepcopy(m.s); before_hash=m.P.read_bytes() if m.P.exists() else None
    job,global_payload=m.make_request()
    assert job['petition']['person']==p['id']
    goal=[row[0] for row in job['fields']]
    wire=' | '.join(goal)+' | Дело понятно.'
    assert m.validated_strategy591({'message':{'content':wire},'finish_reason':'stop'},job['fields'])==wire
    orders=job['routes57'][goal[0]][:]
    idx=next(i for i,row in enumerate(m.s['people']) if row['id']==p['id'])
    chosen=orders[idx]
    captured=[]
    def ask(payload):
        captured.append(payload)
        return chosen+' | Выбери доступное дело.'
    advice=m.advise57(job,goal,orders,ask,global_payload)
    assert advice.endswith('Выбери доступное дело.') and job['direct57']==p['id']
    memo=job['personal57']
    assert len(memo)<=575
    a=global_payload['messages'][0]['content'];b=captured[0]['messages'][0]['content']
    assert memo not in a and memo in b
    assert a.startswith(m.NOVA_COUNCIL_PREFIX61) and b.startswith(m.NOVA_PERSONAL_PREFIX61)
    assert captured[0]['grammar']==m.grammar49([list(dict.fromkeys([chosen]+job['menus'][idx]))],True,True)
    assert global_payload['max_tokens']==174 and captured[0]['max_tokens']==80
    assert m.s==before and ((m.P.read_bytes() if m.P.exists() else None)==before_hash)
    return memo,a,b,job

with TemporaryDirectory(prefix='genesis-memo-') as tmp:
    os.environ['HOME']=tmp
    old=load(sys.argv[1],'old');m=load(sys.argv[2],'new')
    w=setup(m)
    toren=next(q for q in w['people'] if q['name']=='Торен')
    custom='Метka: береги здоровье, а в спокойный день помогай по своему ремеслу.'
    toren.update(profile=custom,carry=2,cargo_role='лесоруб',where='forest',
                 skill={'лесоруб':31,'грамотность':8},memory=['ручная запись'],
                 lessons51=[dict(id=2,task='древесина',result='В прошлый раз доставил одну охапку.',obstacle='')])
    m.save()
    m.s=m.load()
    toren=m.s['people'][0]
    assert toren['profile']==custom and toren['memory']==['ручная запись']
    text,a,b,_=capture(m,toren)
    for marker in (custom,'Торен','лесоруб 31','Брёвна ×2','Доставить брёвна','лесопилка','Подтверждено:','одну охапку'):
        assert marker in text,marker
    assert custom not in a and 'здоровье 100' in text and 'груза нет' not in text
    toren.update(health=45,energy=20,hunger=76)
    text,_,_,_=capture(m,toren)
    assert 'Поесть' in text and 'доставить уже взятые' not in text and 'здоровье 45' in text
    toren.update(health=100,energy=100,hunger=0,carry=0)
    m.s['food']=5
    text,_,_,_=capture(m,toren)
    assert 'Помочь с урожаем' in text and 'еды мало, можно помочь на поле' in text
    m.s['food']=70
    healer=next(q for q in m.s['people'] if q['role']=='торговец')
    healer.update(specialty='лекарь',skill={'лекарь':24,'торговец':11},where='market')
    m.s['people'][-1]['health']=85
    text,_,_,_=capture(m,healer)
    assert 'торговец / лекарь' in text and 'лекарь 24' in text and 'Осмотреть больного' in text
    assert 'доставить уже взятые' not in text and 'одну охапку' not in text
    m.s['candidate']=dict(id=m.s['next_id'],name='Торен',sex='m',age=24,role='ягодник',specialty='ягодник',arrived=0)
    m.s['next_id']+=1
    m.resolve_candidate(True,'Проверка','Свободное место')
    newcomer=next(q for q in m.s['people'] if q['role']=='ягодник')
    text,_,_,_=capture(m,newcomer)
    assert 'ягодник' in text and 'Подтверждено' not in text and 'Последний ход' not in text
    assert 'одну охапку' not in text and custom not in text
    child=deepcopy(newcomer)
    child.update(id=m.s['next_id'],name='Ребёнок QA',age=9,role='ученик',specialty='',skill={},profile='Учиться понемногу.',parents=[0,3],memory=['Семья QA'],heard51=-1)
    m.s['next_id']+=1;m.s['people'].append(child)
    text,_,_,_=capture(m,child)
    assert 'ученик' in text and 'Погрузить' not in text and 'Семья QA' not in text
    assert 'Подтверждено' not in text and 'Последний ход' not in text
    assert 'Учиться грамоте и счёту' in text or 'Играть возле дома' in text
    # Catalog/control: world payload and all allowed grammar rows remain exact for equivalent states.
    m.s['people'].pop()
    old.s=deepcopy(m.s)
    old_job,old_payload=old.make_request()
    new_job,new_payload=m.make_request()
    assert old_payload==new_payload and old_job['menus']==new_job['menus']
    print('PASS: personal-only exact allowed menus/stable prefix; migrated custom profile/memory and data unchanged; Toren physical cargo and real food/health constraints; healer, same-name immigrant and child without invented history.')
