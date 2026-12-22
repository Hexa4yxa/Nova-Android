"""NOVA • Живой мир 0.62. Календарь и хроника. На базе v0.52, Python 3."""

import random, copy, shutil, subprocess, socket, http.client, os, traceback
import json, urllib.request, threading, time, math, queue
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

import sys,re,stat,tempfile
def install62(rollback=False):
    """Replace only the known game command. Never launch/stop anything here."""
    home=Path.home()
    app=home/'.termux'/'nova-farm-v62'
    target=app/'NOVA62.py'
    button=home/'.shortcuts'/'NOVA-FARM'
    backup=app/'NOVA-FARM.v61.backup'
    new_cmd=b'python -u "$HOME/.termux/nova-farm-v62/NOVA62.py"'
    pattern=rb'(?m)^([ \t]*)python(?P<unbuffered>[ \t]+-u)?[ \t]+"\$HOME/\.termux/nova-farm-v(?P<v>61|62)/NOVA(?P=v)\.py"(?P<tail>[ \t]*(?:&[ \t]*)?(?:#[^\r\n]*)?)(?=\r?$)'

    def fail(message):
        raise SystemExit(message)

    def put(path,data,mode):
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(data)
                f.flush()
                os.fchmod(f.fileno(),mode)
                os.fsync(f.fileno())
                os.replace(tmp,path)
            finally:
                tmp.unlink(missing_ok=True)

    def transition(data):
        hits=list(re.finditer(pattern,data))
        if len(hits)!=1:
            fail('Команда NOVA-FARM не распознана однозначно. Кнопка не изменена.')
        m=hits[0]
        if m['v']==b'62':
            return data
        return data[:m.start()]+m[1]+new_cmd+m['tail']+data[m.end():]

    if app.is_symlink() or app.parent.is_symlink() or target.is_symlink() or backup.is_symlink():
        fail('Путь установки содержит символьную ссылку. Ничего не изменено.')
    if button.is_symlink() or button.parent.is_symlink() or (button.exists() and not button.is_file()):
        fail('Кнопка NOVA-FARM не обычный файл. Ничего не изменено.')
    if target.exists() and not target.is_file():
        fail('Путь NOVA62.py занят. Ничего не изменено.')

    previous=home/'.termux'/'nova-farm-v61'/'NOVA61.py'
    if rollback:
        if not button.is_file() or not backup.is_file():
            fail('Не найдена кнопка или её резервная копия. Ничего не изменено.')
        if previous.is_symlink() or not previous.is_file():
            fail('Не найден NOVA61.py. Кнопка не изменена.')
        original=backup.read_bytes()
        if transition(original)==original:
            fail('Резервная копия не указывает на 0.61. Кнопка не изменена.')
        current=button.read_bytes()
        if current==original:
            print('Кнопка NOVA-FARM уже ведёт на 0.61. Сохранения не изменены.')
            return
        if current!=transition(original):
            fail('Кнопка NOVA-FARM менялась после установки. Автооткат её не перезаписал.')
        put(button,original,stat.S_IMODE(backup.stat().st_mode))
        print('Кнопка NOVA-FARM снова ведёт на 0.61. Оба сохранения оставлены.')
        return

    original=button.read_bytes() if button.is_file() else None
    revised=transition(original) if original is not None else None
    data=Path(__file__).read_bytes()
    # Fresh version namespace: replace neither an unknown 0.62 executable nor
    # a re-edited 0.61 launcher that no longer matches the saved rollback.
    if target.exists() and target.read_bytes()!=data:
        fail('Найдена неизвестная копия 0.62. Ничего не перезаписано.')
    if original is not None:
        if previous.is_symlink() or not previous.is_file():
            fail('Не найден исходный NOVA61.py. Кнопка не изменена.')
        if revised==original:
            saved=backup.read_bytes() if backup.is_file() else None
            if saved is None or saved==original or transition(saved)!=original:
                fail('У кнопки 0.62 нет проверяемого отката на 0.61. Ничего не изменено.')
        if revised!=original and backup.exists() and backup.read_bytes()!=original:
            fail('Кнопка 0.61 изменена после резервирования. Ничего не перезаписано.')
    app.mkdir(mode=0o700,parents=True,exist_ok=True)
    if not target.exists():
        put(target,data,0o600)
    if original is not None and revised!=original:
        mode=stat.S_IMODE(button.stat().st_mode)
        if not backup.exists():
            put(backup,original,mode)
        if button.read_bytes()!=original:
            fail('Кнопка NOVA-FARM изменилась во время установки. Она не перезаписана.')
        put(button,revised,mode)
    elif original is None:
        print('Кнопка NOVA-FARM не найдена. Ручной запуск: python -u "'+str(target)+'"')
    print('NOVA 0.62 установлена · http://127.0.0.1:8160. Игра и Gemma не запускались.')
if __name__=='__main__' and ('--install' in sys.argv or '--rollback' in sys.argv):
    if '--run' in sys.argv or ('--install' in sys.argv and '--rollback' in sys.argv):
        raise SystemExit('Установка и запуск выполняются отдельно; выбери --install или --rollback.')
    install62(rollback='--rollback' in sys.argv)
    raise SystemExit

P = Path.home() / ".nova_world_v62_mind.json"
lock = threading.RLock()
running = False
busy = False
error = ""
thinking = ""
brain_mode = "Выбор по ситуации"
active = None
started = 0.0
BRAIN_WAIT = 45.0
BRAIN_COOLDOWN = 20.0
brain_task = None
brain_retry_at = 0.0
failures59=0
resident_pending = None
resident_suggestions = {}
COUNCIL_WAIT = 120.0
council_deadline = 0.0
GEMMA_PORT = 8090
GEMMA_PROBE_INTERVAL=5.0
gemma_health = ('checking', 'Проверяю локальную модель', 0.0)
generation52 = dict(success=False,error='',seconds=None)
probe52 = None
brain_transport = None
last_turn_at = time.monotonic()
process_started = time.monotonic()
shutdown_requested = threading.Event()

AUDIT = Path.home()/'.nova_world_v62_ai.jsonl'
audit_lock = threading.Lock()
def audit_exchange(request, response, seconds, error):
    record=dict(timestamp=time.time(),turn=s.get('turn'),request=request,response=response,seconds=round(seconds,2),error=error)
    try:
        with audit_lock:
            if AUDIT.exists() and AUDIT.stat().st_size>8_000_000:
                AUDIT.replace(AUDIT.with_suffix('.previous.jsonl'))
            with AUDIT.open('a',encoding='utf-8') as f: f.write(json.dumps(record,ensure_ascii=False)+'\n')
    except OSError as exc: print('AI audit:',exc,flush=True)

class CachePromptUnsupported61(RuntimeError):
    pass

cache_prompt_supported61=None

def cache_prompt_rejected61(status,body):
    if status not in (400,422):
        return False
    detail=body.decode('utf-8','replace').lower()
    reason=r'(?:unknown|unsupported|unrecognized) (?:request argument|parameter|field)|unexpected keyword(?: argument)?'
    named=r'(?:'+reason+r')[ :'+chr(34)+chr(39)+r']{0,8}cache_prompt(?![a-z0-9_])'
    # Do not mistake a body echoing cache_prompt beside an unrelated error.
    if re.search(named,detail):
        return True
    try:
        payload=json.loads(body)
    except ValueError:
        return False
    if not isinstance(payload,dict):
        return False
    error=payload.get('error')
    if isinstance(error,dict) and error.get('param')=='cache_prompt':
        if error.get('code') in ('unknown_parameter','unsupported_parameter') or re.search(reason,str(error.get('message','')).lower()):
            return True
    errors=payload.get('detail')
    for error in errors if isinstance(errors,list) else []:
        if (isinstance(error,dict) and error.get('type') in ('extra_forbidden','value_error.extra')
                and isinstance(error.get('loc'),list) and error['loc'][-1:]==['cache_prompt']):
            return True
    return False

class GemmaTransport:
    """A cancellable HTTP request, with at most one generation in flight."""
    def __init__(self, timeout):
        self.started = time.monotonic()
        self.deadline = self.started + timeout
        self._socket = None
        self._guard = threading.Lock()
        self._cancelled = False

    def cancel(self):
        with self._guard:
            self._cancelled = True
            sock = self._socket
        if sock is not None:
            try: sock.shutdown(socket.SHUT_RDWR)
            except OSError: pass

    def request(self, data):
        global cache_prompt_supported61
        wire=data
        if data.get('cache_prompt') is True and cache_prompt_supported61 is False:
            wire={k:v for k,v in data.items() if k!='cache_prompt'}
        try:
            try:
                return self._request(wire)
            except CachePromptUnsupported61:
                cache_prompt_supported61=False
                # No retry for arbitrary 4xx/5xx, bad grammar, cancellations or timeouts.
                with self._guard:
                    if self._cancelled or self.deadline<=time.monotonic():
                        raise TimeoutError('Запрос отменён или время вышло')
                wire={k:v for k,v in wire.items() if k!='cache_prompt'}
                return self._request(wire)
        except Exception as exc:
            audit_exchange(wire, None, time.monotonic()-self.started, str(exc))
            with lock:
                s['ai_stats']['errors']+=1
                generation52.update(error=(str(exc) or type(exc).__name__)[:120])
            raise

    def _request(self, data):
        conn = http.client.HTTPConnection('127.0.0.1', GEMMA_PORT, timeout=3)
        try:
            conn.connect()
            with self._guard:
                if self._cancelled: raise TimeoutError('Запрос отменён')
                self._socket = conn.sock
            conn.sock.settimeout(max(.1,min(180.,self.deadline-time.monotonic())))
            conn.request('POST','/v1/chat/completions',json.dumps(data).encode(),{'Content-Type':'application/json','Connection':'close'})
            with conn.getresponse() as response:
                if response.status != 200:
                    if (data.get('cache_prompt') is True and response.status in (400,422)
                            and cache_prompt_rejected61(response.status,response.read(4096))):
                        raise CachePromptUnsupported61('Gemma: cache_prompt не поддерживается')
                    raise RuntimeError('Gemma HTTP '+str(response.status))
                body=response.read(65537)
                if len(body)>65536: raise ValueError('Слишком длинный ответ')
                parsed=json.loads(body)
                # Store actual model exchanges separately from simulated events.
                audit_exchange(data, parsed, time.monotonic()-self.started, None)
                reply=parsed['choices'][0]['message'].get('content')
                if not isinstance(reply,str) or not reply.strip(): raise ValueError('Пустой ответ модели')
                with lock:
                    s['ai_stats']['responses']+=1
                    received56()
                    generation52.update(success=True,error='',seconds=round(time.monotonic()-self.started,1))
                return parsed
        finally:
            with self._guard: self._socket=None
            conn.close()

def check_gemma():
    """Probe the actual llama server, never from the world lock."""
    conn=http.client.HTTPConnection('127.0.0.1',GEMMA_PORT,timeout=2)
    try:
        conn.request('GET','/health',headers={'Connection':'close'})
        with conn.getresponse() as response:
            code=response.status
        if code==200: return ('ready','Доступна',time.monotonic())
        if code==503: return ('loading','Загружается или временно занята (503)',time.monotonic())
        return ('offline','HTTP '+str(code),time.monotonic())
    except (OSError,http.client.HTTPException):
        return ('offline','Нет ответа от порта 8090',time.monotonic())
    finally: conn.close()

# The calendar schedules short probes. Probe failures never veto a plan.
probe_thread56=None
probe_due56=0.
last_reply56=0.
def monitor56(now):
    global probe_thread56,probe_due56
    t=brain_transport
    if t and (now>=t.deadline or not s['gemma_enabled']): t.cancel()
    if not s['gemma_enabled'] or now<probe_due56: return
    if probe_thread56 and probe_thread56.is_alive(): return
    probe_due56=now+GEMMA_PROBE_INTERVAL
    def refresh():
        global gemma_health
        try: result=check_gemma()
        except Exception as exc: result=('offline','Ошибка проверки · '+type(exc).__name__,time.monotonic())
        if last_reply56<=now: gemma_health=result
    probe_thread56=threading.Thread(target=refresh,daemon=True,name='NOVA-health')
    try: probe_thread56.start()
    except RuntimeError: probe_thread56=None

def received56():
    global gemma_health,last_reply56,failures59,brain_retry_at
    failures59=0;brain_retry_at=0
    last_reply56=time.monotonic()
    gemma_health=('ready','Получен ответ',last_reply56)

def brain_ready():
    return (not testing54 and s.get('gemma_enabled',True) and
            time.monotonic()>=brain_retry_at and not (brain_task and brain_task.is_alive()) and not prayer_pending)

def launch_brain(worker,timeout):
    global brain_task,brain_transport
    s['ai_stats']['requests']+=1
    brain_transport=GemmaTransport(timeout)
    brain_task=threading.Thread(target=worker,args=(brain_transport,),daemon=True,name='Gemma-request')
    brain_task.start()

def gemma_info():
    enabled=s.get('gemma_enabled',True)
    status,message,checked=gemma_health
    if not enabled: status,message='disabled','Только правила'
    elif testing54: status,message='testing','Идёт тест в отдельном мире'
    elif brain_task and brain_task.is_alive(): status,message='thinking','Генерация в фоне; мир продолжает жить'
    elif checked and time.monotonic()-checked>15: status,message='checking','Статус устарел · запросы разрешены'
    elif time.monotonic()<brain_retry_at:
        status,message='retry','Повтор через '+str(max(0,math.ceil(brain_retry_at-time.monotonic())))+' с'
    if status=='ready':
        message='Сервер отвечает · генерация ещё не доказана'
        if generation52['error']: message='Сервер отвечает · сбой генерации: '+generation52['error']
        elif generation52['success']: message='Gemma ответила за '+str(generation52['seconds'])+' с'
    if status=='offline' and last_reply56:
        message=f'Проверка порта не прошла · последний ответ {int(time.monotonic()-last_reply56)} с назад'
    if failures59 and enabled and not testing54 and not (brain_task and brain_task.is_alive()):
        status='retry';message='Gemma не генерирует · проверка через '+str(max(0,math.ceil(brain_retry_at-time.monotonic())))+' с'
    if status=='retry' and generation52['error']: message+=' · '+generation52['error']
    return dict(status=status,message=message,enabled=enabled,failures59=failures59,checked=round(max(0,time.monotonic()-checked),1) if checked else None,
                generated=generation52['success'],generation_error=generation52['error'],probe=probe52)

def start_probe52():
    global probe52
    probe52='Проверяю генерацию…'
    def probe(transport):
        global probe52
        try:
            data=dict(messages=[dict(role='user',content='Ответь одним словом: готова.')],max_tokens=12,temperature=0,stream=False,chat_template_kwargs={'enable_thinking':False})
            reply=transport.request(data)['choices'][0]['message']['content'].strip()
            with lock: probe52='Ответ Gemma: '+reply[:120]
        except Exception as exc:
            with lock: probe52='Нет генерации: '+str(exc)[:100]
    launch_brain(probe,30)

def gemma_label():
    info=gemma_info()
    return {'testing':'Тест Gemma','ready':'Gemma доступна','thinking':'Gemma думает в фоне','retry':'Gemma · повтор позже','disabled':'Без ИИ · правила','loading':'Gemma загружается · правила','offline':'Проверка связи не прошла','checking':'Проверка Gemma · правила'}.get(info['status'],'Правила')

def record_error(exc):
    try:
        line=time.strftime('%Y-%m-%d %H:%M:%S')+' · ход '+str(s.get('turn'))+' · '+str(exc)+'\n'+traceback.format_exc()+'\n'
        path=Path.home()/'.nova_world_errors.log'
        if path.exists() and path.stat().st_size>128000: path.unlink()
        with path.open('a',encoding='utf-8') as f: f.write(line)
        print(line,flush=True)
    except OSError: pass




class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


local_http = urllib.request.build_opener(urllib.request.ProxyHandler({}), LocalOnly())
places = {
    "forest": (100, 100),
    "mill": (280, 100),
    "market": (150, 310),
    "farm": (460, 90),
    "site": (460, 290),
}
regions = {
    'river': ('Река', 115, 490, 'food', 12),
    'mountain': ('Горы', 470, 480, 'ore', 8),
    'ruins': ('Руины', 460, 620, 'knowledge', 3),
    'wild': ('Дикий лес', 120, 625, 'wood', 12),
}
places.update({"home"+str(i):(x,y+18) for i,(x,y) in enumerate([(460,290),(345,285),(230,250),(480,205)])})
places.update({k:(v[1],v[2]) for k,v in regions.items()})
places["school"]=(290,323)
places.update(yard=(383,199),storehouse=(206,190))
roles = [
    ("Торен", "лесоруб"),
    ("Марина", "торговец"),
    ("Лина", "фермер"),
    ("Савр", "строитель"),
]
profiles = {
    "лесоруб": "Трудолюбивый Торен. Добывай ресурсы для текущих нужд поселения. Доставляй древесину, заботься о здоровье.",
    "торговец": "Предприимчивый Мирен. Хочешь развить рынок. Перерабатывай брёвна для строительства, не ешь без голода.",
    "фермер": "Заботливая Лина. Хочешь обеспечить поселение едой. Не забывай есть и отдыхать.",
    "строитель": "Практичный Савр. Строй необходимые дома и ремонтируй сооружения. Забирай доски и доставляй на стройку.",
}


old_profiles57=profiles.copy()
profiles={k:v.split('. ',1)[-1] if k in ('лесоруб','фермер','строитель','торговец') else v for k,v in profiles.items()}

def fresh():
    return dict(
        fence=0, gate=False, gate_closed=False, damage=0, threat=0, watch=0, fire=0, lost=0, defense=False,
        trees=30,
        wood=0,
        boards=0,
        food=12,
        houses=0,
        progress=0,
        turn=0,
        log=[],
        people=[
            dict(
                name=n, sex={"Торен":"m","Марина":"f","Лина":"f","Савр":"m"}[n],
                role=r,
                profile=profiles[r],
                coins=3,
                hunger=40,
                energy=100,
                memory=[],
                x=150,
                y=310,
                carry=0,
                action="ожидает",
                target=None,
            )
            for n, r in roles
        ],
    )


# Отдельный файл для новой версии. Если файл повреждён, не подменяем его пустым миром.
styles = {
    "careful": ("Осторожность", 76, 55),
    "steady": ("Баланс", 48, 60),
    "driven": ("Упорство", 28, 70),
}


NAMES57={
'm':'Леон Иван Павел Артём Борис Антон Лев Глеб Илья Олег Максим Виктор Денис Роман Сергей Андрей Пётр Фёдор Назар Егор Данил Тимофей Василий Никита Алексей Марк Кирилл Михаил Александр Ярослав Матвей Дмитрий'.split(),
'f':'София Марина Ольга Анна Елена Ирина Вера Алиса Алёна Варвара Дарья Мария Светлана Ева Нина Зоя Наталья Татьяна Юлия Лилия Оксана Людмила Алина Ксения Вика Яна Лидия Инна Елизавета Полина Арина Милана'.split()}
def child_name(i,sex,world=None,preferred=None):
    w=s if world is None else world
    taken={q['name'].casefold() for q in w['people']+[w.get('candidate')] if q}
    pool=NAMES57[sex]
    start=i%len(pool)
    return next(x for x in [preferred]+pool[start:]+pool[:start] if x and x.casefold() not in taken)

def identities57(w):
    replacements={('Мирен','f'):'Марина',('Лина','m'):'Леон',('Савр','f'):'София',('Торен','f'):'Татьяна'}
    for p in w['people']+[w.get('candidate')]:
        if not p: continue
        name=p['name']
        key=(name,p['sex'])
        if key in replacements or re.fullmatch(r'(Арен|Эрик|Радан|Лев|Нор|Тим|Эли|Мира|Руна|Ника|Ада|Лея) \d+',name):
            p['previous57']=name
            p['name']=child_name(p['id'],p['sex'],w,replacements.get(key))
        if p.get('profile') in old_profiles57.values() or p.get('profile')=='Практичный Савр. Развивай поселение, строй нужные дома и ремонтируй сооружения.':
            p['profile']=profiles.get(p['role'],p['profile'])
    byid={q['id']:q for q in w['people']}
    for q in w['people']:
        baby=q.get('pregnancy52')
        if baby and baby['father'] in byid: baby['name']=byid[baby['father']]['name']

# Each recipe has a genuine, bounded simulation effect. Prerequisites are
# technology IDs, never text supplied by a model.
TECH = {
 'seed': ('Зерновая сеялка','Земледелие','фермер','wood',3,(),'+1 еда за сбор урожая','доп. еды'),
 'irrigation': ('Орошение полей','Земледелие','фермер','boards',5,('seed',),'+1 еда за сбор урожая','доп. еды'),
 'store': ('Защищённый амбар','Снабжение','строитель','boards',4,(),'-1 еда при проникновении волков к запасам','еды сохранено'),
 'saw': ('Улучшенная пила','Ремёсла','торговец','iron',2,(),'+1 доска за распил','доп. досок'),
 'cart': ('Тележка для досок','Ремёсла','строитель','boards',4,(),'+2 доски за перенос (макс. 6)','доп. досок перенесено'),
 'axe': ('Железный топор','Ремёсла','лесоруб','iron',2,(),'+1 бревно за рубку','доп. брёвен'),
 'mine': ('Горные инструменты','Ремёсла','лесоруб','iron',2,('axe',),'+1 руда за успешный поиск, в пределах залежей','доп. руды'),
 'water': ('Очистка питьевой воды','Здоровье','торговец','boards',4,(),'Риск болезни: 2,5% → 1,5% в сутки','болезней предотвращено'),
 'sanitation': ('Система утилизации отходов','Здоровье','строитель','boards',5,('water',),'Риск болезни: 1,5% → 1% в сутки','болезней предотвращено'),
 'clinic': ('Лекарский набор','Здоровье','торговец','wood',3,('water',),'+2 здоровья при естественном восстановлении','доп. здоровья'),
 'books': ('Учебные пособия','Образование','торговец','boards',3,(),'+1 грамотность за учебное действие','доп. грамотности'),
 'watch': ('Пост наблюдения','Защита','строитель','boards',5,(),'Дежурство длится дольше на полсмены','доп. ходов охраны'),
 'reinforce': ('Усиленные опоры забора','Защита','строитель','boards',6,('watch',),'25% шанс предотвратить повреждение ограды','повреждений предотвращено'),
 'wheel_mill52': ('Водяная лесопилка','Механизация','строитель','boards',8,('cart','saw'),'+1 доска за распил','доп. досок'),
 'records52': ('Общинный архив','Общество','торговец','boards',6,('books','water'),'+1 к грамотности на уроке','доп. грамотности'),
 'lamps52': ('Уличное освещение','Инфраструктура','торговец','iron',4,('wheel_mill52','records52'),'+2 игровых часа к защите костром','доп. часов света'),
 'rune52': ('Рунический фонарь','Магия','торговец','knowledge',5,('books','lamps52'),'+1 игровой час к защите костром','доп. часов света'),
}
TECH_LEGACY = {
 'железный топор':'axe','сеялка для редких культур':'seed','система очистки воды':'water',
 'система фильтрации воды из почвы':'water','система очистки питьевой воды':'water',
 'система утилизации отходов':'sanitation','система орошения':'irrigation',
}
def tech_recipe(k):
    name,branch,role,material,cost,req,benefit,unit=TECH[k]
    effect='food' if k in ('seed','irrigation') else 'defense' if k in ('watch','reinforce') else 'knowledge'
    return dict(tech_id=k,item=name,branch=branch,profession=role,task='Изготовить: '+name,material=material,cost=cost,effect=effect,benefit=benefit,unit=unit)
def migrate_tech(w):
    w.setdefault('tech_usage',{})
    w.setdefault('tech_rejected',{})
    w.setdefault('tech_last_rule_day',w['day'])
    if w.get('tech_schema')==1: return
    seen=set()
    for d in w['projects']:
        original=d.get('item','')
        k=next((k for k,v in TECH.items() if v[0].casefold()==original.casefold()),None) or TECH_LEGACY.get(original.casefold())
        if d.get('done') and k and k not in seen:
            # Historic costs, names and progress stay intact; only the effect is corrected.
            r=tech_recipe(k)
            d.update({a:r[a] for a in ('tech_id','branch','effect','benefit','unit')})
            seen.add(k)
        else:
            if not d.get('done') and d.get('progress',0):
                w[d['material']]+=d['cost']
            d.update(done=True,archived=True,effect='legacy',branch='Архив',benefit='Старый проект; проверенного эффекта нет')
        d.pop('evaluation',None)
    for e in w.get('evaluations',[]): e['legacy']=True
    w['tech_schema']=1
    w['council_cycle']=dict(stage=0,idea='',proposal=None,feedback='',attempts=0)
    w['council_notes']={}
    if w['projects']:
        w['log'].insert(0,'Технологии · старые записи сохранены; ошибочные эффекты отключены, оплаченные незавершённые проекты возвращены в запас')
# Every material has a source, unit mass and a destination. AI text never executes.
FIELD58={'рыбак':'Рыба','травник':'Травы','грибник':'Грибы','ягодник':'Ягоды'}
FOODS58=('Рыба','Грибы','Ягоды')
MASS58={'Брёвна':8,'Доски':4,'Еда':1,'Камень':3,'Руда':4,'Знания':0,'Смола':1,'Травы':0.5,'Клей':1}
SITES58={'Рыба':('river','Удочка'),'Травы':('forest','Нож'),'Грибы':('wild','Нож'),'Ягоды':('forest',''),'Камень':('mountain',''),'Смола':('forest','Нож')}
REC58={'Нож':{'Камень':1},'Удочка':{'Брёвна':1},'Топор':{'Камень':2,'Брёвна':1},'Клей':{'Смола':2},'Пресс':{'Брёвна':2,'Доски':4,'Клей':1}}
BASE58={'Брёвна':'wood','Доски':'boards','Еда':'food','Руда':'ore','Железо':'iron','Знания':'knowledge'}
def stage58(p):
    a=p['age']
    return 'Старость' if a>=65 else 'Зрелость' if a>=40 else 'Взрослая жизнь' if a>=16 else 'Ученичество' if a>=12 else 'Детство' if a>=7 else 'Под присмотром'
def bio58(p,what,day):
    lines=p.setdefault('bio58',[])
    lines.append(f"День {day+1} · {p['age']} лет · {what}")
    if len(lines)>48: del lines[1]
def migrate58(w,old):
    if w.get('world58'): return
    w.update(world58=True,origin53=str(old) if old else 'Новый мир',stock58={},known58={},ideas58={},focus58='Клей',frame58=False,
             wild58={k:12 for k in SITES58},next_plan=0,plans56=0,assigned56=0,body57=0,director_diag='Жду план Нова')
    w.pop('director',None)
    for q in w['people']: bio58(q,stage58(q)+' · '+q['role'],w['day'])
def capacity58(p,cost=0):
    age=p['age']
    base=0 if age<7 else 4 if age<12 else 8 if age<16 else 16 if age>=65 else 24
    if not base: return 0
    return max(min(base,8),int(base*min(1,max(0,p['health'])/90)*(.6+.004*max(0,p['energy']-cost))))+(8 if age>=16 and tech_active('cart') else 0)
def unit58(k): return MASS58.get(k,1)
def pack58(p):
    e=s['expedition']
    if e and e['id']==p['id'] and e['cargo']:
        k={'wood':'Брёвна','ore':'Руда','food':'Еда','knowledge':'Знания'}[regions[e['region']][3]]
        n=e['cargo']
    else:
        k=p.get('parcel58') or {'лесоруб':'Брёвна','фермер':'Еда','строитель':'Доски'}.get(p.get('cargo_role',p['role']),'')
        n=p['carry']
    return dict(title=k if n else 'Без груза',units=n,mass=n*unit58(k),limit=capacity58(p))
def qty58(k): return s[BASE58[k]] if k in BASE58 else s['stock58'].get(k,0)
def add58(k,n):
    if qty58(k)+n<0: raise ValueError('Недостаточно · '+k)
    if k in BASE58: s[BASE58[k]]+=n
    else: s['stock58'][k]=qty58(k)+n
def known58(k,p):
    if k not in s['known58']:
        s['known58'][k]=dict(day=s['day']+1,name=p['name'])
        note('Открытие · '+k+' · '+p['name']);bio58(p,'Открытие · '+k,s['day'])
def sites58():
    return dict(SITES58,**{k:(v['place'],v['tool']) for k,v in s['ideas58'].items()})
def binder58(use='каркас дома'):
    return next((k for k,d in s['ideas58'].items() if qty58(k) and d.get('purpose','каркас дома')==use),'Клей')
def frame_needed58(): return (not s['done'] or s['expand']) and not s['frame58']
def recipe58(k):
    if k=='Каркас':
        return {'Брёвна':6,**({binder58():1} if s['houses'] else {})}
    if k=='Пресс':return {'Брёвна':2,'Доски':4,binder58('изготовление пресса'):1}
    return REC58.get(k,{})
def ready58(k):
    return all(qty58(x)>=n for x,n in recipe58(k).items()) and (k!='Каркас' or qty58('Топор'))
def supply58(k):
    return qty58(k)+sum(q['carry'] for q in s['people'] if q.get('parcel58')==k)
def chain58(k):
    if k=='Каркас' and not qty58('Топор'):return chain58('Топор')
    for x,n in recipe58(k).items():
        if qty58(x)<n:
            if x in BASE58: return 'нужно '+x+' ×'+str(n)
            if supply58(x)>=n:return 'в пути · '+x
            return chain58(x)
    if k in sites58():
        place,tool=sites58()[k]
        if tool and not qty58(tool):return chain58(tool)
        if k not in s['known58']:return 'искать:'+k
        if s['wild58'][k]<1:return 'истощено · '+k
        return 'добыть:'+k
    return 'создать:'+k
def target58():
    if frame_needed58():
        if s['houses'] and not qty58(binder58()) and s['focus58'] in s['ideas58'] and s['ideas58'][s['focus58']].get('purpose','каркас дома')=='каркас дома' and qty58('Топор') and s['wood']>=6:
            return s['focus58']
        return 'Каркас'
    k=s['focus58']
    if k in s['ideas58'] and qty58(k) and s['ideas58'][k].get('purpose')=='изготовление пресса' and not qty58('Пресс'):return 'Пресс'
    if k in FOODS58 and stock50('food')>=reserve50()['food']:return ''
    if k in sites58() and supply58(k)<(4 if k in FOODS58 else 2):return k
    if k in REC58 and not qty58(k):return k
    for pending in s['ideas58']:
        if not supply58(pending) and not s['ideas58'][pending].get('sampled59'):return pending
    return ''
def families59():
    lines=[];seen=set()
    # The council receives only the first family line. Surface a concrete shortage.
    for group,_,message in family_options61():
        seen.add(group[0]['id'])
        lines.append(message)
    for p in s['people']:
        b=p.get('pregnancy52')
        if b:
            seen.add(p['id'])
            lines.append(f"{p['name']} и {b['name']} · до рождения {max(0,b['due']-s['day'])} дн.")
    for p,q in fertile_pairs():
        if p['id'] not in seen:
            block=birth_block(p,q)
            ready=f"Условия выполнены · шанс {s['birth_rate']}% за 28 дней"
            if not block and wolves_held_outside61():
                ready+=' · Волки снаружи, защита держится'
            lines.append(p['name']+' и '+q['name']+' · '+(block or ready))
    for p in s['people']:
        if p.get('partner') is not None and p['id']<p['partner'] and not any(p['id'] in [a['id'],b['id']] for a,b in fertile_pairs()):
            q=next((q for q in s['people'] if q['id']==p['partner']),None)
            if q and not p.get('pregnancy52') and not q.get('pregnancy52'):lines.append(p['name']+' и '+q['name']+' · вне возраста планирования семьи')
    return lines or [demographic()['explanation']]
def candidates59():
    # Never remove the last worker in a trade or interrupt a delivery or an appointment.
    return [q for q in adults() if q['role'] in ROLES[:4] and q.get('specialty') not in ('лекарь','учитель') and sum(p['role']==q['role'] for p in adults())>1 and not q.get('caregiver') and not q['carry'] and not q.get('training59') and not any(not d['done'] and d['id']==q['id'] for d in s['projects']) and q['id']!=(s.get('expedition') or {}).get('id') and q['health']>=65 and not (q['role']=='фермер' and s['food']<3*len(s['people']))]
def lessons59():
    if any(p.get('training59') for p in adults()) or not candidates59():return ['сохранить']
    return ['сохранить']+[r for r in FIELD58 if not any(p['role']==r for p in adults())]
def train59(role,job,plan):
    if role=='сохранить':return
    pool=[p for p in candidates59() if p['id']!=job.get('direct57') and p['id'] in job['ids'] and p.get('order') not in ('проект','лечение','охрана')]
    if not pool or role not in lessons59():
        plan['fixes'].append('Переобучение отложено · нет свободного дублёра');return
    p=max(pool,key=lambda q:(q.get('dream')==role,q.get('idle50',0),q['skill'].get(role,0)))
    p['training59']=dict(role=role,n=0)
    bio58(p,'Начало обучения · '+role,s['day'])
    plan['training59']=p['name']+' → '+role
    note('Нова · обучение · '+plan['training59'])
def lesson59(p):
    d=p['training59'];r=d['role'];d['n']+=1
    p['skill'][r]=min(100,p['skill'].get(r,0)+2)
    if d['n']<2:return 'Обучение · '+r+' · 1/2'
    del p['training59']
    if sum(q['role']==p['role'] for q in adults())<=1:
        return 'Резервный навык · '+r+' · некому заменить'
    p.update(role=r,specialty=r,order='промысел',order_source52='По плану')
    p['stamp']=list(signature(p));bio58(p,'Новое ремесло · '+r,s['day'])
    return 'Освоено · '+r
def shortage59():
    return s['iron']<4 and s['done'] and (s['ore']>=2 or s['regions']['mountain']['remaining']>0)
HOUSE_STEP61 = 'Начать жильё'

def menu59():
    choices=[]
    housing=housing_plan61()
    if housing:
        choices.append(HOUSE_STEP61)
    if shortage59():
        if s['ore']<2:choices.append('Добыть руду')
        choices.append('Выплавить железо')
    if s['done'] and not s['school'] and not s['community_build'] and not s['expand'] and not need_housing() and s['boards']>=8:choices.append('Построить школу')
    if need() or s['boards']<reserve50()['boards']:choices.append('Распилить брёвна')
    if stock50('wood')<reserve50()['wood']:choices.append('Привезти брёвна')
    if stock50('food')<reserve50()['food']:choices.append('Доставить еду')
    if construction_need() or (housing and housing[0]=='third_floor'):choices.append('Строить')
    return choices+['Получить материал','По профессии']
def task59():
    return next(iter(s.get('queue59',[])),'') if director_live() else ''
def assign59(plan,steps,roof_offer=None):
    seq=list(dict.fromkeys(x for x in steps if x!='По профессии'))
    if roof_offer is not None and {'Строить',HOUSE_STEP61}<=set(seq):
        if seq.index('Строить')<seq.index(HOUSE_STEP61):
            seq.remove(HOUSE_STEP61)
            seq.insert(seq.index('Строить'),HOUSE_STEP61)
    if 'Выплавить железо' in seq and s['ore']<2:
        seq=[x for x in seq if x!='Добыть руду']
        seq.insert(seq.index('Выплавить железо'),'Добыть руду')
    if 'Получить материал' in seq and not target58():seq.remove('Получить материал')
    if s.get('queue59'):
        plan['previous59']=s['queue59'][:]
    s['queue59']=seq[:];plan['steps59']=seq[:]
    if not seq:return
    direct59(plan,roof_offer=roof_offer)
def direct59(plan,roof_offer=None):
    seq=s['queue59']
    while seq and seq[0]==HOUSE_STEP61:
        if s['expand'] or (s['community_build'] or {}).get('kind')=='floor':
            record_step59('Проект жилья уже открыт')
        elif roof_offer is not None and housing_plan61()!=('third_floor',roof_offer):
            changed=(third_floor_block62() if third_floor_site61() is not None else '') or 'условия стройки изменились'
            # The offered build step followed this roof. Drop it only
            # when no existing construction can use it independently.
            if len(seq)>1 and seq[1]=='Строить' and not construction_need() and not s['community_build']:
                del seq[1]
            record_step59('Третий этаж отложен · '+changed)
        elif not housing_plan61():
            if third_floor_site61() is not None:
                changed=third_floor_block62() or 'условия стройки изменились'
                if len(seq)>1 and seq[1]=='Строить' and not construction_need() and not s['community_build']:
                    del seq[1]
                record_step59('Третий этаж отложен · '+changed)
            elif at_housing_footprint62():
                record_step59('Пропуск · нет подходящей стройки; проверяем свободное жильё')
            else:
                record_step59('Пропуск · жильё больше не требуется или достигнут предел')
        elif s['community_build']:
            # Previous construction finishes before opening another site.
            return
        else:
            start_housing61(housing_plan61(), 'Gemma')
            record_step59('Открыт проект жилья · '+housing_requirements61())
    if not seq:return
    role={'Добыть руду':'разведка','Выплавить железо':'плавка','Доставить еду':'снабжение','Привезти брёвна':'древесина','Распилить брёвна':'доски','Строить':'строительство'}.get(seq[0])
    if seq[0]=='Построить школу' and not s['school'] and not s['community_build'] and not s['expand'] and not need_housing() and s['boards']>=8 and s['food']>=2*len(s['people']):
        s['community_build']=dict(kind='school',cost=8,progress=0)
        note('Нова · заложена школа')
        role='строительство'
    if role:
        eligible=[p for p in adults() if p.get('round')==plan['id'] and p.get('order_source52')!='Gemma' and not p.get('training59') and not p['carry'] and role in choices_for(p) and p.get('order') not in ('проект','лечение','охрана')]
        if eligible:
            q=max(eligible,key=lambda p:(p.get('idle50',0),p['energy']))
            q.update(order=role,order_source52='Шаг плана')
def record_step59(result):
    step=s['queue59'].pop(0)
    s['last59']=step+' · '+result
    note('План Нова · '+s['last59'])
    audit_exchange(dict(event='step59',id=s['director']['id']),dict(step=step,result=result),0,None)
def finish59(result):
    record_step59(result)
    direct59(s['director'])
def progress59(p,a,result,before):
    if a=='wait':
        result='Простой · '+(p.get('blocked51') or 'нет доступной работы')
    if a not in ('rest','social','day_off','eat','care','play'):
        p['feedback59']=result[:72]
    t=task59()
    if not t:return
    ok={'Добыть руду':s['ore']>=2,'Выплавить железо':a=='smelt','Построить школу':s['school'],'Привезти брёвна':a=='deliver','Распилить брёвна':a=='saw','Строить':a=='build','Доставить еду':a in ('supply','unload58') and s['food']>before['food'],'Получить материал':qty58(s['focus58'])>0 if s['focus58'] in sites58() or s['focus58'] in REC58 else False}
    previous=before.get('community_build') or {}
    if t=='Строить' and previous.get('kind')=='floor' and previous.get('level')==3:
        ok[t]=a=='build' and s['house_levels'][previous['home']]==3
    if ok.get(t):finish59(p['name']+' · '+result)
    elif t=='Добыть руду' and not s['regions']['mountain']['remaining'] and not s['expedition']:
        finish59('Жила исчерпана · нужна разведка')
def explore59(job,choice,ask,data):
    job['stage']='Уточнение изобретения'
    site='лес' if 'лес' in choice else 'горы'
    means=['нож','пресс'] if site=='лес' else ['пресс']
    uses=['каркас дома','изготовление пресса']
    if site=='горы' and not job['press59']:uses=['каркас дома']
    prompt='Ты Нова. Придумай новое природное связующее. Место — '+site+'. Название по-русски без кавычек. Не повторяй: '+job['avoid59']+'. Ответ: название | применение ('+', '.join(uses)+') | способ добычи ('+', '.join(means)+'). Без пояснений.'
    grammar='root ::= [А-Яа-яЁё] [А-Яа-яЁё -]{2,23} " | " '+alternatives(uses)+' " | " '+alternatives(means)
    try:
        raw=ask(dict(data,messages=[dict(role='user',content=prompt)],grammar=grammar,max_tokens=56))
        if not isinstance(raw,str) or raw.count('|')!=2:raise ValueError('Нужны название, применение и инструмент')
        name,use,tool=[x.strip() for x in raw.split('|')]
        name=' '.join(name.strip('«»" ').split()).capitalize()
        if not re.fullmatch('[А-ЯЁ][а-яё -]{1,22}[а-яё]',name) or use not in uses or tool not in means or name.casefold() in job['reserved59'] or (tool=='пресс' and use=='изготовление пресса' and not job['press59']):raise ValueError('Название занято или рецепт невыполним')
        job['idea59']=dict(name=name,tool=tool.capitalize(),purpose=use,place='forest' if site=='лес' else 'mountain')
    except Exception as e:
        if str(e)=='План отменён':raise
        job['idea_error59']=str(e)[:100] or 'нет ответа'
def choose59(job,choice,plan):
    if choice.startswith('Гипотеза'):
        d=job.get('idea59')
        if not d or d['name'] in sites58() or len(s['ideas58'])>=8:
            plan['fixes'].append('Гипотеза отложена · '+job.get('idea_error59','условия изменились'))
            s['idea_status59']=plan['fixes'][-1]
            return
        choice=d['name'];s['ideas58'][choice]=dict(d,plan=plan['id']);s['wild58'][choice]=6
        s['idea_status59']=choice+' · '+d['purpose']+' · '+d['tool']
        note('Идея Нова · '+s['idea_status59'])
    if choice=='По нужде':
        choice=next((k for k in s['ideas58'] if not qty58(k) and k not in s['known58']),None) or ('Клей' if not qty58('Клей') else 'Травы' if qty58('Травы')<3 else 'Запас есть')
    s['focus58']=choice
def display59():
    current=' → '.join(s['queue59']) if director_live() and s['queue59'] else 'По профессиям' if director_live() else 'Нет активного плана'
    trained=next((q['name']+' → '+q['training59']['role']+' '+str(q['training59']['n'])+'/2' for q in adults() if q.get('training59')), '')
    return ' · '.join(v for v in [current,trained,('Итог · '+s['last59']) if s.get('last59') else '',s.get('idea_status59','')] if v)

def work58(p):
    if p['age']<16 or p['carry'] or p['health']<55 or p['energy']<=35 or p['hunger']>=60 or s['threat']:return
    trade=FIELD58.get(p['role'])
    if trade in FOODS58 and stock50('food')>=reserve50()['food']: trade=None
    if trade=='Травы' and supply58(trade)>=5: trade=None
    target=target58()
    if trade and not frame_needed58():target=trade
    if not target:return
    if target in FOODS58 and stock50('food')>=reserve50()['food']:return
    act=chain58(target)
    if ':' not in act:return
    verb,k=act.split(':',1)
    if k=='Каркас' and p['role']!='строитель' and any(q['role']=='строитель' for q in adults()):return
    if not trade and k!='Каркас' and p['role'] not in ('торговец','строитель') and any(q['role'] in ('строитель','торговец') for q in adults()):return
    dest='site' if k=='Каркас' else 'mill' if verb=='создать' else sites58()[k][0]
    return ('field:'+act,verb.capitalize()+' · '+k,dest)
# Shared rank labels are a presentation of existing scores, not new unlocks.
SKILL_RANKS61=((0,'Новичок'),(20,'Ученик'),(40,'Умелец'),(75,'Мастер'))

def routine_skill_gain61(p,key,raw_gain):
    # Consume the same work budget across bands. Splitting threshold crossings
    # makes both the ending score and the diminishing gain monotonic at ranks.
    old=p['skill'].get(key,0)
    if old>=100 or raw_gain<=0:
        return 0
    score=old
    budget=raw_gain
    bands=((SKILL_RANKS61[2][0],1.0),(SKILL_RANKS61[3][0],.75),(100,.5))
    if p['age']<16: bands=((100,1.0),)
    for end,rate in bands:
        if score>=end: continue
        cost=(end-score)/rate
        if budget<=cost:
            score+=budget*rate
            break
        score=end
        budget-=cost
    score=max(old,min(100,round(score,8)))
    p['skill'][key]=score
    return round(score-old,8)

def do58(p,a):
    if a=='unload58':
        k=p.pop('parcel58');n=p['carry'];p['carry']=0;p['cargo_role']=p['role']
        add58(k,n)
        if k in s['ideas58']:s['ideas58'][k]['sampled59']=True
        if k in FOODS58:s['food']+=n
        return 'Доставка · '+k+' +'+str(n)
    _,verb,k=a.split(':',2)
    if verb=='искать':
        known58(k,p)
        return 'Найден источник · '+k
    if verb=='добыть':
        n=min(3 if k in FOODS58 else 2,int(capacity58(p)//unit58(k)),s['wild58'][k])
        if n<1:raise ValueError('Нет доступного груза')
        s['wild58'][k]-=n
        p.update(parcel58=k,carry=n,cargo_role='добыча')
        skill=next((r for r,v in FIELD58.items() if v==k),'собиратель')
        routine_skill_gain61(p,skill,1)
        return 'Добыча · '+k+' ×'+str(n)
    if not ready58(k):raise ValueError('Не хватает материалов')
    for x,n in recipe58(k).items():add58(x,-n)
    if k=='Каркас':s['frame58']=True
    else:add58(k,1)
    known58(k,p)
    return 'Изготовлено · '+k
def pantry58():
    # Wild foods are included in the food total, never added twice.
    excess=sum(qty58(k) for k in FOODS58)-s['food']
    for k in FOODS58:
        if excess<=0:break
        n=min(excess,qty58(k));add58(k,-n);excess-=n
def brief58():
    t=target58()
    if s['done'] and not s['expand']:return f"Домов {s['houses']} · школа {'есть' if s['school'] else 'нет'} · руда {s['ore']} · железо {s['iron']} · "+(chain58(t) if t else 'материалы в запасе')
    return ('Дом · '+('каркас готов' if s['frame58'] else 'топор, 6 брёвен'+(', связующее' if s['houses'] else ''))+f" · доски {s['progress']}/12"+
            ' · поиск Нова — '+s['focus58']+' · '+(chain58(t) if t else 'цель обеспечена'))
def db58():
    rows=[]
    for k in list(BASE58)+list(s['known58']):
        site,tool=sites58().get(k,('',''))
        via={'forest':'лес','river':'река','wild':'дикий лес','mountain':'горы'}.get(site,'')
        if k in REC58:via=', '.join(x+' ×'+str(n) for x,n in REC58[k].items())
        if site:via+=' · '+(tool or 'вручную')+' · в природе '+str(s['wild58'][k])
        if k in FOODS58:via+=' · входит в еду'
        if k in s['ideas58']:via+=' · '+s['ideas58'][k].get('purpose','каркас дома')
        if k=='Каркас':continue
        rows.append(f"{k} ×{qty58(k)}"+(' · '+via if via else ''))
    return rows

def validate_saved_homes62(world):
    # A split household and an unassigned resident are valid saved states.
    # Do not call allocation to repair a corrupt map: it would also move
    # legitimate households and might disguise invalid authored state.
    levels=world['house_levels']
    if type(world['houses']) is not int or not 0<=world['houses']<=4 or len(levels)!=world['houses']:
        raise ValueError('Сохранение жилья повреждено: список домов не соответствует их числу. Сохранение не изменено.')
    if any(type(level) is not int or level not in (1,2,3) for level in levels):
        raise ValueError('Сохранение жилья повреждено: неизвестный уровень дома. Сохранение не изменено.')
    used=[0]*len(levels)
    for resident in world['people']:
        index=resident.get('home')
        if index is None:
            continue
        if type(index) is not int or not 0<=index<len(levels):
            raise ValueError(f"Сохранение жилья повреждено: неверный адрес жителя № {resident['id']}. Сохранение не изменено.")
        used[index]+=1+bool(resident.get('pregnancy52'))
    for index,level in enumerate(levels):
        if used[index]>{1:4,2:6,3:8}[level]:
            raise ValueError(f'Сохранение жилья повреждено: дом № {index+1} переполнен. Сохранение не изменено.')

def load(reset=False, source=None, *, with_origin=False):
    old = next(
        (
            P.with_name(".nova_world_" + v + ".json")
            for v in ("v51_mind","v501_mind","v50_mind","v49_mind","v48_mind","v47_mind","v46_mind","v45_mind", "v44_mind", "v43_mind", "v42_mind", "v41_time", "v40_technology", "v39_society", "v38_cinema", "v37", "v36", "v35", "v34", "v33", "v32", "v31", "v30", "v29", "v28", "v27", "v26", "v25", "v24", "v23", "v22", "v21", "v20", "v19", "v18", "v17", "v16", "v15", "v14", "v13", "v12", "v11", "v10", "v09", "v08", "v07", "v06", "v05", "v051", "v04", "test")
            if P.with_name(".nova_world_" + v + ".json").is_file()
        ),
        None,
    )
    base = fresh()
    previous=[d/'.nova_world_v52_mind.json' for d in (Path.home(),Path.home()/'nova-v52-test')]
    old=max((p for p in previous if p.is_file()),key=lambda p:p.stat().st_mtime,default=old)
    if P.with_name('.nova_world_v53_mind.json').is_file(): old=P.with_name('.nova_world_v53_mind.json')
    if P.with_name('.nova_world_v54_mind.json').is_file(): old=P.with_name('.nova_world_v54_mind.json')
    if P.with_name('.nova_world_v55_mind.json').is_file(): old=P.with_name('.nova_world_v55_mind.json')
    if P.with_name('.nova_world_v56_mind.json').is_file(): old=P.with_name('.nova_world_v56_mind.json')
    if P.with_name('.nova_world_v57_mind.json').is_file(): old=P.with_name('.nova_world_v57_mind.json')
    if P.with_name('.nova_world_v58_mind.json').is_file(): old=P.with_name('.nova_world_v58_mind.json')
    if P.with_name('.nova_world_v59_mind.json').is_file(): old=P.with_name('.nova_world_v59_mind.json')
    # New world writes only to P. 0.61 takes precedence over the old 0.60
    # fallback, but once P exists nothing implicitly imports either again.
    legacy60=P.with_name('.nova_world_v60_mind.json')
    legacy61=P.with_name('.nova_world_v61_mind.json')
    if legacy60.is_file(): old=legacy60
    if legacy61.is_file(): old=legacy61
    if P.is_symlink():
        raise ValueError('Сохранение 0.62 не должно быть символьной ссылкой.')
    if P.exists(): old=P
    if reset: old = None
    if source is not None: old=source
    w = json.loads(old.read_text(encoding="utf-8")) if old else base
    is_v33='age_clock' in w
    for k, v in base.items():
        w.setdefault(k, v)
    for i, p in enumerate(w["people"]):
        for k, v in base["people"][i%4].items():
            p.setdefault(k, v)
        p.setdefault("style", ("steady", "steady", "careful", "driven")[i%4])
        p.setdefault(
            "where",
            min(
                places,
                key=lambda d: math.hypot(places[d][0] - p["x"], places[d][1] - p["y"]),
            ),
        )
        p["target"] = None
        if not old:
            p["where"] = ("forest", "market", "farm", "site")[i]
            p["x"], p["y"] = places[p["where"]]
    w.setdefault("done", bool(w["houses"] and not w["progress"]))
    if w['done']:
        for p in w['people']:
            if p.get('profile') == 'Практичный Савр. Хочешь построить первый дом. Забирай доски и доставляй на стройку.':
                p['profile'] = 'Практичный Савр. Развивай поселение, строй нужные дома и ремонтируй сооружения.' 
    for p in w['people']:
        if w['done'] and p.get('profile') in ('Трудолюбивый Торен. Хочешь построить дом. Добывай и доставляй древесину, заботься о здоровье.', 'Трудолюбивый Торен. Хочешь построить первый дом. Добывай и доставляй древесину, заботься о здоровье.'):
            p['profile']=profiles['лесоруб']
    w.setdefault('iron',0)
    w.setdefault("request", False)
    w.setdefault("reply", "")
    w.setdefault("deferred", False)
    w.setdefault("asked", 0)
    if old and old != P:
        w["log"].insert(0, "Мир и память перенесены из " + old.name)
    w.setdefault("dead", [])
    w.setdefault("births", 0)
    w.setdefault("day", 0)
    w.setdefault("next_id", len(w["people"]))
    w.setdefault("expand", False)
    w["reply"] = ""
    for i,p in enumerate(w["people"]):
        p.setdefault("id", i); p.setdefault("age", 22+i*3); p.setdefault("health",100)
        p.setdefault("skill", {});
        if p.get('age',18)<16: p['skill']={k:min(v,100) for k,v in p['skill'].items()}
        p.setdefault("parents", []); p.setdefault("partner", None)
        p.setdefault("birth_day", -10)
        p.setdefault("cargo_role", p["role"])
    w.setdefault("projects", []); w.setdefault("items", {}); w.setdefault("architect_log", []); w.setdefault("architect_turn", -24)
    for d in w['projects']:
        d.setdefault('progress', 3 if d['done'] else 0)
        d.setdefault('goal', d['task'])
    w.setdefault("architect_profile", "Развивай поселение постепенно. Сначала устраняй дефицит еды, жилья и защиты. Учитывай ошибки и навыки жителей.")
    w.setdefault("speed", 1)
    w.setdefault('age_speed', 1)
    if not old: w['age_speed'] = 1
    w.setdefault('birth_rate', 5)
    w.setdefault('gemma_enabled', True)
    w.setdefault('council_profiles', {'Архитектор':'Планируй жильё и запасы на несколько лет.', 'Критик':'Проверяй пользу, повторения и стоимость.', 'Управляющий':'Защищай снабжение и распределяй труд.', 'Исследователь':'Предлагай доступные технологии.'})
    w.setdefault('council_notes', {})
    w.setdefault('council_cycle', {'stage':0,'idea':'','proposal':None,'feedback':''})
    w.setdefault('council_serial', 0)
    w.setdefault('council_memory', [])
    w.setdefault('production', {'farm_actions':0,'farm_units':0,'delivered':0})
    w.setdefault('evaluations', [])
    if not w['council_cycle'].get('project_id') or 'номер проекта' in w['council_cycle'].get('feedback','').lower():
        w['council_cycle'] = dict(stage=0, idea='', proposal=None, feedback='', attempts=0)
        w['council_notes'] = {}
    w.setdefault('history', [])
    w.setdefault('demographic_memory', [])
    w.setdefault('survival_plan', {})
    w.setdefault('survival_review', -1000)
    w.setdefault('age_clock', w['day'] * max(1, w['age_speed']) % 12)
    w.setdefault('world_year', w['day'] // 12)
    w['next_id']=max([w['next_id']]+[q.get('id',-1)+1 for q in w['people']+w['dead']])
    for q in w['people']:
        # Old saves may carry stale cargo_role after a career change; old cargo
        # was always produced by the current base profession.
        if old and not is_v33 and q.get('carry'): q['cargo_role']=q['role']
        q.setdefault('last_birth_year', w['world_year']-max(0,w['day']-q['birth_day'])*w['age_speed']/12)
        q.setdefault('care_day', -1)
    for p in w['people']:
        if p['name'].startswith('Житель '): p['name']=child_name(p['id'],p['sex'],w)
    w.setdefault('regions', {k:dict(found=False, remaining=v[4]) for k,v in regions.items()})
    w.setdefault('expedition', None)
    w.setdefault('ore', 0); w.setdefault('knowledge', 0)
    w.setdefault('expedition_turn', w['turn']-96)
    if old and old != P and 'JSONDecodeError' in str(w['council_cycle']):
        w['council_cycle']=dict(stage=0,idea='',proposal=None,feedback='',attempts=0,diagnostic='Новый протокол ответов; старый оборванный запрос сброшен')
        w['council_notes']={}
        w['architect_turn']=w['turn']-16
    w.setdefault('day_length',max(32,len(w['people'])*8))
    w.setdefault('day_tick',int(w['turn']%32*w['day_length']/32))
    w.setdefault('house_levels',[1]*w['houses'])
    w['house_levels']=(w['house_levels']+[1]*w['houses'])[:w['houses']]
    w.setdefault('community_build',None)
    w.setdefault('school',False)
    w.setdefault('elder',None)
    w.setdefault('election',{})
    w.setdefault('candidate',None)
    w.setdefault('last_arrival_day',w['day']-6)
    w.setdefault('migration_log',[])
    w.setdefault('community_stats',dict(lessons=0,help=0,visits=0,days_off=0,accepted=0,declined=0,upgrades=0))
    if w['speed'] not in (.25,.5,1,2,4,5,10): w['speed']=1
    for q in w['people']:
        q.setdefault('aptitude',q['id']%4)
        q.setdefault('social',{})
        q.setdefault('last_meal','')
        q.setdefault('last_social_day',-1)
        q.setdefault('aid',0)
        q.setdefault('last_day_off',-1)
    if w.get('candidate') and w['candidate'].get('status')=='thinking':
        w['candidate']['status']='waiting'
    migrate_tech(w)
    if not w.get('calendar41'):
        w['age_clock']=int(w['age_clock']*364/12)
        w['calendar41']=True
        w['speed']=1
    w['age_speed']=1
    w.setdefault('prayers',[])
    if not w.get('ruler48'):
        w.update(ruler48=True,direct=0,routine=0,next_plan=0,reviews=[])
        w.pop('director',None)
        for q in w['people']:
            for key in ('round','hits','order','outcome'): q.pop(key,None)
    if not w.get('ruler49'):
        w.update(ruler49=True,direct=0,routine=0,next_plan=0,goals49={},diary49=[],
                 counts49=dict(work=0,assigned=0,life=0),director_diag='Ожидание нового плана')
        w.pop('director',None)
        for q in w['people']:
            for key in ('round','hits','order','outcome'): q.pop(key,None)
    if not w.get('ruler50'):
        w.update(ruler50=True,sites50=[],direct=0,routine=0,next_plan=0,
                 counts49=dict(work=0,assigned=0,life=0),director_diag='Ожидание плана v0.62')
        w.pop('director',None)
        for q in w['people']:
            for key in ('round','hits','order','outcome'): q.pop(key,None)
    if not w.get('small_ctx501'):
        w.update(small_ctx501=True,next_plan=0,director_diag='Проверка связи с Gemma')
    if not w.get('ruler51'):
        w.update(ruler51=True,auto51=True,latency51=100,next_plan=0,ledger51=[],vision51={},journal51=[],
                 today51=dict(food=0,wood=0,boards=0,spent={},ticks=0,full=w['day_tick']==0),
                 director_diag='Ожидание решения Gemma')
        w.pop('director',None)
        for q in w['people']:
            for key in ('round','hits','order','outcome'): q.pop(key,None)
    w.setdefault('direct',0); w.setdefault('routine',0)
    w.setdefault('director_diag','Ожидание первого плана')
    w.setdefault('ai_stats',{})
    for key in ('requests','responses','errors','blessings','rules','ai_actions'): w['ai_stats'].setdefault(key,0)
    for q in w['people']:
        q.setdefault('age_days',w['age_clock'])
    # Preserve the former day, hour and year once. Never write to the source save.
    if 'clock_hours' not in w:
        offset = min(23.99999, max(0.,24*(w['day_tick']+w.get('fraction',0))/max(1,w['day_length'])))
        w['clock_hours']=24*w['day']+offset
        w['watch']=w['clock_hours']+max(0,w['watch']-w['turn'])*24/max(1,w['day_length'])
        w['fire']=w['clock_hours']+max(0,w['fire']-w['turn'])*24/max(1,w['day_length'])
        w['auto51']=False
        if w['speed'] not in (.25,.5,1,2,4,5,10): w['speed']=1
        w['next_plan']=0
    w['clock_hours']=max(0.,float(w['clock_hours']))
    w.setdefault('book52',[])
    if not w.get('migrated55'):
        w.update(migrated55=True,origin53=str(old) if old else 'Новый мир',next_plan=0)
        w['director_diag']='Готов к тесту Gemma'
    if not w.get('migrated54'):
        w['migrated54']=True
        w.update(sync53=True,auto51=True,origin53=str(old) if old else 'Новый мир',stale53=0,next_plan=0)
        w.pop('director',None)
        for q in w['people']:
            if q.get('birth_day',-1)<0: q['last_birth_year']=w['world_year']-3
        w['director_diag']='Жду первого плана v0.62'
    if not w.get('migrated56'):
        w.update(migrated56=True,origin53=str(old) if old else 'Новый мир',next_plan=0,
                 director_diag='После запуска запрошу новый план',plans56=0,assigned56=0)
    if not w.get('migrated57'):
        identities57(w)
        w.update(migrated57=True,origin53=str(old) if old else 'Новый мир',next_plan=0,plans56=0,assigned56=0,body57=0,director_diag='После запуска запрошу новый план')
        w.pop('director',None)
    migrate58(w,old)
    if not w.get('world59'):
        w.update(world59=True,origin53=str(old) if old else 'Новый мир',next_plan=0,plans56=0,assigned56=0,body57=0,queue59=[],director_diag='После запуска запрошу план Нова')
        w.pop('director',None)
    if not w.get('world60'):
        w.update(world60=True,origin53=str(old) if old else 'Новый мир',next_plan=0,plans56=0,assigned56=0,body57=0,stale53=0,director_diag='Ожидаю план 0.62')
    if old: validate_saved_homes62(w)
    return (w,old) if with_origin else w


s, loaded_save62 = load(with_origin=True)


def save():
    # A private, exclusive temp file avoids colliding with an old launcher or another save.
    with tempfile.NamedTemporaryFile(dir=P.parent,prefix=P.name+'.',suffix='.tmp',
                                     mode='w',encoding='utf-8',delete=False) as f:
        t=Path(f.name)
        try:
            json.dump(s,f,ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
            os.replace(t,P)
        finally:
            t.unlink(missing_ok=True)


def note(line):
    s["log"] = ([line] + s["log"])[:100]


# Four 6-person homes remain the ordinary ceiling; one pilot level can add two.
MAX_PEOPLE = 26
THIRD_FLOOR_BOARDS61 = 12
ROLES = [r for _,r in roles]+list(FIELD58)
def adults(): return [p for p in s['people'] if p['age']>=16]
def compatible(a,b):
    # No parent/child, siblings, or direct grandparents. Include deceased parents.
    if a['id']==b['id'] or a['sex']==b['sex']: return False
    byid={q['id']:q for q in s['people']+s['dead'] if 'id' in q}
    def ancestors(q):
        direct=set(q.get('parents',[]))
        return direct | {i for parent in direct for i in byid.get(parent,{}).get('parents',[])}
    return not (a['id'] in ancestors(b) or b['id'] in ancestors(a) or set(a['parents']) & set(b['parents']))

def fertile_pairs():
    byid={q['id']:q for q in s['people']}
    out=[]
    for p in s['people']:
        q=byid.get(p['partner'])
        if p['sex']=='f' and 18<=p['age']<=45 and q and q['partner']==p['id'] and 18<=q['age']<=55 and compatible(p,q):
            out.append((p,q))
    return out

def potential_pairs():
    singles=[p for p in s['people'] if p['partner'] is None]
    return sum(compatible(p,q) for p in singles if p['sex']=='f' and 18<=p['age']<=45 for q in singles if q['sex']=='m' and 18<=q['age']<=55)

def capacity(h=None):
    def spaces(level):return 4 if level==1 else 8 if level==3 else 6
    if h is None: return sum(spaces(x) for x in s['house_levels'])
    return spaces(s['house_levels'][h])

def third_floor_site61():
    # One site in the existing footprint, only once all four two-floor
    # homes have reached their real occupancy/reserved-bed limit.
    if not s['done'] or s['houses']!=4 or s['house_levels']!=[2]*4 or housing_slots(s['people'])!=capacity():
        return None
    occupied=[housing_slots(p for p in s['people'] if type(p.get('home')) is int and p['home']==i) for i in range(4)]
    if occupied!=[capacity(i) for i in range(4)]: return None
    ready={p['home'] for p,q in fertile_pairs() if type(p.get('home')) is int and p['home']==q.get('home')
           and 0<=p['home']<4 and not birth_block(p,q,ignore_housing=True)}
    return max(range(4),key=lambda i:(i in ready and occupied[i]>0,occupied[i],-i))

def third_floor_available_boards61():
    reserved=sum(d['cost'] for d in s['projects'] if not d['done'] and d['material']=='boards' and not d.get('progress'))
    return max(0,s['boards']-reserved-construction_need())

def at_housing_footprint62():
    return s['houses']>=4 and not any(level==1 for level in s['house_levels'])

def can_extend():
    return not at_housing_footprint62() or third_floor_site61() is not None

def third_floor_block62():
    # Only report these prerequisites after the real 24 occupied/reserved
    # beds have been verified by third_floor_site61().
    if s['community_build']: return 'сначала завершить текущую стройку'
    if s['threat'] or s['damage']: return 'сначала обезопасить поселение и ограду'
    if s['food']<2*len(s['people']): return 'сначала пополнить запас еды'
    if not adults(): return 'нет взрослого для строительства'
    free=third_floor_available_boards61()
    return f'свободно досок {free} из {THIRD_FLOOR_BOARDS61}' if free<THIRD_FLOOR_BOARDS61 else ''

def need_housing(extra=2):
    if not can_extend(): return False
    if capacity()<len(s['people'])+extra or any(p.get('home') is None for p in s['people']):
        return True
    # Spare beds in another household are not a spare bed for this family.
    for p,q in fertile_pairs():
        if not family_housing_block(p,q) or birth_block(p,q,ignore_housing=True):
            continue
        if housing_slots(family_group61(p,q))+1<=6: return True
    return False

def family_group61(p,q):
    parents={p['id'],q['id']}
    return [p,q]+[c for c in s['people'] if c['age']<16 and parents.intersection(c['parents'])]

def housing_slots(group):
    return sum(1+bool(r.get('pregnancy52')) for r in group)

def family_housing_block(p,q):
    if housing_slots(s['people'])>=min(MAX_PEOPLE,capacity()): return 'Нет свободного места'
    h=p.get('home')
    if type(h) is not int or not 0<=h<len(s['house_levels']) or q.get('home')!=h or housing_slots(r for r in s['people'] if r.get('home')==h)>=capacity(h): return 'Нет места в семейном доме'
    return ''

def family_options61():
    """Preview safe moves and the roof status, without mutating the world."""
    if not s['done'] or s['expand'] or not at_housing_footprint62(): return
    people=s['people']
    homes=range(s['houses'])
    free=[capacity(h)-housing_slots(r for r in people if r.get('home')==h) for h in homes]
    occupied=housing_slots(people)
    limit=min(MAX_PEOPLE,capacity())
    max_home=max(map(capacity,homes))
    roof=third_floor_site61() if occupied>=limit else None
    active=s['community_build'] or {}
    roof_block=third_floor_block62() if roof is not None else ''
    for p,q in fertile_pairs():
        if p.get('pregnancy52') or not family_housing_block(p,q): continue
        group=family_group61(p,q)
        # Count a resident already in the destination once. Leave one real bed
        # for a child, without creating a pregnancy or reserving a second one.
        needed=housing_slots(group)+1
        room=[free[h]+housing_slots(r for r in group if r.get('home')==h) for h in homes]
        names=f"{p['name']} и {q['name']}"
        target=None
        if occupied>=limit:
            if active.get('kind')=='floor' and active.get('level')==3:
                detail=f"Третий этаж строится · дом №{active['home']+1} · {active['progress']}/{active['cost']} досок"
            elif roof is not None:
                detail=('Третий этаж отложен · '+roof_block if roof_block else
                        f'Проверено {limit} занятых мест · можно начать третий этаж дома №{roof+1} за {THIRD_FLOOR_BOARDS61} досок')
            else:
                detail=f'Предел {limit} с учётом беременностей · проверить после освобождения места'
        elif needed>max_home:
            detail=f'С ребёнком нужно {needed} мест, предел дома {max_home} · пересчитать при взрослении детей'
        elif max(room)<needed:
            best=room.index(max(room))
            cause='Места в разных домах' if sum(n>0 for n in free)>1 else 'Не хватает места'
            detail=(f'{cause} · Дом №{best+1} · для семьи с ребёнком {room[best]}/{needed} · '
                    'предел стройки сейчас · проверить снова, когда освободится место')
        else:
            block=birth_block(p,q,ignore_housing=True)
            if block:
                detail='Переселение отложено · '+block
            else:
                # A home that relies on these adults is itself a possible destination.
                moving={r['id'] for r in group}
                required=set()
                for h in {p.get('home'),q.get('home')} - {None}:
                    left=[r for r in people if r.get('home')==h and r['id'] not in moving]
                    if left and all(r['age']<16 for r in left):
                        required.add(h)
                safe=[h for h in homes if room[h]>=needed and required <= {h}]
                if safe:
                    target=max(safe,key=lambda h:(room[h]-free[h],free[h]))
                    detail=f'Переезд всей семьи в дом №{target+1} · с ребёнком нужно {needed} мест'
                else:
                    where='В обоих домах' if len(required)>1 else f'В доме №{min(required)+1}'
                    detail=where+' дети останутся одни · дождаться ещё одного взрослого'
        yield group,target,names+' · '+detail

def settle_family61():
    # A normal work turn, never loading, viewing or accepting a model response.
    # Re-evaluate after any other move rather than sharing a snapshot of free beds.
    for group,target,message in family_options61():
        if target is None:
            if message not in s['log']: note(message)
            continue
        for person in group: person['home']=target
        note(f"Жильё · {group[0]['name']} и {group[1]['name']} · семья заселилась в дом №{target+1}")
        break

def settlement_guard_present61():
    guard_id=s.get('watch_id')
    away=(s.get('expedition') or {}).get('id')
    return guard_id is not None and any(
        p['id']==guard_id and p['id']!=away and p['age']>=16 and p['health']>0 and not p.get('caregiver')
        for p in s['people']
    )

def wolves_held_outside61():
    # Family safety is a snapshot, so shifts already ended at this hour don't count.
    if not (s['threat'] and night() and s['fence']==16 and s['gate'] and s['gate_closed'] and s['damage']==0):
        return False
    return (s['fire']>s['clock_hours']
            or (s['watch']>s['clock_hours'] and settlement_guard_present61()))

def birth_block(p,q, *, ignore_housing=False):
    n=housing_slots(s['people'])
    if p.get('pregnancy52'): return 'Беременность уже идёт'
    if not s['birth_rate']: return 'Новые зачатия на паузе'
    if not ignore_housing:
        block=family_housing_block(p,q)
        if block: return block
    if s['food']<max(6,2*n+2): return 'Мало еды на семью'
    if (s['threat'] and not wolves_held_outside61()) or (s['damage']>=4 and not s['gate']): return 'Опасно для семьи'
    if min(p['health'],q['health'])<70: return 'Родителям нужно восстановить здоровье'
    if max(p['hunger'],q['hunger'])>65: return 'Родители голодны'
    if p['birth_day']>=0:
        remaining=3*364-(s['day']-p['birth_day'])
        if remaining>0: return 'Восстановление после рождения · дней '+str(remaining)
    if sum(r['age']<16 for r in s['people'])>=len(adults()): return 'Слишком велика нагрузка на взрослых'
    return ''

def demographic():
    pp=s['people']; n=len(pp); children=sum(p['age']<16 for p in pp)
    elders=sum(p['age']>=65 for p in pp)
    working=sum(16<=p['age']<65 for p in pp)
    pairs=fertile_pairs(); potential=potential_pairs()
    # Look ahead: children of a single family or of the same sex do not
    # automatically guarantee a new generation. This is a forecast, not a guarantee.
    future=sum(compatible(a,b) for a in pp if a['sex']=='f' and a['age']<30 and a['partner'] is None
               for b in pp if b['sex']=='m' and b['age']<35 and b['partner'] is None
               and min(a['age'],b['age'])<18 and abs(a['age']-b['age'])<=18)
    blocks=[birth_block(p,q) for p,q in pairs]
    ready=sum(not b for b in blocks)
    if not n: risk='extinct'; explanation='Поселение вымерло'
    elif not children and not pairs and not potential:
        risk='critical'; explanation='Нет детей и ни одной возможной пары репродуктивного возраста'
    elif n<=3 or (not children and (elders*2>=n or len(pairs)+potential<=1)):
        risk='high'; explanation='Мало семей и нет устойчивой смены поколений' if not children else 'Мало жителей'
    elif children and not future: risk='high'; explanation='У подрастающего поколения пока нет потенциальных неродственных пар'
    elif not children: risk='watch'; explanation='Нет новых поколений'
    else: risk='stable'; explanation='Есть растущее поколение'
    if pairs and not ready: reason='; '.join(dict.fromkeys(blocks))
    elif ready:
        reason='Условия для зачатия выполнены'
        if wolves_held_outside61():
            reason+=' · Волки снаружи, защита держится'
    elif potential: reason='Есть потенциальные пары, но семьи ещё не созданы'
    else: reason='Нет подходящей пары'
    if not s['birth_rate']: reason='Новые зачатия на паузе; текущие беременности продолжаются'
    rate=s['birth_rate']
    return dict(population=n,children=children,working=working,elders=elders,pairs=len(pairs),potential=potential,future_pairs=future,ready=ready,risk=risk,explanation=explanation,reason=reason,rate=rate,day_rate=round(100*(1-(1-rate/100)**(1/28)),2),pregnancies=sum(bool(p.get('pregnancy52')) for p in pp),year=s['world_year'])

def survival_actions(d=None):
    d=d or demographic(); n=d['population']
    if not n: return []
    actions=[]
    if s['food']<max(10,3*n): actions.append('food')
    if any(p['health']<80 or (p['age']>=65 and p['health']<90) for p in s['people']): actions.append('care')
    if need_housing(): actions.append('housing')
    if s['damage']>=2 or (s['done'] and s['fence']<16): actions.append('security')
    if d['children']: actions.append('education')
    actions.append('monitor')
    return actions

SURVIVAL_LABEL={'food':'пополнить запасы еды','care':'забота о здоровье','housing':'расширить жильё','security':'ремонт и защита','education':'обучение нового поколения','monitor':'наблюдать за поколениями'}

def survival_priority():
    d=demographic()
    return d['risk'] in ('critical','high') or (d['risk']=='watch' and s['houses']>0) or (d['population']>0 and s['food']<d['population']*2)

def survival_order():
    actions=survival_actions()
    if not actions: return 'monitor'
    goal=s['survival_plan'].get('action') if director_live() and s['day']-s['survival_plan'].get('day',-1000)<=8 else None
    # Acute hunger takes priority over a previously approved plan.
    if s['food']<max(4,len(s['people'])*2): return 'food'
    if goal=='monitor' and len(actions)>1: goal=None
    return goal if goal in actions else actions[0]

def construction_need():
    n=(16-s['fence']+s['damage']+(4-s.get('gate58',0))*(not s['gate'])) if s['done'] and s['defense'] else 0
    n+=(12-s['progress']) if not s['done'] or s['expand'] else 0
    if s['community_build']: n+=s['community_build']['cost']-s['community_build']['progress']
    return max(0,n)
def boards_in_transit():
    return sum(p['carry'] for p in s['people'] if p.get('cargo_role')=='строитель')
def need():
    n=construction_need()+sum(d['cost'] for d in s['projects'] if not d['done'] and not d.get('progress') and d['material']=='boards')
    return max(0,n-s['boards']-boards_in_transit())
def tech_active(k):
    return any(d.get('tech_id')==k and d['done'] and not d.get('archived') for d in s['projects'])
def tech_credit(k,amount):
    if amount>0: s['tech_usage'][k]=s['tech_usage'].get(k,0)+amount
def tech_bonus(k,amount=1):
    if not tech_active(k): return 0
    tech_credit(k,amount)
    return amount
def tech_status(k):
    if tech_active(k): return 'done'
    if any(d.get('tech_id')==k and not d['done'] for d in s['projects']): return 'working'
    if any(not tech_active(x) for x in TECH[k][5]): return 'locked'
    if k in ('books','records52') and not s['school']: return 'school'
    if k=='wheel_mill52' and not s['regions']['river']['found']: return 'locked'
    if k=='mine' and s['regions']['mountain']['remaining']<=0: return 'depleted'
    if k in ('watch','reinforce','store') and not s['done']: return 'locked'
    material,cost=TECH[k][3:5]
    reserved=max(0,construction_need()-boards_in_transit()) if material=='boards' else 2 if material=='wood' else 0
    if s[material]-reserved<cost: return 'materials'
    return 'available'
def tech_choices():
    # Legacy council vetoes expire independently of the new planner. Match the technology tree.
    return [k for k in TECH if tech_status(k)=='available']
def tech_view():
    return [dict(tech_recipe(k),status=tech_status(k),requires=[TECH[x][0] for x in TECH[k][5]],usage=s['tech_usage'].get(k,0)) for k in TECH]
def project_worker(q,k):
    d=tech_recipe(k)
    s['projects'].append(dict(d,id=q['id'],done=False,progress=0,goal=d['task'],project_id=s['council_cycle'].get('project_id')))
    q['assignment']=d['task']

def hour():
    return (6+s["clock_hours"])%24
def night(): return hour()>=21 or hour()<6
def phase():
    h=hour()
    return 'Ночь' if night() else 'Утро' if h<9 else 'День' if h<18 else 'Вечер'
def meal_window():
    h=hour()
    return 'завтрак' if 6<=h<9 else 'обед' if 12<=h<15 else 'ужин' if 18<=h<21 else ''

def emergency(p):
    if p['hunger']>=75 and s['food']: return 'eat'
    if p['energy']<25: return 'rest'
def waiting(p):
    e=s['expedition']
    if e and e['id']==p['id']: return 'Возвращается с находками' if e['stage']=='back' else 'Экспедиция: '+regions[e['region']][0]
    if p.get('parcel58'):return 'В пути · '+p['parcel58']
    if p['age']<7: return p.get('action','Под присмотром')
    if p['age']<16: return p.get('action','Учится и растёт')
    if p['role']=='строитель' and frame_needed58():return 'Каркас · '+chain58('Каркас')
    if p['role']=='строитель' and construction_need()>boards_in_transit() and not s['boards'] and not p['carry']: return 'Жду доски с лесопилки'
    for d in s['projects']:
        if not d['done'] and d['id']==p['id']:
            if not d.get('progress') and s[d['material']]<d['cost']: return 'Жду материалы: '+d['item']
            return 'Проект: '+d['item']+' · '+str(d.get('progress',0))+'/3'
    return p.get('action','Выбираю следующее дело')
def bottleneck():
    return f"{phase()} · Волки {s['threat']} · Забор {s['fence']}/16 · Повреждения {s['damage']} · Ворота {'закрыты' if s['gate_closed'] else 'открыты' if s['gate'] else 'нет'} · Дома {s['houses']} · Жители {len(s['people'])}/{MAX_PEOPLE} · Умерли {len(s['dead'])} · Год {s['world_year']}"
def ask():
    s['request']=True; s['reply']='Просьба передана поселению'; save()
def expedition_plan():
    e=s['expedition']
    if e and not any(p['id']==e['id'] for p in adults()):
        s['expedition']=None; note('Экспедиция прервана: нет участника')
    if (survival_priority() and survival_order() in ('food','care','housing','security')) or s['expedition'] or not s['done'] or night() or s['threat'] or s['food']<len(s['people']) or s['turn']-s['expedition_turn']<32: return
    candidates=[p for p in adults() if (p['role']!='фермер' or s['food']>=len(s['people'])*4) and not p.get('caregiver') and not p['carry'] and p['energy']>=60 and p['hunger']<55 and not any(not d['done'] and d['id']==p['id'] for d in s['projects'])]
    targets=[k for k,v in s['regions'].items() if not v['found'] or v['remaining']>0]
    if not candidates or not targets: return
    metal=shortage59() and s['ore']<2 and 'mountain' in targets
    if director_live() and not any(order(p)=='разведка' for p in candidates) and not metal:return
    k=min(targets,key=lambda k:(s['regions'][k]['found'], not (k=='mountain' and s['ore']<4)));  p=min(candidates,key=lambda p:(order(p)!='разведка',p['role']!='лесоруб',p['hunger'],-p['energy']))
    if s.get('preferred_region') in targets and not (s['ore']<2 and 'mountain' in targets and s['regions']['mountain']['found']): k=s['preferred_region']
    if metal:k='mountain'
    elif s['knowledge']<5 and 'ruins' in targets:k='ruins'
    s['expedition']=dict(id=p['id'],region=k,stage='out',cargo=0)
    s['expedition_turn']=s['turn']; note('Исследователь · '+p['name']+' отправляется: '+regions[k][0])

def assign_homes(*, housing_waitlist=(), completed_homes=()):
    # Keep intact households in their own homes; new construction can reunite
    # eligible split families without displacing unrelated settled residents.
    people=s['people']; aa=adults(); kids=[p for p in people if p['age']<16]
    used=[[] for _ in range(s['houses'])]
    old={p['id']:p.get('home') for p in people}
    old={pid:h if type(h) is int and 0<=h<len(used) else None for pid,h in old.items()}
    occupied=[housing_slots(p for p in people if old[p['id']]==h) for h in range(len(used))]
    for p in people: p['home']=None
    byid={p['id']:p for p in aa}
    households=[]; assigned=set(); nursery=set(); waiting=set(housing_waitlist)
    for p in sorted(aa,key=lambda a:(-sum(a['id'] in c['parents'] for c in kids),a['id'])):
        if p['id'] in assigned: continue
        q=byid.get(p['partner'])
        family=[p]
        if q and q['partner']==p['id'] and q['id'] not in assigned: family.append(q)
        ids={r['id'] for r in family}
        family.extend(c for c in sorted(kids,key=lambda r:(r['age'],r['id'])) if c['id'] not in assigned and ids.intersection(c['parents']))
        households.append(family); assigned.update(r['id'] for r in family)

    def place(group,h):
        for r in group: used[h].append(r); r['home']=h
        if housing_slots(used[h])<capacity(h) and any(r['sex']=='f' and 18<=r['age']<=45 and r['partner'] in {x['id'] for x in group} for r in group):
            nursery.add(h)

    def pending(group):
        return any(r['id'] in waiting for r in group)

    def prior_home(group):
        h=old[group[0]['id']]
        if type(h) is int and 0<=h<len(used) and all(old[r['id']]==h for r in group):
            return h
        return None

    households.sort(key=lambda group:(-sum(r['age']<16 for r in group),-len(group),group[0]['id']))
    # A routine pass must not undo a safety veto by joining split parents
    # elsewhere. Leave new construction and invalid layouts to normal allocation.
    protected=set()
    sole_adults=set()
    if at_housing_footprint62() and not completed_homes:
        protected={old[c['id']] for c in kids if c['id'] not in assigned} - {None}
        for h in protected:
            residents=[r['id'] for r in aa if old[r['id']]==h]
            if len(residents)==1: sole_adults.add(residents[0])
    unplaced=[]
    for group in households:
        h=prior_home(group)
        if h is not None and housing_slots(used[h])+housing_slots(group)<=capacity(h) and (not pending(group) or occupied[h]<capacity(h)):
            place(group,h)
        elif (sole_adults and any(r['id'] in sole_adults for r in group)
              and all(i is not None and occupied[i]<=capacity(i) for i in (old[r['id']] for r in group))):
            for r in group: place([r],old[r['id']])
        else:
            unplaced.append(group)
    # Children without a resident parent are outside the groups above. Keep
    # their existing supervised beds before ranking vacancies for other families.
    for child in kids:
        h=old[child['id']]
        if (child['id'] not in assigned and h in protected and occupied[h]<=capacity(h)
                and any(r['age']>=16 for r in used[h])):
            place([child],h)
    # Complete households before individual fallbacks. Try to leave a nursery
    # bed for a waitlisted family, but never create fictitious capacity.
    unplaced.sort(key=lambda group:not pending(group))
    for group in unplaced:
        size=housing_slots(group)
        choices=[h for h in range(len(used)) if housing_slots(used[h])+size<=capacity(h)]
        if choices:
            def rank(h):
                count=housing_slots(used[h])
                return (pending(group) and count+size>=capacity(h),
                        pending(group) and h not in completed_homes,
                        h in nursery,-sum(old[r['id']]==h for r in group),count,h)
            place(group,min(choices,key=rank))
    for r in sorted((r for r in people if r['home'] is None),key=lambda r:(r['age']<16,r['age'],r['id'])):
        choices=[h for h,g in enumerate(used) if housing_slots(g)+housing_slots((r,))<=capacity(h) and (r['age']>=16 or any(a['age']>=16 for a in g))]
        if choices:
            h=min(choices,key=lambda i:(not any(a['id'] in r['parents'] for a in used[i]),i in nursery,old[r['id']]!=i,housing_slots(used[i]),i))
            used[h].append(r); r['home']=h
    # Consolidate childcare, up to three children for a willing adult; rotate by day.
    # Children have a permanent family home and a separate safe daytime care location.
    prior={c:p['id'] for p in people if p.get('care_shift_day')==s['day'] for c in p.get('care_children',[])}
    for p in people:
        p['caregiver']=False; p['care_home']=None; p['care_children']=[]
        p['day_off']=16<=p['age'] and (s['day']+p['id']+1)%7==0
    young=[p for p in kids if p['age']<7]
    available=[p for p in aa if p.get('home') is not None and p['health']>=55 and not (s.get('expedition') and s['expedition']['id']==p['id'])]
    while young and available:
        def preference(p):
            own=sum(p['id'] in c['parents'] for c in young)
            return (sum(prior.get(c['id'])==p['id'] for c in young),p['day_off'],own>0,p['energy']<65,((s['day']+p['id'])%max(1,len(aa))),p['health'])
        q=max(available,key=preference)
        children=sorted(young,key=lambda c:(prior.get(c['id'])!=q['id'],q['id'] not in c['parents'],c.get('home')!=q['home'],c['age']))[:3]
        q['caregiver']=True; q['care_children']=[c['id'] for c in children]; q['care_shift_day']=s['day']
        for c in children:
            c['care_home']=q['home']; young.remove(c)
        available.remove(q)

def rehouse_after_completion(waiting, completed_homes):
    assign_homes(housing_waitlist=waiting,completed_homes=completed_homes)
    for p,q in fertile_pairs():
        if p['id'] in waiting and not birth_block(p,q):
            # Birth/conception remains solely in lifecycle(), after every original gate.
            note(f"Жильё · {p['name']} и {q['name']} · дом № {p['home']+1} · жилищное ограничение снято")

def home(p): return 'home'+str(p['home']) if p.get('home') is not None else 'market'

def housing_plan61(extra=2):
    # Initial house is already an engine project, not a new decision.
    if not s['done'] or s['expand'] or not need_housing(extra): return None
    if s['houses']<4 and not any(p.get('home') is None for p in s['people']):
        return ('house',None)
    floors=[i for i,level in enumerate(s['house_levels']) if level==1]
    if floors:
        h=max(floors,key=lambda i:sum(p.get('home')==i for p in s['people']))
        return ('floor',h)
    if s['houses']<4: return ('house',None)
    h=third_floor_site61()
    if h is not None and not third_floor_block62():
        return ('third_floor',h)
    return None

def housing_requirements61(proposal=None):
    active=s['community_build'] or {}
    if (proposal and proposal[0]=='third_floor') or (not proposal and active.get('kind')=='floor' and active.get('level')==3):
        idx=proposal[1] if proposal else active['home']
        remaining=THIRD_FLOOR_BOARDS61 if proposal else max(0,active['cost']-active['progress'])
        available=third_floor_available_boards61() if proposal else s['boards']+boards_in_transit()
        supplies=f'не хватает досок: {remaining-available}' if available<remaining else f'доски готовы: {remaining}'
        return f'дом № {idx+1} · третий этаж · {supplies} · +2 места после завершения'
    floor=(proposal and proposal[0]=='floor') or (not proposal and active.get('kind')=='floor')
    required={'Доски':max(0,active['cost']-active['progress']) if floor and active.get('kind')=='floor' else 8 if floor else 12-s['progress']}
    if not floor and not s['frame58']:
        if not qty58('Топор'): required['Топор']=1
        required.update(recipe58('Каркас'))
    missing=[f'{k} ×{n-qty58(k)}' for k,n in required.items() if n>qty58(k)]
    return 'нужны '+', '.join(missing) if missing else 'материалы на складе'

def start_housing61(proposal,source):
    kind,idx=proposal
    if kind=='third_floor':
        if housing_plan61()!=proposal: return
        s['community_build']=dict(kind='floor',level=3,home=idx,cost=THIRD_FLOOR_BOARDS61,progress=0,
                                  name='Дом № '+str(idx+1)+' · третий этаж')
        note(source+' · третий этаж дома № '+str(idx+1)+' · 12 досок')
    elif kind=='floor':
        s['community_build']=dict(kind='floor',home=idx,cost=8,progress=0)
        note(source+' · второй этаж дома № '+str(idx+1))
    else:
        s['expand']=True
        note(source+' · новый дом для семей')

def community_plan():
    settle_family61()
    # A live decision, even with an empty queue, owns new housing starts.
    if director_live() and task59()==HOUSE_STEP61:
        direct59(s['director'])
    if not s['done'] or s['expand'] or s['community_build']: return
    if (task59()=='Построить школу' or (director_live() and s['director']['focus']=='Обучение' and any(7<=q['age']<16 for q in s['people']))) and not s['school'] and s['food']>=len(s['people'])*2 and not need_housing():
        s['community_build']=dict(kind='school',cost=8,progress=0); note('Gemma · строим школу'); return
    proposal=housing_plan61(3 if s.get('candidate') else 2)
    if proposal:
        if not director_live(): start_housing61(proposal,'Управляющий')
    elif not need_housing(3 if s.get('candidate') else 2) and not s['school'] and sum(7<=p['age']<16 for p in s['people'])>=2 and s['food']>=len(s['people'])*2:
        s['community_build']=dict(kind='school',cost=8,progress=0)
        note('Проект · школа для детей')

def mentor_for(p):
    masters=[q for q in adults() if q['health']>=55 and not q.get('caregiver') and not (s['expedition'] and s['expedition']['id']==q['id'])]
    existing=next((q for q in masters if q['id']==p.get('mentor')),None)
    if existing and (p.get("dream") not in ROLES or existing["role"]==p["dream"] or not any(q["role"]==p["dream"] for q in masters)): return existing
    if not masters: return None
    aptitude=p['dream'] if p.get('dream') in ROLES else ROLES[p.get('aptitude',p['id']%4)%4]
    return max(masters,key=lambda q:(100*(q['role']==aptitude)+q['skill'].get(q['role'],0)-8*sum(c.get('mentor')==q['id'] for c in s['people'] if c is not p)+5*(q['age']>=65),-q['id']))

def learning(p):
    # Younger pupils explore a trade at home without working or producing goods.
    result=[]
    for option in lessons(p):
        key={'literacy':'грамотность','practice':'защита (учебная)'}.get(option[0])
        if key and p['skill'].get(key,0)>=100: continue
        if option[0]=='apprentice':
            m=mentor_for(p)
            if not m or p['skill'].get(m['role'],0)>=100 or (p.get('dream') in ROLES and m['role']!=p['dream']): continue
        result.append(option)
    k=p.get('dream')
    if k in ROLES and p['skill'].get(k,0)<100 and not any(v[0]=='apprentice' for v in result):
        result.insert(0,('intro','Знакомство с профессией · '+k,home(p)))
    return result

def lessons(p):
    if p['age']<12:
        return [('literacy','Учиться грамоте и счёту','school' if s['school'] else home(p)),('play','Играть возле дома',home(p))]
    q=mentor_for(p)
    if q:
        site={'лесоруб':'mill','строитель':'site','фермер':'farm','торговец':'mill',**{r:SITES58[x][0] for r,x in FIELD58.items()}}[q['role']]
        if q.get('specialty') in ('учитель','лекарь'): site=home(q)
        return [('apprentice','Помочь наставнику '+q['name'],site),('literacy','Учиться грамоте','school' if s['school'] else home(p)),('practice','Тренировка защиты (без боя)','site'),('play','Играть возле дома',home(p))]
    return [('literacy','Учиться грамоте',home(p)),('play','Играть возле дома',home(p))]

migration_pending=None

def election():
    voters=adults()
    if not voters:
        s['elder']=None; return
    if s['elder'] in {p['id'] for p in voters} and s['day']-s['election'].get('day',-30)<12: return
    tally={q['id']:0 for q in voters}; ballots=[]
    for p in voters:
        q=max(voters,key=lambda x:(sum(x['skill'].values())*.15+min(x['age'],65)*.15+x['health']*.09+p.get('social',{}).get(str(x['id']),0)*.6+2*(p['role']==x['role']), -((x['id']+p['id'])%max(1,len(voters))),-x['id']))
        tally[q['id']]+=1; ballots.append(dict(voter=p['id'],candidate=q['id']))
    winner=max(voters,key=lambda q:(tally[q['id']],q['health'],-q['id']))
    s['elder']=winner['id']; s['election']=dict(day=s['day'],votes=tally,ballots=ballots)
    note('Выборы · '+winner['name']+(' избрана старостой (' if winner['sex']=='f' else ' избран старостой (')+str(tally[winner['id']])+'/'+str(len(voters))+' голосов)')

def candidate_block():
    if len(s['people'])+sum(bool(p.get('pregnancy52')) for p in s['people'])>=min(MAX_PEOPLE,capacity()): return 'Нет свободного места'
    if s['food']<max(10,2*(len(s['people'])+1)): return 'Недостаточно еды'
    if s['threat'] or s['damage']>=4: return 'Небезопасно'
    return ''

def new_candidate():
    aa=adults()
    if not aa or not s['done'] or s['candidate'] or s['day']-s['last_arrival_day']<8 or len(s['people'])>=MAX_PEOPLE: return
    if night(): return
    i=s['next_id']; s['next_id']+=1
    needed=min(ROLES,key=lambda r:(sum(p['role']==r for p in aa),r!='фермер'))
    specialties={'фермер':['фермер','садовод'],'лесоруб':['лесоруб','плотник'],'строитель':['строитель','каменщик'],'торговец':['учитель','лекарь','кузнец']}
    specialties.update({r:[r] for r in FIELD58})
    sex=random.choice(['m','f'])
    role=needed
    gaps=shortages50()
    sp=random.choice(specialties[role])
    for rare in ('лекарь','учитель'):
        if any(x.startswith(rare+' ') for x in gaps):
            role='торговец'; sp=rare; break
    s['candidate']=dict(id=i,name=child_name(i,sex),sex=sex,age=random.randint(19,33),role=role,specialty=sp,arrived=s['day'],status='waiting')
    s['last_arrival_day']=s['day']; note('Переселение · '+s['candidate']['name']+' · '+sp)

def resolve_candidate(accept,source,reason):
    c=s['candidate']
    if not c: return
    block=candidate_block()
    if accept and block:
        c['status']='waiting'; c['reason']=block; return
    if accept:
        i=c['id']; x,y=places['market']
        q=dict(id=i,name=c['name'],sex=c['sex'],age=c['age'],role=c['role'],specialty=c['specialty'],profile='Помогай поселению и развивай профессию.',style='steady',coins=2,hunger=30,energy=85,health=100,parents=[],partner=None,birth_day=-10,last_birth_year=s['world_year']-3,care_day=-1,skill={c['role']:15,c['specialty']:12},memory=['Прибытие в поселение'],x=x,y=y,where='market',home=None,carry=0,cargo_role=c['role'],action='Знакомство с поселением',target=None,aptitude=i%4,social={},aid=0,last_meal='',last_social_day=-1,last_day_off=-1)
        bio58(q,'Прибытие · '+q['role'],s['day'])
        s['people'].append(q); s['community_stats']['accepted']+=1; assign_homes()
        msg='Принята' if c['sex']=='f' else 'Принят'
    else:
        s['community_stats']['declined']+=1; msg='Не принята' if c['sex']=='f' else 'Не принят'
    log=dict(name=c['name'],profession=c['specialty'],decision=msg,reason=reason,source=source,day=s['day'])
    s['migration_log']=(s['migration_log']+[log])[-20:]; s['candidate']=None
    note('Переселение · '+log['name']+' · '+msg+' · '+source+' · '+reason)

def migration_poll():
    c=s['candidate']
    if not c: return
    block=candidate_block()
    if block:
        c['reason']=block
        if s['day']-c['arrived']>=8: resolve_candidate(False,'Правила',block)
    elif not s['gemma_enabled'] or s['day']-c['arrived']>=3:
        need=not any(q.get('specialty')==c['specialty'] for q in adults())
        resolve_candidate(need,'Правила','Оценка потребности в специальности')
    else: c['reason']='Ждёт общего плана Gemma'

def duty_guard():
    eligible=[q for q in adults() if not q.get('caregiver') and q['health']>=70 and q['energy']>=45 and q['hunger']<70 and not (s['expedition'] and s['expedition']['id']==q['id'])]
    return max(eligible,key=lambda q:(q['sex']=='m',q['energy']>=70,(q['id']+s['day'])%max(1,len(eligible)),q['energy'])) if eligible else None

def ready_for_relief61(p):
    return (p['age']>=16 and not p.get('caregiver') and not p.get('day_off')
            and not p['carry'] and not p.get('parcel58') and not night() and not s['threat']
            and p['health']>=80 and p['energy']>=65 and p['hunger']<55)

def board_pickup61(p):
    return min(capacity58(p,12)//4,4+2*int(tech_active('cart')),s['boards'],
               max(0,construction_need()-boards_in_transit()))

def fit_for_boardwork61(p):
    # Match the normal construction priority's energy and hunger gates.
    return p['health']>=60 and p['energy']>48 and p['hunger']<60

def builder_available61():
    for q in adults():
        if q['role']!='строитель' or not fit_for_boardwork61(q):
            continue
        # Builders bypass this helper query in options(), so this isn't recursive.
        # Read the same action gates as a real turn (meals, care, cargo, expedition,
        # day off, social slot, training, more urgent work), not health alone.
        if any(a in ('take','build') for a,_,_ in options(q)):
            return True
    return False

def options(p):
    h=home(p); e=s['expedition']
    careh=("home"+str(p["care_home"])) if p.get("care_home") is not None and not night() else h
    meal=meal_window()
    if s["food"] and p["hunger"]>=30 and meal and p.get("last_meal")!=str(s["day"])+meal and not (e and e["id"]==p["id"]): return [("eat","Поесть · "+meal,careh)]
    if e and e['id']==p['id']:
        if e['stage']=='back': return [('exp_return','Вернуться с находками','market')]
        return [('exp_search','Исследовать '+regions[e['region']][0],e['region'])]
    crisis=survival_priority()
    priority=survival_order() if crisis else ''
    if p['age']<7 or p.get('caregiver'):
        if p['hunger']>=35 and s['food']: return [('eat','Поесть дома',careh)]
        if p['energy']<65 or night(): return [('rest','Отдых дома',careh)]
        return [('care','Присмотр за детьми' if p['age']>=16 else 'Ожидаю помощи взрослых' if not any(p['id'] in q.get('care_children',[]) for q in s['people']) else 'Отдых под присмотром' if p['age']<4 else 'Играть под присмотром',careh)]
    if p['age']>=16 and p['hunger']>=60 and s['food']: return [('eat','Поесть',h)]
    if p['age']>=16 and p['health']<80 and p['energy']<80: return [('rest','Восстановить силы дома',h)]
    if p['age']>=16 and s['gate'] and s['gate_closed']!=night(): return [('gate','Управлять воротами','site')]
    if night() and s['done'] and s['watch']<=s['clock_hours'] and duty_guard() is p:
        return [('guard','Ночное дежурство','site')]
    if night() and not (p['age']>=16 and s['gate'] and not s['gate_closed']):
        if p['hunger']>=35 and s['food']: return [('eat','Поесть дома',h)]
        return [('rest','Спать дома',h)]

    o=[]; r=p['role']; add=lambda a,l,d=None:o.append((a,l,d))
    if s['food'] and p['hunger']>=35: add('eat','Поесть','market')
    if p['energy']<=80: add('rest','Отдохнуть',h)
    u=emergency(p)
    if u: return [v for v in o if v[0]==u]
    if p['age']<16:
        if s['threat']: return o+[('play','Играть дома до конца тревоги',h)]
        return o+learning(p)
    if p.get('parcel58'):return [('unload58','Доставить · '+p['parcel58'],'market')]
    if p['carry']:
        a,l,d={'лесоруб':('deliver','Доставить брёвна','mill'),'фермер':('supply','Доставить еду','market'),'строитель':('build','Строить','site')}[p.get('cargo_role',r)]
        floor=s['community_build'] or {}
        if (a=='build' and floor.get('kind')=='floor' and floor.get('level')==3
                and not (s['defense'] and (s['damage'] or s['fence']<16 or not s['gate']))):
            l,d='Строить третий этаж','home'+str(floor['home'])
        add(a,l,d); return o
    if p.get('day_off') and not (order(p)=='строительство' and s['damage'] and s['boards'] or order(p)=='лечение' and any(q['health']<90 and q.get('treated_day')!=s['day'] for q in s['people'])) and s['food']>=max(8,len(s['people'])*2) and not s['threat']:
        return o+[('day_off','Выходной · отдых и общение',h)]
    if s['food']>=len(s['people'])*2 and p.get('last_social_day')!=s['day'] and 18<=hour()<21:
        return o+[('social','Общаться с близкими',h)]
    # A resident can help on the farm without losing their own profession.
    if p.get('training59') and s['gemma_enabled'] and not s['threat'] and s['food']>=2*len(s['people']) and p['energy']>45 and p['hunger']<55 and p['health']>=65 and not any(not d['done'] and d['id']==p['id'] for d in s['projects']):
        return [('lesson59','Обучение · '+p['training59']['role'],'yard' if 'yard' in s['sites50'] else h)]
    special=work58(p)
    # Unlike a first house, this extension has no frame/resource chain.
    # An actually available builder with planks to transfer need not leave for
    # unrelated exploratory materials before the legal board pickup.
    roof=s['community_build'] or {}
    roof_pickup=(r=='строитель' and roof.get('kind')=='floor' and roof.get('level')==3
                 and fit_for_boardwork61(p) and board_pickup61(p)>0)
    if special and not roof_pickup and (p['role'] in ('рыбак','грибник','ягодник') or stock50('food')>=2*len(s['people'])) and not any(not d['done'] and d['id']==p['id'] for d in s['projects']):
        return [special]
    if stock50('food')<max(6,len(s['people'])*2) and p['age']>=16:
        return [('farm','Помочь с урожаем','farm')]
    if crisis and priority=='care' and any(q.get('home')==p.get('home') and q['age']>=65 and q['health']<90 and q.get('care_day',-1)!=s['day'] for q in s['people']) and p.get('home') is not None:
        add('eldercare','Позаботиться о старших',h)
    if r=='лесоруб' and s['trees'] and (need()>0 or s['wood']<8 or any(not d['done'] and d['material']=='wood' and s['wood']<d['cost'] for d in s['projects'])): add('cut','Рубить дерево','forest')
    if (r=='торговец' or p.get('specialty')=='плотник') and s['wood']>=2 and (need() or not wood_risk()) and (s['boards']<8 or need()): add('saw','Распилить брёвна','mill')
    if r=='фермер' and s['food']<max(15,len(s['people'])*4): add('farm','Собрать урожай','farm')
    if (not frame_needed58() or s['damage']) and board_pickup61(p)>0 and (
            r=='строитель' or (fit_for_boardwork61(p) and not p.get('day_off') and not builder_available61())):
        add('take','Забрать доски','mill')
    if s['done']:
        if s['threat'] and not s['defense']: add('plan_fence','Предложить ограждение','site')
        if s['threat'] and s['watch']<=s['clock_hours'] and (s['fence']<16 or s['damage'] or not s['gate_closed']): add('guard','Охранять поселение','site')
        if s['threat'] and s['fire']<=s['clock_hours'] and s['wood'] and s['fence']<16: add('fire','Разжечь костёр','site')
        if s['gate'] and s['gate_closed']!=night(): return [('gate','Управлять воротами','site')]
    for role in ROLES[:4]:
        if role!=r and not any(q['role']==role for q in adults()) and (sum(q['role']==r for q in adults())>1 or (r=='ученик')): add('role:'+role,'Освоить профессию '+role)
    if p.get('specialty')=='учитель' and any(7<=q['age']<16 and q['skill'].get('грамотность',0)<100 and q.get('last_taught_day')!=s['day'] for q in s['people']): add('teach','Урок грамоты','school' if s['school'] else h)
    if p.get('specialty')=='лекарь' and any(q['health']<90 and q.get('treated_day')!=s['day'] for q in s['people']): add('heal','Осмотреть больного','market')
    if r=='торговец' and s['ore']>=2 and s['wood']>=1 and s['iron']<4: add('smelt','Выплавить железо','mill')
    # Limited reserve only. The AI cannot create food or spend unavailable materials.
    if order(p)=='снабжение' and stock50('food')<reserve50()['food'] and not any(x[0]=='farm' for x in o): add('farm','Помочь на поле','farm')
    if order(p)=='древесина' and r=='лесоруб' and s['trees'] and stock50('wood')<reserve50()['wood'] and not any(v[0]=='cut' for v in o):
        add('cut','Заготовить брёвна в запас','forest')
    if order(p)=='доски' and (r=='торговец' or p.get('specialty')=='плотник') and can_saw50() and not any(v[0]=='saw' for v in o):
        add('saw','Распилить брёвна в запас','mill')
    if order(p)=='практика' and can_train50(p) and not any(v[0] in ('cut','take','saw','smelt','heal','teach') for v in o):
        add('train50','Практика · '+r,'yard' if 'yard' in s['sites50'] else home(p))
    if stock50('food')<reserve50()['food'] and not any(v[0] not in ('eat','rest','train50') for v in o) and p['energy']>=50:
        add('farm','Помощь на поле · запас ниже цели','farm')
    if s['trees']<25: add('plant','Посадить дерево','forest')
    o=project_options(p,o)
    if order(p) and not any(v[0] not in ('eat','rest') for v in o):
        if stock50('food')<3*len(s['people']) and not any(q['role']=='фермер' and not q.get('day_off') and not q.get('caregiver') for q in adults()): add('farm','Помочь с урожаем','farm')
        if can_train50(p): add('train50','Практика · '+r,'yard' if 'yard' in s['sites50'] else h)
    # Optional eating/rest is not a work opportunity. Earlier returns still
    # enforce meals, care, load delivery, night safety and urgent recovery.
    if not any(v[0] not in ('eat','rest') for v in o) and ready_for_relief61(p):
        if s['trees'] and stock50('wood')<reserve50()['wood'] and (wood_risk() or s['boards']<reserve50()['boards']):
            add('cut','Помочь лесорубу · пополнить запас','forest')
        elif can_saw50() and stock50('wood')>=reserve50()['wood'] and (p.get('specialty')=='плотник' or p['skill'].get('плотник',0)>0 or r=='торговец'):
            add('saw','Распилить брёвна в запас','mill')
        elif can_train50(p):add('train50','Практика · '+r,h)
    if not o: add('wait','Нет доступной работы · '+r)
    return o

prayer_pending=None
def compact_memory(items, limit=12):
    return list(dict.fromkeys(reversed(items)))[ :limit][::-1]

GOAL_ACTIONS={'лесоруб':'cut','торговец':'saw','фермер':'farm','строитель':'build','грамотность':'literacy','защита':'practice','лекарь':'heal','учитель':'teach','плотник':'saw'}

def clear_resident_jobs():
    global resident_pending, prayer_pending
    prayer_pending=None
    resident_pending=None
    resident_suggestions.clear()


def rules_choice(p,o):
    if p['age']>=7 and p['age']<16 and any(v[0] in ('literacy','apprentice','intro','practice') for v in o) and not emergency(p):
        k=['literacy','play','apprentice','practice'][(s['day']+p['id']+int(sum(p['skill'].values())))%4]
        if p.get('blessing') and p['age']>=12 and p.get('dream') in ROLES and (s['day']+p['id'])%3!=0: k='apprentice'
        if p['age']<12: k='play' if (s['day']+p['id'])%3==0 else 'literacy'
        match=next((v for v in o if v[0]==k),None)
        return match or next(v for v in o if v[0] in ('intro','apprentice','literacy','practice','play'))
    if survival_priority():
        order=survival_order()
        for a in {'food':('supply','farm'),'care':('eldercare',),'housing':('build','expand','take','saw','deliver','cut'),'security':('plan_fence','guard','build','take','saw','deliver','cut'),'education':('learn',),'monitor':()}[order]:
            if p['hunger']<60 and p['energy']>48:
                match=next((v for v in o if v[0]==a),None)
                if match: return match
    for a in ('day_off','social','heal','teach'):
        v=next((v for v in o if v[0]==a),None)
        if v and (a in ('day_off','social') or p['energy']>=55 and p['hunger']<60): return v
    if construction_need() and p['hunger']<60 and p['energy']>48:
        for a in ('build','take','deliver','saw','cut'):
            v=next((v for v in o if v[0]==a),None)
            if v and (a in ('build','take') or need()>0 or a=='deliver'): return v
    craft=next((v for v in o if v[0].startswith('craft:')),None)
    if craft and not (p['role']=='фермер' and s['food']<len(s['people'])*3) and p['hunger']<60 and p['energy']>48 and s['food']>=len(s['people']): return craft
    # Retain safe training and production advice briefly between plans.
    if not director_live() and s['gemma_enabled'] and p.get('lessons51') and not p['carry'] and not emergency(p) and p['energy']>55 and p['hunger']<50 and s['food']>=len(s['people'])*2 and not s['threat']:
        last=p['lessons51'][-1]
        if s['day']-last['day']<=3 and last['task'] in ('практика','снабжение','лесопосадка','древесина','уроки') and last['task'] in choices_for(p):
            follow=next((v for v in o if v[0] in JOBS[last['task']]),None)
            if follow: return follow
    if not director_live() and p.get('blessing') and not emergency(p) and not p['carry'] and p['energy']>48 and p['hunger']<60:
        goal=GOAL_ACTIONS.get(p.get('dream'))
        match=next((v for v in o if v[0]==goal),None)
        if match: return match
    for a in ['eat','rest','gate','plan_fence','deliver','supply','build','farm','saw','smelt','take','cut','expand','guard','fire','plant','play' if s['turn']%5==0 else 'learn','learn']:
        for v in o:
            if v[0]==a and (a!='eat' or p['hunger']>=60) and (a!='rest' or p['energy']<=48): return v
    if ready_for_relief61(p):
        training=next((v for v in o if v[0]=='train50'),None)
        if training: return training
    return next((v for v in o if v[0].startswith('craft:')),next((v for v in o if v[0].startswith('role:')),o[0]))
def food_bonus():
    return int(tech_active('seed'))+int(tech_active('irrigation'))


def evaluate_projects():
    # Compare actual output per farm action, not stock (which includes consumption).
    stats=s['production']
    for d in s['projects']:
        e=d.get('evaluation')
        if not e or e.get('result')!='наблюдение': continue
        n=stats['farm_actions']-e['actions']
        if n<8 and s['turn']-e['turn']<256: continue
        observed=(stats['farm_units']-e['units'])/n if n else None
        e.update(result='оценено' if n>=8 else 'мало наблюдений',samples=n,observed=round(observed,2) if observed is not None else None)
        record=dict(project=d['item'],result=e['result'],bonus=e['bonus'],samples=n,observed=e['observed'],cost=d['cost'],material=d['material'])
        s['evaluations']=(s['evaluations']+[record])[-30:]
        s['council_memory']=(s['council_memory']+[record])[-30:]
        note('Оценка · '+d['item']+' · бонус урожая +'+str(e['bonus'])+' · наблюдений '+str(n))


def apply(p,a,label):
    r=p['role']
    if a=='lesson59':label=lesson59(p)
    elif a.startswith('field:') or a=='unload58':label=do58(p,a)
    elif a=='eat': s['food']-=1; p['hunger']=max(0,p['hunger']-60); p['last_meal']=str(s['day'])+meal_window()
    elif a=='care':
        p['energy']=min(100,p['energy']+8)
        if p.get('day_off') and p.get('last_day_off')!=s['day']:
            p['last_day_off']=s['day']; s['community_stats']['days_off']+=1
    elif a=='rest': p['energy']=min(100,p['energy']+45)
    elif a=='eldercare':
        for q in s['people']:
            if q.get('home')==p.get('home') and q['age']>=65 and q['health']<90 and q.get('care_day',-1)!=s['day']:
                q['care_day']=s['day']; label+=' · '+q['name']
    elif a=='cut': s['trees']-=1; p['cargo_role']='лесоруб'; p['carry']=min(capacity58(p,12)//8,2+tech_bonus('axe'))
    elif a=='deliver': s['wood']+=p['carry']; p['carry']=0
    elif a=='saw': s['wood']-=2; s['boards']+=4+int(p.get('specialty')=='плотник')+tech_bonus('saw')+tech_bonus('wheel_mill52'); s['request']=False; s['reply']=''
    elif a=='farm': p['cargo_role']='фермер'; p['carry']=3+min(2,int(p['skill'].get('фермер',0)//20))+tech_bonus('seed')+tech_bonus('irrigation')+int(p.get('specialty')=='садовод'); p['carry']=min(p['carry'],capacity58(p)); s['production']['farm_actions']+=1; s['production']['farm_units']+=p['carry']
    elif a=='supply': s['food']+=p['carry']; s['production']['delivered']+=p['carry']; p['carry']=0
    elif a=='take':
        p['cargo_role']='строитель'; base=min(4,s['boards'],max(0,construction_need()-boards_in_transit()))
        p['carry']=board_pickup61(p)
        tech_credit('cart',max(0,p['carry']-base)); s['boards']-=p['carry']
    elif a=='build':
        completed_homes=[]
        waiting={p['id'] for p,q in fertile_pairs() if family_housing_block(p,q)
                 and not birth_block(p,q,ignore_housing=True)}
        for k,limit in [('damage',0),('fence',16)]:
            if not s['done'] or not s['defense']: break
            n=min(p['carry'],s[k] if k=='damage' else limit-s[k]); p['carry']-=n; s[k]+=(-n if k=='damage' else n)
        if s['done'] and s['defense'] and not s['gate'] and s['fence']==16:
            packed=s.get('gate58',0); used=min(4-packed,p['carry']); p['carry']-=used;s['gate58']=packed+used
            if s['gate58']==4:s['gate']=True;s['gate_closed']=night();s['gate58']=0
        if (not s['done'] or s['expand']) and s['frame58']:
            n=min(p['carry'],12-s['progress']); s['progress']+=n; p['carry']-=n
            if s['progress']==12:
                completed_homes.append(s['houses'])
                s['frame58']=False; s['houses']+=1; s['house_levels'].append(1); s['progress']=0; s['done']=True; s['expand']=False; label+=' · Дом готов'
        if s['community_build'] and not s['expand']:
            d=s['community_build']; n=min(p['carry'],d['cost']-d['progress'])
            p['carry']-=n; d['progress']+=n
            if d['progress']==d['cost']:
                if d['kind'] in ('storehouse','yard'):
                    s['sites50'].append(d['kind'])
                    label+=' · '+d['name']+' — готово'
                    note('Gemma · '+d['name']+' — готово')
                elif d['kind']=='floor':
                    if d.get('level')==3:
                        # Existing residents stay put; extra capacity doesn't
                        # move a household or invoke conception off-cycle.
                        s['house_levels'][d['home']]=3
                        s['community_stats']['upgrades']+=1; label+=' · третий этаж готов'
                        note('Улучшение · Дом № '+str(d['home']+1)+' · 3 этажа, 8 мест')
                    else:
                        s['house_levels'][d['home']]=2; completed_homes.append(d['home'])
                        s['community_stats']['upgrades']+=1; note('Улучшение · Дом № '+str(d['home']+1)+' · 2 этажа, 6 мест')
                else:
                    s['school']=True; note('Открытие · школа построена')
                s['community_build']=None
        s['boards']+=p['carry']; p['carry']=0
        if completed_homes: rehouse_after_completion(waiting,completed_homes)
    elif a=='plan_fence': s['defense']=True
    elif a=='expand': s['expand']=True
    elif a=='guard': s['watch']=s['clock_hours']+3+tech_bonus('watch',2); s['watch_id']=p['id']
    elif a=='fire': s['wood']-=1; s['lost']+=2; s['fire']=s['clock_hours']+3+tech_bonus('lamps52',2)+tech_bonus('rune52',1)
    elif a=='gate': s['gate_closed']=night()
    elif a=='exp_search':
        e=s['expedition']; k=e['region']; v=s['regions'][k]; v['found']=True
        n=min(v['remaining'], 3 if k!='ruins' else 1)
        if random.random()<.10: n=0; label+=' · неудачный поиск'
        elif k=='mountain' and tech_active('mine') and v['remaining']>n:
            n+=1; tech_credit('mine',1)
        n=min(n,capacity58(p,12)//{'wild':8,'mountain':4}.get(k,1))
        v['remaining']-=n; e.update(stage='back',cargo=n)
        note('Открытие · '+regions[k][0]+' · найдено '+str(n))
    elif a=='exp_return':
        e=s['expedition']; resource=regions[e['region']][3]; s[resource]+=e['cargo']; label+=' · доставлено '+str(e['cargo'])+' '+resource; s['expedition']=None
    elif a=='smelt': s['ore']-=2; s['wood']-=1; s['iron']+=1; note('Получено железо: 1')
    elif a=='train50':
        p['training50']=s['day']
        gain=routine_skill_gain61(p,r,2 if 'yard' in s['sites50'] else 1)
        label+=f' +{gain:g}'
    elif a=='plant': s['trees']+=1
    elif a.startswith('role:'): p['role']=a.split(':',1)[1]
    elif a.startswith('craft:'):
        d=s['projects'][int(a.split(':')[1])]
        if not d.get('progress'): s[d['material']]-=d['cost']
        d['progress']=d.get('progress',0)+1
        if d['progress']<3:
            p['energy']=max(0,p['energy']-12)
            return label+f" · {d['progress']}/3"
        old_bonus=food_bonus()
        d['done']=True; d['finished_turn']=s['turn']
        if d.get('tech_id'):
            s['tech_usage'].setdefault(d['tech_id'],0)
        if d['effect']=='food':
            d['evaluation']=dict(result='наблюдение',bonus=food_bonus()-old_bonus,turn=s['turn'],actions=s['production']['farm_actions'],units=s['production']['farm_units'])
        if d.get('project_id'):
            s['council_memory'].append(dict(project=d['item'],result='изготовлен',effect=d['effect'],cost=d['cost'],material=d['material']))
            s['council_memory']=s['council_memory'][-30:]
        s['items'][d['item']]=s['items'].get(d['item'],0)+1
        p['skill'][d['profession']]=min(100,p['skill'].get(d['profession'],0)+5)
        p['assignment']='Проект завершён: '+d['item']; p['memory']=(p['memory']+['Освоено: '+d['item']])[-64:]; note('Открытие · '+d['item'])
    elif a=='teach':
        for q in [x for x in s['people'] if 7<=x['age']<16 and x['skill'].get('грамотность',0)<100 and x.get('last_taught_day')!=s['day']][:3]:
            q['last_taught_day']=s['day']; old=q['skill'].get('грамотность',0); gain=min(2+int(tech_active('books'))+int(tech_active('records52')),100-old); tech_credit('records52',max(0,gain-2-int(tech_active('books')))); tech_credit('books',max(0,gain-2)); q['skill']['грамотность']=old+gain; s['community_stats']['lessons']+=1
    elif a=='heal':
        q=min((x for x in s['people'] if x['health']<90 and x.get('treated_day')!=s['day']),key=lambda x:x['health'],default=None)
        if q: q['treated_day']=s['day']; q['health']=min(100,q['health']+5); label+=' · '+q['name']
    elif a in ('day_off','social'):
        p['energy']=min(100,p['energy']+20)
        if a=='day_off' and p.get('last_day_off')!=s['day']:
            p['last_day_off']=s['day']; s['community_stats']['days_off']+=1
        if p.get('last_social_day')!=s['day']:
            pp=[q for q in s['people'] if q is not p and (q.get('home')==p.get('home') or q['id']==p.get('partner') or q.get('where')==p.get('where'))]
            if pp:
                q=min(pp,key=lambda q:p.get('social',{}).get(str(q['id']),0)); p.setdefault('social',{})[str(q['id'])]=min(100,p.get('social',{}).get(str(q['id']),0)+2)
                q.setdefault('social',{})[str(p['id'])]=min(100,q.get('social',{}).get(str(p['id']),0)+2)
                label+=' · '+q['name']; s['community_stats']['visits']+=1
            p['last_social_day']=s['day']
    elif a in ('literacy','apprentice','practice','intro'):
        if a=='literacy':
            k='грамотность'; gain=2 if s['school'] else 1
            if tech_active('books') and p['skill'].get(k,0)+gain<100: gain+=1; tech_credit('books',1)
            if tech_active('records52') and p['skill'].get(k,0)+gain<100: gain+=1; tech_credit('records52',1)
        elif a=='intro': k=p['dream']; gain=1
        elif a=='practice': k='защита (учебная)'; gain=1
        else:
            q=mentor_for(p); k=q['role'] if q else 'грамотность'; gain=2 if q else 1
            if q:
                p['mentor']=q['id']; q['aid']=min(2,q.get('aid',0)+1)
                s['community_stats']['help']+=1; label+=' · опыт '+k
        p['skill'][k]=min(100,p['skill'].get(k,0)+gain)
        s['community_stats']['lessons']+=1
        p['energy']=max(0,p['energy']-5)
    elif a=='play': p['energy']=min(100,p['energy']+8)
    elif a=='learn':
        masters=adults()
        if masters:
            q=next((q for q in masters if q['id']==p.get('mentor')),None) or max(masters,key=lambda q:sum(q['skill'].values())-20*sum(c.get('mentor')==q['id'] for c in s['people'] if c is not p))
            p['mentor']=q['id']; k=q.get('specialty') or q['role']; p['skill'][k]=min(min(100,p['age']*4),p['skill'].get(k,0)+0.25); label+=' · наставник '+q['name']
    if a=='build' and 'Дом готов' in label:bio58(p,'Завершён дом №'+str(s['houses']),s['day'])
    if a.startswith('craft:') and d['done']:bio58(p,'Создано · '+d['item'],s['day'])
    if a=='heal' and qty58('Травы') and q:
        add58('Травы',-1);q['health']=min(100,q['health']+3);label+=' · травы'
    pantry58()
    if a not in ('eat','rest','wait','learn','care','play','day_off','social','intro','literacy','apprentice','practice'): p['energy']=max(0,p['energy']-(8 if (a=='smelt' and p.get('specialty')=='кузнец') or (a=='build' and p.get('specialty')=='каменщик') else 12))
    skill={'cut':'лесоруб','deliver':'лесоруб','saw':'плотник','farm':'фермер','supply':'фермер','build':'строитель','smelt':'металлург','exp_search':'исследователь','guard':'страж'}.get(a)
    if skill and p['age']>=16:
        routine_skill_gain61(p,skill,.2)
        if p.get('aid',0)>0:
            p['aid']-=1; p['energy']=min(100,p['energy']+4); label+=' · помощь ученика'
    return label
def promote(p):
    if p['age']>=16 and p['role']=='ученик':
        p['role']=p['dream'] if p.get('dream') in ROLES else min(ROLES,key=lambda r:(sum(q['role']==r for q in adults())*6-p['skill'].get(r,0)/5,r!=ROLES[p.get('aptitude',p['id']%4)%4]))
        bio58(p,'Выбор ремесла · '+p['role'],s['day'])
        p['specialty']=p['role']; p['mentor']=None
        p['profile']=p['profile']+(' Теперь взрослая жительница.' if p['sex']=='f' else ' Теперь взрослый житель.')
        note(p['name']+(' выросла и выбрала профессию ' if p['sex']=='f' else ' вырос и выбрал профессию ')+p['role'])

def lifecycle():
    s['day']+=1; day=s['day']
    for key in s['wild58']:
        if key!='Камень' or day%7==0:s['wild58'][key]=min(12,s['wild58'][key]+1)
    if day%8==0:
        for k in ('river','wild','mountain','ruins'):
            if s['regions'][k]['found']: s['regions'][k]['remaining']=min(regions[k][4],s['regions'][k]['remaining']+2)
    s['age_clock']+=1
    years,s['age_clock']=divmod(s['age_clock'],364)
    s['world_year']+=years
    for p in list(s['people']):
        p['age_days']=p.get('age_days',0)+1
        gained,p['age_days']=divmod(p['age_days'],364)
        previous58=stage58(p); p['age']+=gained
        if stage58(p)!=previous58:bio58(p,stage58(p),day)
        if 7<=p['age']<16 and not p.get('dream'):
            p['dream']=ROLES[p['id']%len(ROLES)];p['dream_since']=day
            bio58(p,'Первая мечта · '+p['dream'],day)
        promote(p)
        if p['hunger']>=90: p['health']-=20
        else:
            roll=random.random()
            water=tech_active('water'); sanitation=water and tech_active('sanitation')
            threshold=.01 if sanitation else .015 if water else .025
            if roll<threshold: p['health']-=25; note(p['name']+(' заболела' if p['sex']=='f' else ' заболел'))
            else:
                if water and .015<=roll<.025: tech_credit('water',1)
                if sanitation and .01<=roll<.015: tech_credit('sanitation',1)
                gain=min(5,100-p['health']); p['health']+=gain
                if tech_active('clinic'):
                    extra=min(2,100-p['health']); p['health']+=extra; tech_credit('clinic',extra)
        if p['age']>=65:
            p['health']-=max(1,(p['age']-60)//4) if random.random()<12/364 else 0
            if p.get('care_day')==day-1 and p['hunger']<75:
                p['health']=min(100,p['health']+2)
        if p['health']<=0 or p['age']>=95:
            s['people'].remove(p);
            for d in s['projects']:
                if d['id']==p['id'] and not d['done'] and adults():
                    q=adults()[0]; d['id']=q['id']; q['assignment']=d['task']; q['specialty']=d['profession']
            if p.get('parcel58'):do58(p,'unload58')
            bio58(p,'Конец жизни',day)
            s['dead'].append(dict(p,death_day=day)); note(p['name']+(' умерла' if p['sex']=='f' else ' умер'))
            k={'лесоруб':'wood','строитель':'boards','фермер':'food'}.get(p.get('cargo_role',p['role']));
            if k: s[k]+=p['carry']
            heirs=[q for q in s['people'] if p['id'] in q['parents']] or s['people']
            if heirs:
                q=heirs[0]; q['coins']+=p['coins']; q['memory']=(q['memory']+[p['name']+(' умерла' if p['sex']=='f' else ' умер')+'; наследство получено'])[-64:]
            for q in s['people']:
                if q['partner']==p['id']: q['partner']=None
    pool=[p for p in adults() if 18<=p['age']<=(45 if p['sex']=='f' else 55) and p['partner'] is None]
    for p in pool:
        if p['partner'] is not None: continue
        q=next((q for q in pool if q['partner'] is None and compatible(p,q)),None)
        if q: bio58(p,'Семья · '+q['name'],day);bio58(q,'Семья · '+p['name'],day);p['partner']=q['id']; q['partner']=p['id']; note(p['name']+' и '+q['name']+' создали семью')
    assign_homes()
    # Deliveries are tied to an absolute day and consumed once. Disabling conception
    # does not erase existing pregnancies. Reserve a population place when conceiving.
    for p in list(s['people']):
        expected=p.get('pregnancy52')
        if not expected or day<expected['due']: continue
        p.pop('pregnancy52')
        i=s['next_id']; s['next_id']+=1; s['births']+=1
        p['birth_day']=day; p['last_birth_year']=s['world_year']+s['age_clock']/364
        at=home(p)
        x,y=places[at]
        sex=random.choice(['m','f'])
        child=dict(id=i,name=child_name(i,sex),role='ученик',profile='Любознательный ребёнок',style=p['style'],coins=0,hunger=20,energy=100,health=100,age=0,age_days=0,sex=sex,parents=[p['id'],expected['father']],partner=None,birth_day=-10,last_birth_year=s['world_year']-3,care_day=-1,skill={},memory=[],x=x,y=y,where=at,home=p['home'],carry=0,cargo_role='ученик',action='Родилась' if sex=='f' else 'Родился',target=None)
        bio58(child,child['action'],day)
        for parent in s['people']:
            if parent['id'] in child['parents']:bio58(parent,'Рождение ребёнка · '+child['name'],day)
        s['food']-=min(2,s['food']); pantry58(); s['people'].append(child)
        note(('Родилась ' if sex=='f' else 'Родился ')+child['name']+' · родители '+p['name']+' и '+expected['name'])
        assign_homes()
    rate=s['birth_rate']/100
    chance=1-(1-rate)**(1/28)
    for p,q in fertile_pairs():
        if birth_block(p,q) or random.random()>=chance: continue
        p['pregnancy52']=dict(due=day+273,father=q['id'],name=q['name'])
        note('Семья ждёт ребёнка · '+p['name']+' и '+q['name'])
    d=demographic()
    old=s['demographic_memory'][-1] if s['demographic_memory'] else {}
    if any(d[k]!=old.get(k) for k in ('risk','children','elders','pairs','future_pairs','population')) or day-old.get('day',-30)>=12:
        record=dict(d,day=day,births=s['births'],deaths=len(s['dead']))
        s['demographic_memory']=(s['demographic_memory']+[record])[-60:]
        if d['risk']!=old.get('risk'):
            note('Выживание · '+d['explanation']+' · '+d['reason'])


# Архитектор предлагает данные, а не исполняемый код. Новые профессии —
# специализации поверх базовых профессий, чтобы не разрушать экономику.
council_pending=None
council_role="Архитектор"

def council_eligible():
    return [p for p in adults() if not p['carry'] and not p.get('caregiver') and not emergency(p) and not (p['role']=='фермер' and s['food']<len(s['people'])*3) and not (s.get('expedition') and s['expedition'].get('id')==p['id'])]

def architect():
    global brain_task, council_pending, council_role, brain_retry_at, council_deadline
    for d in s['projects']:
        if not d['done'] and not any(p['id']==d['id'] for p in adults()) and adults():
            q=min(adults(),key=lambda p: (p['hunger'], -p['energy']))
            d['id']=q['id']; q['assignment']=d['task']; note('Проект передан '+q['name'])
    if not survival_priority() and not s['gemma_enabled'] and s['day']-s['tech_last_rule_day']>=5 and not any(not d['done'] for d in s['projects']):
        kk=tech_choices(); qq=council_eligible()
        if kk and qq:
            k=kk[0]; q=min(qq,key=lambda x:(x['role']!=TECH[k][2],x['hunger'],-x['energy']))
            project_worker(q,k); s['tech_last_rule_day']=s['day']; note('Правила · проект '+TECH[k][0])
    crisis=survival_priority()
    if s['turn']%16==0:
        if crisis and survival_order()=='security' and s['done']: s['defense']=True
        aa=adults()
        for p in aa:
            if p.get('specialty','').casefold()=='строитель' and p['role']!='строитель' and not any(not d['done'] and d['id']==p['id'] for d in s['projects']): p['specialty']=p['role']
        for role in ROLES[:4]:
            if not any(p['role']==role for p in aa):
                q=next((p for p in aa if not p['carry'] and not p.get('training59') and p.get('specialty') not in ('лекарь','учитель') and sum(x['role']==p['role'] for x in aa)>1),None)
                if q: q['role']=role; note('Управляющий · '+q['name']+' освоил '+role)
        if s['food']<len(s['people'])*2 and len(aa)>4 and sum(p['role']=='фермер' for p in aa)<2:
            q=next((p for p in aa if not p['carry'] and p['role']!='фермер' and sum(x['role']==p['role'] for x in aa)>1),None)
            if q: q['role']='фермер'; note('Управляющий · усилено производство еды')

# One bounded plan for the whole settlement. No model text is executed.
FOCUS={'Снабжение':'food','Жильё':'housing','Защита':'security','Обучение':'education','Здоровье':'care','Технологии':'monitor','Ремёсла':'monitor'}
JOBS={'промысел':('unload58','field:'),
 'практика':('train50',),'лесопосадка':('plant',),'плавка':('smelt',),'снабжение':('supply','farm'),'древесина':('deliver','cut','plant'),
 'доски':('saw',),'строительство':('build','take','expand'),
 'охрана':('guard','fire','plan_fence'),'лечение':('heal','eldercare'),
 'уроки':('teach',),'проект':('craft:',),'отдых':('rest','social','day_off'),
 'разведка':('exp_search','exp_return'),'грамота':('literacy',),
 'тренировка':('practice',),'игра':('play',),'с семьёй':('care','social','play','rest')}
# Reserve targets trigger production. A final batch may exceed the target;
# committed goods and cargo are never discarded or counted twice.
BUILD50={'Склад':('storehouse',10),'Учебный двор':('yard',8)}
def reserve50():
    large='storehouse' in s['sites50']
    return {'food':len(s['people'])*(8 if large else 6),'wood':24 if large else 16,'boards':36 if large else 24}

def stock50(key):
    role={'wood':'лесоруб','food':'фермер'}.get(key)
    return s[key]+(sum(p['carry'] for p in s['people'] if p.get('parcel58') in FOODS58) if key=='food' else 0)+(sum(p['carry'] for p in s['people'] if p.get('cargo_role')==role) if role else 0)

def allowance50():
    if not s['done'] or s['expand'] or s['community_build'] or s['threat'] or s['damage'] or need_housing() or s['food']<2*len(s['people']): return []
    reserved=sum(d['cost'] for d in s['projects'] if not d['done'] and d['material']=='boards' and not d.get('progress'))
    return [name for name,(kind,cost) in BUILD50.items() if kind not in s['sites50'] and s['boards']-reserved>=cost and any(p['role']=='строитель' for p in adults())]

def shortages50():
    aa=adults()
    need={role:1 for role in ROLES}
    need['лекарь']=1
    if any(7<=p['age']<16 for p in s['people']): need['учитель']=1
    if s['food']<len(s['people'])*3 and len(aa)>=5: need['фермер']=2
    if construction_need()>=8 and len(aa)>=6: need['строитель']=2
    result=[]
    for k,target in need.items():
        have=sum(p['role']==k if k in ROLES else p.get('specialty')==k for p in aa)
        if have<target: result.append(f'{k} {have}/{target}')
    return result

def can_train50(p):
    return (p['age']>=16 and p.get('training50')!=s['day'] and p['skill'].get(p['role'],0)<100
            and not s['threat'] and p['energy']>45 and p['hunger']<55)

def can_saw50():
    reserved=sum(d['cost'] for d in s['projects'] if not d['done'] and d['material']=='wood' and not d.get('progress'))
    return not wood_risk() and s['wood']>=4+reserved and s['boards']<reserve50()['boards']

def sites_text50():
    d=s['community_build']
    names=[name for name,(kind,_) in BUILD50.items() if kind in s['sites50']]
    active=(d.get('name') or ('Школа' if d['kind']=='school' else 'Второй этаж'))+f" {d['progress']}/{d['cost']}" if d else ('Дом' if s['expand'] or not s['done'] else 'нет')
    return 'Построено · '+(', '.join(names) or '—')+' · Стройка · '+active

def idle50():
    return [p['name']+' ×'+str(p['idle50']) for p in s['people'] if p.get('idle50')]

def track50(p,a,chosen,domestic):
    # Count actual lost work opportunities, not sleep, family duties or scheduled meals.
    free=(p['age']>=16 and not night() and not p.get('caregiver') and not p.get('day_off')
          and not p['carry'] and p['energy']>=65 and p['hunger']<55 and p['health']>=80)
    blocked=free and a=='wait'
    if blocked: p['idle50']=p.get('idle50',0)+1
    elif not domestic: p['idle50']=0
    if not director_live(): return
    plan=s['director']
    if blocked: plan['idle']+=1
    if not domestic and not chosen: plan['other']+=1
    if chosen and not domestic:
        if p.get('name') not in plan['workers']: plan['workers'].append(p['name'])
        plan['actions'][a]=plan['actions'].get(a,0)+1

def grade50(plan):
    actions=plan['actions']
    relevant={'Обучение':['intro','apprentice','literacy','teach','practice','train50'],
              'Защита':['guard','fire','plan_fence','build'],'Жильё':['take','build','expand'],
              'Здоровье':['heal','eldercare'],'Снабжение':['supply','farm'],
              'Технологии':['craft:'],'Ремёсла':['cut','saw','deliver','smelt','train50','plant','build','craft:','exp_return']}
    hits=sum(n for a,n in actions.items() if a.split(':')[0]+(':' if a.startswith('craft:') else '') in relevant[plan['focus']])
    total=plan['work']+plan['other']+plan['idle']
    if not total: return 'Пока нет рабочих ходов'
    verdict='есть прогресс' if hits else 'нет действий по цели'
    if not hits and (plan['effects'].get('открытия') or plan['effects'].get('дома')):
        verdict+=' · есть результат по другой задаче'
    return f"{plan['focus']} · {verdict} ({hits}) · работа по плану {plan['work']}/{total} · простои {plan['idle']}" 

def guidance50(job):
    return [job['fields'][0]]+job['menus']+[list(job['recipients'])]

def choices_for(p):
    if p['age']<7: return ['с семьёй']
    if p['age']<16:
        k=p.get('dream')
        paths=[k] if k in ROLES and s['day']-p.get('dream_since',-90)<28 else list(ROLES)
        paths.sort(key=lambda r:r!=k)
        menu=['учусь: '+r for r in paths if p['skill'].get(r,0)<100]
        if p['skill'].get('грамотность',0)<100: menu.append('грамота')
        if p['age']>=12 and p['skill'].get('защита (учебная)',0)<100: menu.append('тренировка')
        return menu+['игра']
    if p.get('caregiver'): return ['с семьёй']
    if p.get('parcel58'):return ['промысел']
    if p['carry']:
        return [{'строитель':'строительство','лесоруб':'древесина','фермер':'снабжение'}.get(p.get('cargo_role',p['role']),'снабжение')]
    jobs={'лесоруб':['древесина'],'строитель':['строительство'],'торговец':['доски'],'фермер':['снабжение'],**{r:['промысел'] for r in FIELD58}}[p['role']][:]
    jobs+= {'лекарь':['лечение'],'учитель':['уроки'],'плотник':['доски']}.get(p.get('specialty'),[])

    if any(not d['done'] and d['id']==p['id'] for d in s['projects']): jobs+=['проект']
    if s["done"] and s['threat']: jobs.append('охрана')
    if not any(q['health']<90 for q in s['people']) and 'лечение' in jobs: jobs.remove('лечение')
    if not any(7<=q['age']<16 and q['skill'].get('грамотность',0)<100 for q in s['people']) and 'уроки' in jobs: jobs.remove('уроки')
    if not construction_need() and not need_housing() and not allowance50() and 'строительство' in jobs: jobs.remove('строительство')
    if 'доски' in jobs and not need() and (s['wood']<2 or wood_risk()): jobs.remove('доски')
    if 'доски' in jobs and not can_saw50() and s['boards']>=8 and not need() and not any(not d['done'] and d['material']=='boards' for d in s['projects']): jobs.remove('доски')
    if 'древесина' in jobs and s['trees']>=25 and stock50('wood')>=reserve50()['wood'] and not need(): jobs.remove('древесина')
    if qty58('Топор') and frame_needed58() and p['role']=='строитель' and 'строительство' not in jobs:jobs.append('строительство')
    if p['role']=='торговец' and s['ore']>=2 and s['wood']>=1 and s['iron']<4: jobs.append('плавка')
    if s['done'] and not s['expedition'] and any(not d['found'] or d['remaining']>0 for d in s['regions'].values()): jobs.append('разведка')
    if can_train50(p): jobs.append('практика')
    if s['trees']<25: jobs.append('лесопосадка')
    if stock50('food')<reserve50()['food']: jobs.append('снабжение')
    else: jobs=[v for v in jobs if v!='снабжение']
    preference=mind51(p)['preferred']
    if preference in jobs: jobs.insert(0,preference)
    if wood_risk() and 'древесина' in jobs: jobs.insert(0,'древесина')
    return list(dict.fromkeys(jobs+['отдых']))

def signature(p):
    return (p['role'],p.get('specialty'),p['profile'],p['style'],p['age'])
def director_live():
    plan=s.get('director',{})
    return bool(plan and s['gemma_enabled'] and s['clock_hours']<plan.get('until53',0))
def order(p):
    return p.get('order','') if director_live() and p.get('round')==s['director']['id'] and list(signature(p))==p.get('stamp') else ''

def director_choice(p,valid):
    job=order(p)
    if not job: return None,''
    if job=='отдых' and p['energy']>=80 and any(v[0] not in ('rest','social','day_off','eat','wait') for v in valid):
        return None,'силы восстановлены'
    if job=='строительство' and s['damage'] and not p['carry'] and not s['boards']: return None,'для ремонта нужны доски'
    if emergency(p) or p['hunger']>=60 or p['energy']<=35 or p['health']<55: return None,'восстановление'
    if stock50('food')<2*len(s['people']) and p['age']>=16 and not p['carry'] and job!='снабжение': return None,'дефицит еды'
    keys=JOBS.get(job,())
    if job.startswith('учусь: '):
        keys=('apprentice','intro')
    if len(valid)==1 and valid[0][0] in ('rest','eat','care','day_off','gate','guard'):
        return None,'распорядок дня'
    if job=='проект' and not any(v[0].startswith('craft:') for v in valid): return None,'ожидание ресурсов'
    for key in keys:
        for v in valid:
            if v[0]==key or key=='field:' and v[0].startswith(key) or key=='craft:' and v[0].startswith(key):
                return v,'план №'+str(p['round'])+' · '+job
    if job=='строительство' and not p['carry'] and not s['boards']:
        return None,'жду доски · на лесопилке брёвен '+str(s['wood'])
    if job=='доски' and wood_risk(): return None,'распил отложен · бережём брёвна'
    if job.startswith('учусь: ') and not p.get('mentor'): return None,'нужен наставник'
    if job=='древесина' and not s['trees'] and not p['carry']: return None,'нет зрелых деревьев'
    return None,'поручение сейчас недоступно'

def outcome(plan):
    return grade50(plan)+' · '+f"№{plan['id']} {plan['focus']} · еда {s['food']-plan['stock']:+} · дома {s['houses']-plan['homes']:+} · повреждения {s['damage']-plan['damage']:+} · по заданиям {plan['hits']} · "+effects(plan)

def effects(plan):
    return ', '.join(f'{k} +{v:g}' for k,v in plan['effects'].items()) or 'измеримых результатов пока нет'

def record_effects(before,a,p):
    plan=s['director']
    gains={'еда доставлена':s['food']-before['food'],'доски':s['boards']-before['boards'],'брёвна':s['wood']-before['wood'],'ремонт':before['damage']-s['damage'],'дома':s['houses']-before['houses'],'открытия':sum(d['done'] for d in s['projects'])-sum(d['done'] for d in before['projects'])}
    prior={q['id']:q for q in before['people']}
    if a=='train50': gains['навыки взрослых']=p['skill'][p['role']]-prior[p['id']]['skill'].get(p['role'],0)
    if a=='plant': gains['деревья']=s['trees']-before['trees']
    if a=='build': gains['уложено досок']=max(0,prior[p['id']]['carry']-p['carry']-max(0,s['boards']-before['boards']))
    if a.startswith('craft:'): gains['этапы проекта']=1
    if a=='build': gains['постройки']=len(s['sites50'])-len(before['sites50'])
    if a=='smelt': gains['железо']=s['iron']-before['iron']
    if a=='heal': gains['здоровье']=sum(q['health']-prior[q['id']]['health'] for q in s['people'])
    if a=='exp_return':
        for key,title in [('ore','руда'),('knowledge','знания')]:
            gains[title]=s[key]-before[key]
    if a in ('intro','apprentice','literacy','practice','teach'):
        gains['навыки детей']=sum(q['skill'].get(k,0)-prior[q['id']]['skill'].get(k,0) for q in s['people'] if q['age']<16 for k in q['skill'])
    for k,v in gains.items():
        if v>0: plan['effects'][k]=plan['effects'].get(k,0)+v

# A goal is measured from committed changes, independent of who performed the action.
HORIZONS={'Неделя':7,'Месяц':28,'Год':364}
METRICS={'Доставка еды':'supply','Распил досок':'saw','Обучение детей':'education','Открытия':'research'}
def targets():
    names=['Доставка еды','Распил досок']
    if any(7<=p['age']<16 for p in s['people']): names.append('Обучение детей')
    if any(tech_status(k) in ('available','working','materials') for k in TECH): names.append('Открытия')
    return names

def count_work(before,p,a):
    # Sorting chores separately prevents sleep and meals diluting work statistics.
    units={'supply':s['food']-before['food'],'saw':s['boards']-before['boards'],
           'research':sum(bool(d['done']) for d in s['projects'])-sum(bool(d['done']) for d in before['projects'])}
    if a in ('intro','literacy','apprentice','practice','teach'):
        old={q['id']:q['skill'] for q in before['people']}
        units['education']=sum(v-old[q['id']].get(k,0) for q in s['people'] if q['age']<16 for k,v in q['skill'].items())
    for g in s['goals49'].values():
        if s['day']<g['due']:
            g['value']+=max(0,units.get(METRICS[g['name']],0))

def progress49():
    return [f"{h} · {g['name']} {g['value']:g}/{g['target']} · "+('выполнено' if g['value']>=g['target'] else 'осталось дней '+str(max(0,g['due']-s['day']))) for h,g in s['goals49'].items()]

def renew_goals(job,values):
    for h,name in zip(job['renew'],values):
        days=HORIZONS[h]
        old=s['goals49'].get(h)
        if old:
            line=f"{h} · {old['name']} {old['value']:g}/{old['target']} · "+('выполнено' if old['value']>=old['target'] else 'цель не достигнута')
            s['diary49']=([line]+s['diary49'])[:36]
        target={'Доставка еды':days*len(s['people']),'Распил досок':{7:4,28:12,364:32}[days],
                'Обучение детей':{7:5,28:20,364:60}[days],'Открытия':{7:1,28:2,364:4}[days]}[name]
        if name=='Открытия': target=min(target,sum(not tech_active(k) for k in TECH))
        s['goals49'][h]=dict(name=name,target=target,due=s['day']+days,value=0)

def priorities():
    # Only genuine current needs enter the model's short-term menu.
    n=len(s['people'])
    result=[]
    if s['food']<2*n: return ['Снабжение']
    if s['threat'] or s['damage']: result.append('Защита')
    if any(q['health']<90 for q in s['people']): result.append('Здоровье')
    if not s['done'] or need_housing() or s['expand'] or (s['community_build'] or {}).get('kind')=='floor': result.append('Жильё')
    if any(7<=q['age']<16 for q in s['people']): result.append('Обучение')
    if stock50('food')<reserve50()['food']: result.append('Снабжение')
    if tech_choices() or any(not d['done'] for d in s['projects']): result.append('Технологии')
    return result+['Ремёсла']

def project_info():
    pending=next((d for d in s['projects'] if not d['done']),None)
    if pending: return 'В работе · '+pending['item']+' '+str(pending.get('progress',0))+'/3'
    labels={'school':'нужна школа','materials':'нет свободных материалов','locked':'не выполнены условия','depleted':'месторождение исчерпано','available':'доступно'}
    return ' · '.join(TECH[k][0]+' — '+labels.get(tech_status(k),tech_status(k)) for k in TECH if not tech_active(k)) or 'Все технологии освоены'

def alternatives(menu):
    return '('+' | '.join(json.dumps(v,ensure_ascii=False) for v in menu)+')'

def grammar49(fields,explain=False,short=False):
    # No arbitrary text is accepted as a command. Permit a complete short sentence.
    rule='root ::= '+' " | " '.join(map(alternatives,fields))
    suffix=r' " | " [^.!?\r\n|]{1,300} [.!?]'
    return rule+((suffix.replace('300','120') if short else suffix) if explain else '')

def decode49(raw,fields,explain=False):
    if not isinstance(raw,str): raise ValueError('Пустой ответ')
    parts=[v.strip() for v in raw.split('|')]
    reason=parts.pop() if explain else ''
    if len(parts)!=len(fields) or any(v not in menu for v,menu in zip(parts,fields)):
        raise ValueError('Неизвестная команда или пропущено поручение')
    if explain and (len(reason)<2 or len(reason)>301 or reason[-1] not in '.!?' or '\n' in reason):
        raise ValueError('Объяснение не завершено')
    return parts,reason

# One ruler, one calendar. Only committed actions change the resource ledger.
VISIONS={'Торговый центр':'пополнять запасы, развивать торговлю и обмен опытом',
         'Крепость':'держать ограду в порядке и обучать защите',
         'Образованное общество':'обучать ремеслу и развивать школу',
         'Производственное поселение':'поддерживать запас сырья, развивать технологии'}
KEYS51=('food','wood','boards')
def feedback51(p):
    # A separate working memory keeps the player's profile intact.
    notes=p.get('lessons51',[])
    if not notes: return ''
    last=notes[-1]
    return last['task']+' · '+(last['result'] or last.get('obstacle') or 'нет подтверждения')

def metrics51():
    entries=s['journal51']
    closed=[e for e in entries if e['summary']]
    complete=sum(bool(e['result']) and e['task']==e['blessed'] for e in closed if e['person'] is not None)
    total=sum(e['person'] is not None for e in closed)
    changed=sum(e['task']!=e['blessed'] for e in closed if e['person'] is not None)
    helped=sum(bool(e.get('work51')) for e in closed)
    edited=sum(bool(e['fixes']) for e in closed)
    elapsed=[e['seconds'] for e in entries[:5] if e.get('seconds')]
    return [f'Завершено планов {len(closed)} · с работой по плану {helped} · с замечаниями {edited}',
            f'Начали дело по благословению {complete}/{total} · переназначено {changed}',
            ('Последние планы · %.1f с в среднем'%(sum(elapsed)/len(elapsed)) if elapsed else 'Ожидаем первый план'),
            'Простой · '+(', '.join(idle50()) or 'нет')]

def forecast51():
    days=s['ledger51'][-3:]
    rates={k:sum(d[k] for d in days)/len(days) if days else 0 for k in KEYS51}
    return {k:round(s[k]+3*rates[k],1) if days else None for k in KEYS51}

def wood_risk():
    future=forecast51()['wood']
    return stock50('wood')<max(4,reserve50()['wood']//3) or (future is not None and future<2 and stock50('wood')<reserve50()['wood'])

def ledger51(before,a):
    bucket=s['today51']
    for k in KEYS51:
        delta=s[k]-before[k]
        bucket[k]+=delta
        if delta<0:
            cause={'eat':'питание','saw':'распил','take':'на стройку','fire':'костёр','smelt':'плавка'}.get(a,'изготовление' if a.startswith('craft:') else 'прочие потери')
            if k=='food' and a!='eat': cause='потери еды'
            bucket['spent'][cause]=bucket['spent'].get(cause,0)-delta
    bucket['ticks']+=1
    if s['day']!=before['day']:
        if bucket['full']:
            s['ledger51']=(s['ledger51']+[bucket])[-7:]
        s['today51']=dict(food=0,wood=0,boards=0,spent={},ticks=0,full=True)

def economics51():
    f=forecast51()
    return ('Через 3 дня по текущему темпу · еда %g · брёвна %g · доски %g'%(f['food'],f['wood'],f['boards']) if f['wood'] is not None else 'Для прогноза нужны полные игровые сутки')+(' · риск нехватки брёвен' if wood_risk() else '')

def mind51(p):
    m=p.get('life51',{})
    likes=m.get('wins',{})
    best=max(likes,key=likes.get,default='')
    dream=p.get('dream')
    target=dream if dream in ROLES else p['role']
    points=p['skill'].get(target,0)
    aim=('Освоить '+target+' до '+str(min(100,int(points//10+1)*10))+'%') if points<100 else 'Помогать ученикам'
    if p['age']<7: aim='Расти рядом с семьёй'
    mood='ищет другое дело' if m.get('confidence',0)<-2 else 'уверен в ремесле' if m.get('confidence',0)>3 else 'присматривается'
    social=p.get('social') or {}
    friends=[q for q in s['people'] if social.get(str(q['id']),0)>0 and q is not p]
    close=max(friends,key=lambda q:social[str(q['id'])])['name'] if friends else '—'
    return dict(aim=aim,mood=mood,preferred=best,friend=close,trait='настойчивость' if m.get('confidence',0)>5 else 'осторожность' if m.get('confidence',0)<-3 else styles.get(p['style'],('Баланс',))[0])

def learn51(p,a,chosen,domestic,result):
    m=p.setdefault('life51',dict(wins={},confidence=0,history=[],failures=0))
    if a=='wait' and p.get('idle50') and not night():
        m['failures']+=1
        m['confidence']=max(-8,m['confidence']-1)
        event='Простой · '+p.get('order','нет поручения')
    elif not domestic:
        key=p.get('order') if chosen else next((k for k,v in JOBS.items() if a in v),None)
        if key: m['wins'][key]=m['wins'].get(key,0)+1
        if chosen: m['confidence']=min(8,m['confidence']+1)
        event=result
    else: event=None
    if event: m['history']=(m['history']+[f"День {s['day']} · {event}"])[-6:]
    notes=p.get('lessons51',[])
    if notes and notes[-1]['id']==p.get('round') and not notes[-1]['result'] and order(p):
        last=notes[-1]
        if chosen: last['result']=result
        elif not domestic or a=='wait':
            last['obstacle']=p.get('blocked51') or 'другое занятие'
            if s['journal51'] and s['journal51'][0]['id']==last['id']:
                s['journal51'][0]['obstacle']=last['obstacle']
    if chosen:
        for item in s['journal51']:
            if item['id']==p.get('round') and item['person']==p['id'] and item['task']==p.get('order'):
                if not item['result']:
                    item['result']=result
                    audit_exchange(dict(event='blessing_done',id=item['id'],name=p['name']),dict(result=result),0,None)
                break

def petition51():
    # Least recently heard first, then urgent needs. Age seven is the school threshold.
    pool=[p for p in s['people'] if p['age']>=7]
    if not pool: return dict(name='поселение',person=None,text='Как пережить этот день?',prior='')
    def rank(p):
        return (p.get('heard51',-1),p.get('guide_day50',-1),p['health']>=80,-p.get('idle50',0),p['id'])
    q=min(pool,key=rank)
    if q['health']<80: text='Я болею. Как мне восстановить силы?'
    elif q['age']<16: text='Моя мечта — '+str(q.get('dream') or 'найти своё ремесло')+'. Чему мне учиться дальше?'
    elif q.get('idle50'): text='Я жду работу уже '+str(q['idle50'])+' ходов. Чем мне помочь?'
    elif q.get('lessons51') and not q['lessons51'][-1]['result'] and q['lessons51'][-1].get('obstacle'):
        text='Не удалось выполнить поручение «'+q['lessons51'][-1]['task']+'». Как поступить теперь?'
    elif q.get('caregiver'): text='Сегодня я присматриваю за детьми. Как поддержать семью?'
    elif wood_risk() and q['role']=='лесоруб': text='В запасе мало брёвен. Как помочь поселению?'
    else: text='Я хочу развиваться. '+mind51(q)['aim']+' — что мне сделать сегодня?'
    return dict(name=q['name'],person=q['id'],text=text,prior=q.get('guide50',''),last=feedback51(q)[:90],detail=f"{q['age']} лет, {q['role']}, {mind51(q)['mood']}, цель {mind51(q)['aim']}, прошлое дело {q.get('order','—')}, выполнено {q.get('hits',0)} раз")

def chronicle51(job,plan,recipient,advice):
    req=job['petition']
    if recipient: recipient['heard51']=plan['id']
    task=recipient.get('order') if recipient else ''
    item=dict(id=plan['id'],day=s['day'],goal=plan['focus'],original=plan['proposed'],reason=plan['reason'],
              check=job.get('check51',''),name=req['name'],person=req['person'],prayer=req['text'],answer=advice,
              task=task,blessed=job.get('blessed',''),result='',fixes=plan['fixes'][:],summary='',vision=s['vision51']['name'])
    item.update(seconds=round(time.monotonic()-job['start'],1),work51=0,obstacle='',project=plan['project'],arrival=plan['arrival'])
    if recipient:
        notes=recipient.setdefault('lessons51',[])
        notes.append(dict(id=plan['id'],day=s['day'],task=task,advice=advice,result='',obstacle=''))
        del notes[:-4]
    s['journal51']=([item]+s['journal51'])[:60]
    audit_exchange(dict(event='prayer',id=plan['id']),item,0,None)

def epoch52():
    if tech_active('lamps52'): return dict(level=4,name='Инфраструктура',next='Дальнейшие ремёсла и рунический фонарь')
    if tech_active('wheel_mill52'): return dict(level=3,name='Механизация',next='Общинный архив и освещение')
    if tech_active('axe') or tech_active('saw'): return dict(level=2,name='Ремесленная эпоха',next='Водяная лесопилка: река, пила и тележка')
    if s['houses']: return dict(level=1,name='Первое поселение',next='Обработка железа и ремёсла')
    return dict(level=0,name='У истоков',next='Достроить первый дом')

def append_chapter52(plan):
    # Only accept_plan calls this, after validating genuine local model output.
    entry=dict(source='Gemma',plan=plan['id'],day=s['day'],hour=round(hour(),2),era=epoch52()['name'],
               story=plan['reason'][:300],decision=plan['proposed'],applied=plan['focus'],project=plan['project'])
    s['book52']=([entry]+s['book52'])[:50]

def journal_lines51():
    lines=[economics51(),'Курс · '+s['vision51'].get('name','выбирается'),
           'Глава · '+epoch52()['name']+' · следующий рубеж: '+epoch52()['next']]
    lines.extend(metrics51())
    for e in s['book52'][:8]:
        lines.append(f"Замысел Gemma №{e['plan']} · {e['era']} · {e['story']}")
    for e in s['journal51']:
        lines.extend(['',f"№{e['id']} · день {e['day']} · {e['original']} → {e['goal']}",e['reason'],e.get('project',''),e.get('arrival',''),'Проверка · '+e['check'],
                      e['name']+' · '+e['prayer'],'Gemma · '+e['answer'],'Выбор Gemma · '+e['blessed'],'Поручение · '+e['task'],'Исполнение · '+(e['result'] or e.get('obstacle') or 'не зафиксировано'),*e['fixes'],e['summary']])
    return lines

def crisis53():
    return bool(s['threat'] or s['food']<2*len(s['people']) or any(p['health']<45 for p in s['people']))

COUNCIL_CLOCK_BUDGET53=6.0

def council_clock_left53():
    if s['auto51'] and s['gemma_enabled'] and council_pending is not None:
        # clock53 belongs to this particular world snapshot, not the last HTTP probe.
        return max(0.0,round(council_pending['clock53']+COUNCIL_CLOCK_BUDGET53-s['clock_hours'],9))
    return None

def council_clock_held53():
    return running and not error and council_clock_left53()==0.0

def rate51():
    if not s['auto51']: return s['speed']
    if not s['gemma_enabled']: return .25 if crisis53() else 1
    if council_pending:
        # Slow progressively on an unexpectedly long request, while keeping time moving.
        age=max(0,s['clock_hours']-council_pending['clock53'])
        estimate=max(12,s['latency51'],time.monotonic()-council_pending['start'])
        pace=min(1,4/estimate,max(.001,(COUNCIL_CLOCK_BUDGET53-age)/15))
    else:
        pace=1 if gemma_health[0]=='ready' else .25
    return round(min(.1 if crisis53() else 1,pace),4)

def status53():
    detail='Авто' if s['auto51'] else 'Вручную'
    if failures59:detail+=' · сбой генерации · '+('действует прежний план' if director_live() else 'действуют правила')
    if s['auto51'] and crisis53(): detail+=' · опасность'
    if council_pending:
        age=s['clock_hours']-council_pending['clock53']
        detail+=f" · {council_pending['stage']} · прошло {age:.1f} игр. ч"
        if council_clock_held53(): detail+=' · часы ждут окончания плана'
    if director_live():
        detail+=f" · план ещё на {s['director']['until53']-s['clock_hours']:.1f} ч"
    elif not council_pending and not failures59: detail+=' · действуют правила'
    if not s['auto51'] and s['gemma_enabled'] and s['latency51']*s['speed']>=24:
        detail+=' · план может устареть, выбери Авто'
    detail+=f" · v0.62 · принято планов {s['plans56']} · лично Gemma {s['assigned56']} · по общему плану {s['body57']}"
    return detail+' · устаревших планов '+str(s['stale53'])


def route57(p,menu,goal):
    # Rank feasible shifts on a locked snapshot. Only apply() transfers resources.
    if len(menu)==1: return menu[0]
    if p['age']<16:
        wish='учусь: '+str(p.get('dream'))
        if p['energy']<40: return 'игра'
        if 'грамота' in menu and (s['day']+p['id'])%3==0: return 'грамота'
        if goal=='Защита' and 'тренировка' in menu: return 'тренировка'
        return wish if wish in menu else menu[0]
    pref=[]
    if s['threat']: pref+=['охрана']
    if any(q['health']<90 and q.get('treated_day')!=s['day'] for q in s['people']): pref+=['лечение']
    if stock50('food')<2*len(s['people']): pref+=['снабжение']
    pref+=['проект']
    if shortage59() and s['ore']>=2:pref+=['плавка']
    if goal=='Обучение': pref+=['уроки']
    if p['role'] in FIELD58: pref+=['промысел']
    if p['role']=='фермер': pref+=['снабжение']
    if construction_need()>boards_in_transit() or goal=='Жильё':
        if s['boards'] or need_housing(): pref+=['строительство']
        if need() and s['wood']>=2: pref+=['доски']
        if need(): pref+=['древесина']
    if wood_risk(): pref+=['древесина']
    if goal=='Технологии': pref+=['плавка','доски']
    if goal=='Снабжение' and (p['role']=='фермер' or not any(q['role']=='фермер' and not q.get('caregiver') and not q.get('day_off') for q in adults())):
        pref+=['снабжение']
    if goal=='Ремёсла':pref+=['плавка','уроки','промысел','практика']
    pref+=['уроки',menu[0],'древесина','доски','лесопосадка','практика','снабжение']
    return next((t for t in pref if t in menu),menu[0])

def shift57(p,valid):
    # Rota duty is selected by options(), not a reassignment from the plan.
    if len(valid)==1 and valid[0][:2]==('guard','Ночное дежурство'): return None
    # Keep personal instructions intact. A temporary substitute never earns direct credit.
    if not order(p) or (order(p)=='отдых' and p['energy']<80) or emergency(p) or p['energy']<=35 or p['health']<55 or p['hunger']>=60: return None
    keys=['supply','deliver','build','heal']
    if shortage59():keys+=['smelt']
    if s['threat']: keys+=['guard','fire']
    if construction_need()>boards_in_transit(): keys+=['take','saw','cut']
    keys+=['teach','farm','saw','cut','plant','literacy','apprentice','intro','practice','train50']
    return next((v for k in keys for v in valid if v[0]==k),None)

# One user message remains compatible with the same local model chat template.
# Keep identical instructions first across council and personal requests on one
# server slot; the first changing token should be a fact, never a role label.
NOVA_PROMPT_PREFIX61=('Ты Нова, управляешь поселением. Выбирай по фактам: не выдумывай '
                      'количества, учитывай запасы, здоровье и доступные действия. '
                      'Не повторяй выполненное.\n')
NOVA_COUNCIL_PREFIX61=(NOVA_PROMPT_PREFIX61+'Совет: если железа мало, добудь руду в горах и '
                       'выплави железо. Для пособий нужна школа. Гипотеза запускает поиск '
                       'нового связующего.\n')
NOVA_PERSONAL_PREFIX61=(NOVA_PROMPT_PREFIX61+'Личное наставление: выбери занятие и дай один '
                        'конкретный совет на ты. Формат: занятие | совет до 15 слов.\n')

def council_menu61(fields,renew):
    labels=['Цель','Проект','Кандидат','Стройка','Курс','Ресурс','Сначала','Затем','Переобучить']+renew
    return '\n'.join(k+' — '+' / '.join(v) for k,v in zip(labels,fields))

def advise57(job,strategy,orders,ask,data):
    job['stage']='Личное наставление'
    req=job['petition']
    idx=list(job['ids']).index(req['person']) if req['person'] is not None else 0
    menu=list(dict.fromkeys([orders[idx]]+job['menus'][idx]))
    job['check51']='Распределение по профессиям, грузам и запасам'
    text=(NOVA_PERSONAL_PREFIX61+'Цель '+strategy[0]+'. Ресурс плана '+strategy[5]+'. '+job['personal57']+
          ' Молитва: '+req['text']+' Прошлый совет: '+req.get('prior','')[:120]+
          ' Итог: '+req.get('last','')+'. Предложено: '+orders[idx]+'. Варианты: '+', '.join(menu))
    try:
        reply=ask(dict(data,messages=[dict(role='user',content=text)],grammar=grammar49([menu],True,True),max_tokens=80))
        values,advice=decode49(reply,[menu],True)
        if len(advice)>121: raise ValueError('Слишком длинный ответ')
        job['blessed']=values[0]
        if req['person'] is not None:
            job['direct57']=req['person']
            orders[idx]=values[0]
    except (ValueError,RuntimeError,OverflowError,OSError,KeyError,IndexError,TypeError) as exc:
        if str(exc)=='План отменён': raise
        job['miss57']=str(exc)[:80] or 'сбой связи'
        advice='Ответ не получен.'
    return ' | '.join([strategy[0]]+orders+[req['name'],advice])

NOVA_MEMO_PLACES61={'forest':'лес','mill':'лесопилка','market':'склад','farm':'поле',
                    'site':'стройка','school':'школа','yard':'двор','storehouse':'амбар'}

def nova_memo_place61(key):
    if key in NOVA_MEMO_PLACES61: return NOVA_MEMO_PLACES61[key]
    if key in regions: return regions[key][0]
    if isinstance(key,str) and re.fullmatch(r'home[0-9]+',key):
        return 'дом №'+str(int(key[4:])+1)
    return ''

def nova_memo_short61(value,limit):
    # One line, without mutating the player's saved text.
    text=' '.join(str(value or '').split())
    return text if len(text)<=limit else text[:limit-1]+'…'

def resident_nova_memo61(p):
    # Read-only snapshot for the resident selected for personal Gemma advice.
    who=f"{p['name']}, {p['age']} лет, {p['role']}"
    specialty=p.get('specialty')
    if specialty and specialty!=p['role']:
        who+=' / '+specialty
    place=nova_memo_place61(p.get('where'))
    carry=pack58(p)
    condition=f"здоровье {p['health']}, силы {p['energy']}, голод {p['hunger']}"
    cargo=(f"{carry['title']} ×{carry['units']}, вес {carry['mass']}/{carry['limit']}"
           if carry['units'] else f"груза нет, предел {carry['limit']}")
    stats=[f"{k} {v:g}" for k,v in sorted(p.get('skill',{}).items(),
           key=lambda item:(item[0] not in (p['role'],specialty),-item[1],item[0]))[:2]]
    current=order(p)
    action_rows=options(p)
    codes={a for a,_,_ in action_rows}
    # Preserve real action ordering within either group. Keep critical care,
    # cargo and professional work ahead of incidental options in this excerpt.
    preferred=('eat','rest','care','day_off','deliver','supply','build','unload58',
               'exp_return','exp_search','cut','farm','saw','take','heal','teach')
    action_rows=sorted(action_rows,key=lambda row:row[0] not in preferred)
    actions=[]
    for code,label,destination in action_rows[:4]:
        dest=nova_memo_place61(destination)
        actions.append(nova_memo_short61(label,37)+((' → '+dest) if dest else ''))
    if len(action_rows)>4:actions.append('+'+str(len(action_rows)-4))
    record=''
    notes=p.get('lessons51',[])
    if notes:
        last=notes[-1]
        if last.get('result'): record='Подтверждено: '+nova_memo_short61(last['result'],52)
        elif last.get('obstacle'): record='Помеха по прошлому совету: '+nova_memo_short61(last['obstacle'],44)
    if not record and p.get('acted49') and type(p.get('acted_day49')) is int and p.get('action'):
        record='Последний ход: '+nova_memo_short61(p['action'],52)
    hint=''
    menu=choices_for(p)
    if 'deliver' in codes and 'древесина' in menu and carry['title']=='Брёвна' and carry['units']:
        hint='Подсказка: доставить уже взятые брёвна.'
    elif 'farm' in codes and 'снабжение' in menu and stock50('food')<max(6,2*len(s['people'])):
        hint='Подсказка: еды мало, можно помочь на поле.'
    directive=nova_memo_short61(p.get('profile'),160)
    fixed=(f"Житель: {nova_memo_short61(who,72)}. Факты: {condition}; "
           + (place+'; ' if place else '')+cargo+'.')
    picks= ' Сейчас: '+nova_memo_short61(' / '.join(actions),125)+'.' if actions else ''
    extra=(' Навыки: '+nova_memo_short61(', '.join(stats),44)+'.' if stats else '')
    if current:extra+=' Поручение: '+nova_memo_short61(current,30)+'.'
    saved=' Записанный профиль: '+directive+'.' if directive else ''
    # Bound growth on Redmi without dropping the saved instruction or legal
    # choices. Only low-priority details and the optional hint fill spare space.
    memo=fixed+saved+picks
    for part in (extra,(' '+record+'.') if record else '',(' '+hint) if hint else ''):
        if part and len(memo+part)<=575:memo+=part
    return memo

def make_request():
    menus=[]; ids={}
    req=petition51()
    resident=next((p for p in s['people'] if p['id']==req['person']),None)
    vision=s['vision51']
    courses=list(VISIONS) if not vision or vision['until']<=s['day'] else [vision['name']]
    urgent=[]
    if s['food']<len(s['people'])*2: urgent.append('снабжение')
    if wood_risk(): urgent.append('древесина')
    if s['damage']: urgent.append('строительство')
    if any(q['health']<90 for q in s['people']): urgent.append('лечение')
    for p in s['people']:
        jobs=choices_for(p)
        menus.append(jobs); ids[p['id']]=signature(p)
    tech=[] if any(not d['done'] for d in s['projects']) else tech_choices()
    c=s.get('candidate')
    admit=bool(c and not candidate_block())
    n=len(menus)
    state=dict(еда=s['food'],минимум_еды=2*n,брёвна=s['wood'],доски=s['boards'],железо=s['iron'],деревья=s['trees'],
        нужно_досок=construction_need(),мест=capacity(),жителей=n,свободно=capacity()-n,угроза=s['threat'],повреждения=s['damage'],
        больных=sum(p['health']<90 for p in s['people']),время=phase(),день=s['day'],мастеров=len(council_eligible()))
    people=s['people'];i=s.get('plan_serial',0)*5%len(people)
    team=(people[i:]+people[:i])[:5]
    state.update(дома=s['houses'],школа=s['school'],руда=s['ore'],в_горах=s['regions']['mountain']['remaining'],знания=s['knowledge'],детей=sum(p['age']<16 for p in people),беременностей=sum(bool(p.get('pregnancy52')) for p in people),
        объекты=s['sites50'],стройка=(s['community_build'] or {}).get('kind'),резервы=reserve50(),эпоха=epoch52()['name'],
        открыто=[v[0] for k,v in TECH.items() if tech_active(k)],находки=list(s['known58'])[-6:],последняя_идея=s.get('idea_status59','')[:60],семья=families59()[0][:85],не_хватает=shortages50(),на_складе={k:v for k,v in s['stock58'].items() if v},итог=s.get('last59',''),задачи=s['queue59'],
        жители=[p['name']+' '+p['role']+' '+p.get('feedback59',p.get('action',''))[:35] for p in team])
    proposal=housing_plan61()
    if proposal:
        state['новое_жильё']=housing_requirements61(proposal)
    elif (s['community_build'] or {}).get('level')==3:
        state['новое_жильё']=housing_requirements61()
    elif third_floor_site61() is not None:
        free=third_floor_available_boards61()
        reason=third_floor_block62()
        if reason.startswith('свободно досок'):
            reason='не хватает свободных досок: '+str(THIRD_FLOOR_BOARDS61-free)
        state['новое_жильё']='Третий этаж пока недоступен · '+reason
    context=json.dumps(state,ensure_ascii=False,separators=(',',':'),sort_keys=True)
    history=s['reviews'][:1]
    renew=[h for h in HORIZONS if s['goals49'].get(h,{}).get('due',-1)<=s['day']]
    fields=[priorities(),[TECH[k][0] for k in tech]+['отложить'],['принять','отказать'] if admit else ['пропуск'],allowance50()+['позже'],courses]+[targets() for h in renew]
    resources=['По нужде']+[k for k in ('Клей','Пресс','Рыба','Травы','Ягоды','Грибы') if not qty58(k) or (k in FOODS58 and stock50('food')<reserve50()['food'])]
    resources+=list(s['ideas58'])
    if len(s['ideas58'])<8 and not any(not d.get('sampled59') and not qty58(k) for k,d in s['ideas58'].items()):resources+=['Гипотеза лес','Гипотеза горы']
    steps=menu59()
    fields[5:5]=[resources,steps,['По профессии']+steps[:-1],lessons59()]
    prompt=(NOVA_COUNCIL_PREFIX61+s['architect_profile'][:200]+'\n'
            'Ответ по порядку через | и в конце | причина до 6 слов, закончи точкой.\n'
            +context+'\nПрошлый план: '+' '.join(history)[:110]+'.')
    if admit:prompt+=' Пришёл '+c['name']+' '+c['specialty']
    prompt+='\n'+council_menu61(fields,renew)
    recipients={req['name']:req['person']}
    job=dict(clock53=s['clock_hours'],petition=req,urgent=urgent,context=context,names=[q['name'] for q in s['people']],recipients=recipients,goals=progress49(),stage='Выбор стратегии',ids=ids,menus=menus,fields=fields,renew=renew,tech=tech,candidate=c['id'] if admit else None,day=s['day'],strategy=s['architect_profile'],start=time.monotonic(),result=queue.Queue(1))
    job.update(avoid59=', '.join(s['ideas58']) or 'клей, смола',press59=bool(qty58('Пресс')),reserved59={k.casefold() for k in list(BASE58)+list(REC58)+list(sites58())+['Каркас','Название','Не знаю','По нужде','Запас есть']})
    if proposal and proposal[0]=='third_floor': job['roof_offer61']=proposal[1]
    job['routes57']={goal:[route57(p,m,goal) for p,m in zip(s['people'],menus)] for goal in fields[0]}
    job['personal57']=resident_nova_memo61(resident) if resident is not None else 'Поселение'
    return job,dict(messages=[dict(role='user',content=prompt)],grammar=grammar49(fields,True,True).replace('{1,120}','{1,60}'),temperature=.25,max_tokens=174,stream=False,cache_prompt=True,chat_template_kwargs={'enable_thinking':False})

def accept_plan(job,raw):
    lag=s['clock_hours']-job['clock53']
    if lag<0 or lag>=24:
        raise ValueError(f'Снимок мира устарел на {lag:.1f} ч. Нужен свежий план')
    if not isinstance(raw,(tuple,list)) or len(raw)!=2: raise ValueError('Нужны стратегия и поручения')
    strategy,reason=decode49(raw[0],job['fields'],True)
    checked,advice=decode49(raw[1],guidance50(job),True)
    if len(advice)>121: raise ValueError('Слишком длинное наставление')
    tasks=checked[1:-1]
    goal,project,arrival,site=strategy[:4]
    if not s['gemma_enabled'] or job['strategy']!=s['architect_profile']:
        raise ValueError('Стратегия или режим Gemma изменились')
    byid={p['id']:p for p in s['people']}
    assignments=[]; fixes=[]
    model_orders52=dict(zip(job['ids'],tasks))
    # A real-time deadline bounds the job. Validate living residents and current options.
    for i,task in zip(job['ids'],tasks):
        p=byid.get(i)
        if p is None or job['ids'][i]!=signature(p):
            fixes.append('Житель №'+str(i)+' · поручение больше не актуально')
        else: assignments.append((p,task))
    if not assignments: raise ValueError('Нет актуальных поручений')
    if job.get('correction','оставить')!='оставить': fixes.append('Критик Gemma · '+job['correction'])
    if checked[0]!=goal:
        fixes.append('Самопроверка Gemma · '+goal+' → '+checked[0])
        goal=checked[0]
    # A rule correction is recorded separately from the model's own explanation.
    available=priorities()
    if goal not in available:
        fixes.append(goal+' → '+available[0]+' · изменилась ситуация')
        goal=available[0]
    if goal=='Технологии' and project=='отложить' and not any(not d['done'] for d in s['projects']):
        fixes.append('Проект отложен · цель изменена на ремёсла')
        goal='Ремёсла'
    if 'дефицит еды' in reason.lower() and s['food']>=4*len(s['people']):
        fixes.append('Дефицит еды не подтверждён запасами')
    def amend(i,task,why):
        p,prev=assignments[i]
        if task!=prev:
            fixes.append(f"{p['name']} · {prev} → {task} ({why})")
            assignments[i]=(p,task)
    start_site=site!='позже' and site in allowance50()
    if site!='позже' and not start_site: fixes.append(site+' · условия стройки изменились')
    guards=0
    for i,(p,task) in enumerate(assignments):
        menu=choices_for(p)
        if task not in menu: amend(i,menu[0],'изменились условия')
        if assignments[i][1]=='охрана':
            guards+=1
            if guards>1: amend(i,'отдых','уже есть дозорный')
    def ensure(task,why):
        if any(t==task for _,t in assignments): return
        eligible=[i for i,(p,t) in enumerate(assignments) if task in choices_for(p) and not emergency(p) and not p['carry'] and t not in ('лечение','проект','строительство')]
        if eligible: amend(max(eligible,key=lambda i:assignments[i][0]['energy']),task,why)
    if not start_site and not construction_need() and not need_housing():
        for i,(p,t) in enumerate(assignments):
            if t=='строительство' and not p['carry']:
                amend(i,next((x for x in choices_for(p) if x in ('практика','снабжение','отдых')),'отдых'),'стройка не выбрана')
    if start_site: ensure('строительство','план новой постройки')
    if s['community_build'] and s['boards'] and construction_need()>boards_in_transit(): ensure('строительство','продолжение стройки')
    if any(q['health']<90 and q.get('treated_day')!=s['day'] for q in s['people']): ensure('лечение','есть больной')
    if s['damage'] and s['boards'] and construction_need()>boards_in_transit(): ensure('строительство','ремонт ограды')
    if s['food']<2*len(s['people']): ensure('снабжение','мало еды')
    if goal=='Обучение':
        for i,(p,t) in enumerate(assignments):
            path='учусь: '+str(p.get('dream'))
            if 7<=p['age']<16 and path in choices_for(p) and p['energy']>55 and t=='игра':
                amend(i,path,'цель обучения и мечта ребёнка')
    if any(not d['done'] for d in s['projects']):
        ensure('проект','продолжить разработку')
    if goal=='Защита' and s['threat']: ensure('охрана','обнаружена угроза')
    if wood_risk() and s['trees'] and s['food']>=2*len(s['people']):
        ensure('древесина','нехватка брёвен')
    if goal=='Снабжение' and not any(t=='снабжение' for _,t in assignments):
        for i,(p,t) in enumerate(assignments):
            if t not in ('лечение','строительство','проект','древесина') and 'снабжение' in choices_for(p):
                amend(i,'снабжение','цель плана'); break
    if goal=='Жильё' and construction_need()>boards_in_transit() and s['boards']: ensure('строительство','стройка')
    # A missed shift is only corrected when a real alternative exists.
    for i,(p,t) in enumerate(assignments):
        if t=='отдых' and p.get('idle50',0)>0 and p['energy']>=70 and not p.get('day_off') and not emergency(p):
            options50=choices_for(p)
            alt=next((v for v in ('проект','практика','лесопосадка','снабжение') if v in options50),None)
            if alt: amend(i,alt,'прошлый простой')
    if reason==s.get('director',{}).get('reason'): fixes.append('Gemma повторила объяснение прошлого плана')
    old=s.get('director',{})
    s['plan_serial']=s.get('plan_serial',0)+1
    plan=dict(id=s['plan_serial'],site=site if start_site else '',idle=0,workers=[],actions={},other=0,day=s['day'],turn=s['turn'],focus=goal,proposed=strategy[0],work=0,life=0,damage=s['damage'],effects={},fixes=fixes,reason=reason,hits=0,stock=s['food'],homes=s['houses'],project='Без нового проекта',arrival='')
    if old:
        summary=outcome(old)
        if s['journal51'] and s['journal51'][0]['id']==old['id']:
            s['journal51'][0].update(summary=summary,work51=old['work'])
        lesson='Поручения не выполнены' if not old['hits'] else ('Проверить доступность работ' if not old['effects'] else 'Учесть результат')
        entry=summary+' · '+old['project']+' · '+lesson+' · '+(' / '.join(old['fixes']) or 'без поправок')+' · далее '+goal+' · '+reason
        s['diary49']=([entry]+s['diary49'])[:36]
        s['reviews']=([summary]+s['reviews'])[:12]
        audit_exchange(dict(event='review',id=old['id']),dict(summary=summary),0,None)
        s['architect_log']=([summary]+s['architect_log'])[:30]
    plan.update(until53=s['clock_hours']+48,lag53=round(lag,2))
    s['director']=plan
    renew_goals(job,strategy[9:])
    plan['resource58']=strategy[5]
    if not s['vision51'] or s['vision51']['until']<=s['day']:
        s['vision51']=dict(name=strategy[4],until=s['day']+364,aim=VISIONS[strategy[4]])
    plan['vision']=s['vision51']['name']
    plan['check']=job.get('check51','')
    plan['prayer']=job['petition']['text']
    if start_site:
        kind,cost=BUILD50[site]
        s['community_build']=dict(kind=kind,name=site,cost=cost,progress=0)
        note('Gemma запланировала · '+site)
    recipient=byid.get(job['recipients'][checked[-1]])
    if job.get('miss57'):
        recipient=None
        fixes.append('Без наставления · '+job['miss57'])
    if recipient:
        if recipient.get('guide50')==advice: fixes.append('Повтор наставления · '+recipient['name'])
        else: recipient['memory']=compact_memory(recipient['memory']+['Gemma · '+advice],64)
        recipient['guide50']=advice
        recipient['guide_day50']=s['day']
        plan['guide']=recipient['name']+' · '+advice
    focus=FOCUS[goal]
    s['survival_plan']=dict(action=focus,day=s['day'],source='Gemma',decision=reason)
    if focus=='security' and s['done']: s['defense']=True
    for p,task in assignments:
        p.update(order=task,order_source52=('Gemma' if job.get('direct57')==p['id'] else 'По плану') if model_orders52.get(p['id'])==task else 'Правила',round=plan['id'],hits=0,stamp=list(signature(p)),outcome='Ожидает дела')
        if task.startswith('учусь: '):
            dream=task.split(': ')[1]
            if p.get('dream')!=dream:
                bio58(p,'Хочу освоить · '+dream,s['day'])
                p['mentor']=None; p['goal_progress']=0; p['dream_since']=s['day']
                p['memory']=compact_memory(p['memory']+['Выбор ремесла · '+dream],64)
            p['dream']=dream
    if project!='отложить':
        k=next(k for k in job['tech'] if TECH[k][0]==project); eligible=[q for q in council_eligible() if q.get('order')!='лечение' and not ((s['damage'] or s['community_build']) and q.get('order')=='строительство') and not (s['threat'] and q.get('order')=='охрана')]
        if k in tech_choices() and eligible and not any(not d['done'] for d in s['projects']):
            q=min(eligible,key=lambda p:(p['role']!=TECH[k][2],p['hunger']))
            s['council_cycle']['project_id']='G'+str(plan['id'])
            fixes.append(q['name']+' · '+q['order']+' → проект (выбор технологии Gemma)')
            project_worker(q,k); q['order']='проект'; q['order_source52']='Проект Gemma · исполнитель назначен игрой'
            plan['project']=TECH[k][0]+' · '+q['name']
        else: plan['project']=TECH[k][0]+(' · нет свободного мастера' if not eligible else ' · условия изменились')
    elif job['tech']:
        plan['project']='Gemma отложила проект · доступно '+str(len(job['tech']))
    elif not job['tech']:
        plan['project']=next(('В работе · '+d['item'] for d in s['projects'] if not d['done']), 'Нет свободного мастера' if not council_eligible() else 'Нет доступного проекта · см. дерево технологий')
    c=s.get('candidate')
    if c and c['id']==job['candidate'] and not candidate_block():
        plan['arrival']=c['name']+(' · принятие' if arrival=='принять' else ' · отказ')
        resolve_candidate(arrival=='принять','Gemma',reason)
    choose59(job,strategy[5],plan);plan['resource58']=s['focus58']
    train59(strategy[8],job,plan)
    assign59(plan,strategy[6:8],roof_offer=job.get("roof_offer61"))
    family_notes=[message for _,_,message in family_options61()]
    if family_notes:
        fixes.extend(family_notes)
    elif ('дефицит жилья' in reason.lower() and capacity()>housing_slots(s['people'])
          and all(p.get('home') is not None for p in s['people'])
          and not any(family_housing_block(p,q) for p,q in fertile_pairs())):
        fixes.append('Жилья хватает по числу мест')
    plan['families59']=families59()
    plan['feedback59']={p['name']:p.get('feedback59','—') for p in s['people']}
    if not job.get('miss57'): chronicle51(job,plan,recipient,advice)
    else: audit_exchange(dict(event='missed_prayer',id=plan['id']),{},0,job['miss57'])
    append_chapter52(plan)
    measured=time.monotonic()-job['start']
    if measured>1: s['latency51']=round(.55*s['latency51']+.45*measured,1)
    audit_exchange({'event':'plan','id':plan['id']},dict(plan=plan,shortages=shortages50(),idle=idle50(),goals=progress49(),projects=project_info(),orders={p['name']:p.get('order') for p in s['people']}),0,None)
    note('Gemma · '+plan['focus']+' · '+reason)
    s['plans56']+=1
    s['director_diag']=f'План принят за {measured:.1f} с · мир прошёл {lag:.1f} ч'
    if job.get('miss57'): s['director_diag']+=' · без личного ответа'
    s['next_plan']=s['clock_hours']+12

def validated_strategy591(reply,fields):
    # Only the final non-executable comment may be discarded.
    text=reply['message']['content']
    if not isinstance(text,str): raise ValueError('Нет текста стратегии')
    chunks=text.split('|')
    if len(chunks)!=len(fields)+1:
        if reply.get('finish_reason')=='length':raise OverflowError('Неполная стратегия')
        raise ValueError('Неверное число команд')
    prefix=' | '.join(v.strip() for v in chunks[:-1])
    decode49(prefix,fields)
    comment=chunks[-1].strip()
    if (reply.get('finish_reason')=='length' or not 2<=len(comment)<=121 or
            comment[-1] not in '.!?' or '\n' in comment or '\r' in comment or
            re.search(r'(.)\1{6,}|(.{3,25})\2{2,}',comment) or comment.count(' / ')>=3):
        comment='Игра сохранила команды без пояснения Gemma.'
    return prefix+' | '+comment

def plan501(job,data,send):
    # All parts use the same snapshot. Commit once after validating every order.
    def ask(payload):
        reply=send(payload)['choices'][0]
        if reply.get('finish_reason')=='length':
            raise OverflowError('Ответ обрезан лимитом контекста')
        return reply['message']['content']
    try:
        raw=validated_strategy591(send(data)['choices'][0],job['fields'])
    except (OverflowError,RuntimeError) as e:
        if '400' not in str(e) and not isinstance(e,OverflowError): raise
        short=(NOVA_COUNCIL_PREFIX61+job['strategy'][:240]+'\nТолько команды через | без объяснения.\n'
               +job['context']+'\n'+council_menu61(job['fields'],job.get('renew',[])))
        compact=dict(data,messages=[dict(role='user',content=short)],grammar=grammar49(job['fields']))
        commands=ask(compact)
        decode49(commands,job['fields'])
        raw=commands+' | Игра повторно запросила только команды.'
    strategy,why=decode49(raw,job['fields'],True)
    job['fast59']=time.monotonic()-job['start']>100

    if strategy[5].startswith('Гипотеза'):
        if time.monotonic()-job['start']<165:explore59(job,strategy[5],ask,data)
        else:job['idea_error59']='Медленная генерация'
        job['fast59']=time.monotonic()-job['start']>160
    orders=job['routes57'][strategy[0]][:]
    if job.get('fast59') or 'timed out' in job.get('idea_error59',''):
        job['miss57']='Сберегаем время после задержки'
        return raw,' | '.join([strategy[0]]+orders+[job['petition']['name'],'Ответ отложен.'])
    return raw,advise57(job,strategy,orders,ask,data)

# Runtime-only evidence; neither saves nor Gemma's plan schema gain fields.
housing_progress61=None
council_hold61=None
COUNCIL_HOLD_HOURS61=2.0
HOUSING_PROGRESS_FRESH61=3.0

def housing_progress_value61(world):
    d=world.get('community_build')
    if d and d.get('kind')=='floor' and not world['expand'] and 0<=d.get('progress',0)<d['cost']:
        return (('floor',d['home'],d['cost'],world['houses']),d['progress'])
    if not d and (not world['done'] or world['expand']) and world['frame58'] and 0<=world['progress']<12:
        return (('house',world['houses'],12,world['expand']),world['progress'])
    return None

def housing_schedule_safe61(plan):
    # Only the normal +12-h refresh from an accepted +48-h plan; manual
    # strategy/reset requests set next_plan=0, and never enter this path.
    due=s.get('next_plan',0)
    return (running and s['auto51'] and director_live() and plan.get('focus')=='Жильё'
            and due>0 and abs(due-(plan.get('until53',0)-36))<1e-8
            and not failures59 and not s['threat'] and not s['damage']
            and not s.get('candidate') and not s.get('expedition')
            and s['food']>=max(10,3*len(s['people'])) and not wood_risk()
            and not any(p['health']<90 for p in s['people'])
            and s['boards']+boards_in_transit()>=construction_need())

def housing_refresh_key61():
    return (s['day'],s['architect_profile'],s['fence'],s['gate'],s['gate_closed'],
            tuple((p['id'],signature(p)) for p in s['people']))

def observe_housing_progress61(before):
    global housing_progress61
    plan=s.get('director',{})
    if not housing_schedule_safe61(plan):
        return
    old=housing_progress_value61(before)
    current=housing_progress_value61(s)
    if old and current and old[0]==current[0] and old[1]<current[1]:
        housing_progress61=(plan,s.get('community_build'),current,housing_refresh_key61(),s['clock_hours'])

def defer_housing_refresh61():
    global council_hold61
    plan=s.get('director',{})
    current=housing_progress_value61(s)
    now=s['clock_hours']
    due=s.get('next_plan',0)
    hold=council_hold61
    valid=(housing_schedule_safe61(plan) and current and housing_progress61
           and housing_progress61[0] is plan
           and housing_progress61[1] is s.get('community_build')
           and housing_progress61[2]==current
           and housing_progress61[3]==housing_refresh_key61()
           and 0<=now-housing_progress61[4]<HOUSING_PROGRESS_FRESH61
           and not night() and any(fit_for_boardwork61(p) and any(a in ('take','build')
                       for a,_,_ in options(p)) for p in adults()))
    if hold is not None and hold[0] is plan:
        if hold[1] is not None and valid and hold[2]==housing_refresh_key61() and now<hold[1]:
            return True
        # A broken condition consumes the defer, including if a request fails.
        council_hold61=(plan,None,None)
        return False
    if not valid or now>=due+COUNCIL_HOLD_HOURS61:
        return False
    deadline=min(due+COUNCIL_HOLD_HOURS61,plan['until53'])
    if now>=deadline:
        return False
    council_hold61=(plan,deadline,housing_refresh_key61())
    s['director_diag']='Действующий план · стройка продвигается, повторный совет ненадолго отложен'
    return True

def director_tick():
    global council_pending,brain_retry_at,failures59
    if council_pending is not None:
        job=council_pending
        try: raw,err=job['result'].get_nowait()
        except queue.Empty:
            if time.monotonic()-job['start']<265: return
            raw,err='','Время ожидания вышло'
        council_pending=None
        try:
            if err: raise ValueError(err)
            before=copy.deepcopy(s)
            try: accept_plan(job,raw)
            except Exception:
                s.clear(); s.update(before)
                raise
        except (ValueError,KeyError,TypeError,IndexError) as e:
            if str(e).startswith('Снимок мира'):
                s['stale53']+=1
                s['latency51']=max(s['latency51'],time.monotonic()-job['start'])
            s['director_diag']='План отклонён · '+str(e)[:140]
            audit_exchange(dict(event='rejected',stage=job['stage']),{},0,str(e))
            if err and job.get('invalid591'):
                s['director_diag']='Ответ получен, план отклонён · '+str(err)[:80]
            elif err:
                failures59=min(5,failures59+1)
                s['director_diag']='Нет генерации · повторим короткую проверку · '+str(e)[:70]
            brain_retry_at=time.monotonic()+min(300,15*2**failures59)
        return
    if s['clock_hours']<s.get('next_plan',0) or not brain_ready() or not s['people']: return
    if defer_housing_refresh61(): return
    job,data=make_request()
    job['recover59']=bool(failures59)
    s['director_diag']='Основной мир · запрос стратегии отправляется'
    audit_exchange(dict(event='main_start',day=s['day']+1),dict(health=gemma_health[0],people=len(s['people'])),0,None)
    def worker(transport):
        try:
            calls=0
            def send(payload):
                nonlocal calls
                with lock:
                    if council_pending is not job: raise ValueError('План отменён')
                    if calls: s['ai_stats']['requests']+=1
                    calls+=1
                transport.started=time.monotonic()
                return transport.request(payload)
            if job['recover59']:
                job['stage']='Восстановление связи'
                transport.deadline=time.monotonic()+40
                send(dict(messages=[dict(role='user',content='Ответь: да')],temperature=0,max_tokens=4,stream=False,chat_template_kwargs={'enable_thinking':False}))
                transport.deadline=job['start']+255
                job['stage']='Выбор стратегии'
            job['result'].put((plan501(job,data,send),None))
        except (ValueError,OverflowError) as exc:
            job['invalid591']=True
            job['result'].put(('',str(exc) or 'Неверный формат'))
        except Exception as exc: job['result'].put(('',str(exc) or 'Сбой связи'))
    council_pending=job
    launch_brain(worker,260)

def project_options(p,o):
    if p['age']<16 or p['carry'] or p.get('caregiver') or emergency(p): return o
    if s['food']<2*len(s['people']) or s['threat']: return o
    for i,d in enumerate(s['projects']):
        available=s[d['material']]-(max(0,construction_need()-boards_in_transit()) if d['material']=='boards' else 0)
        if not d['done'] and d['id']==p['id'] and (d.get('progress',0)>0 or available>=d['cost']):
            o.append(('craft:'+str(i),'Изготовить '+d['item'],'mill'))
    return o


def step(auto=False, reserved=False, resident_id=None):
    global busy, error, thinking, brain_mode, running, active, started, last_turn_at
    with lock:
        if (busy and not reserved) or (auto and (not running or error)):
            return
        busy = True
        error = ""
        if not s["people"]:
            running = False; busy = False; return
        i = s["turn"] % len(s["people"]) if resident_id is None else next((i for i,p in enumerate(s['people']) if p['id']==resident_id),-1)
        if i<0: busy=False; return
        p = s["people"][i]
        started = time.monotonic()
    try:
        with lock:
            election()
            architect()
            director_tick()
            migration_poll()
            community_plan()
            for resident in s['people']: promote(resident)
            assign_homes()
            expedition_plan()
        with lock:
            if director_live() and (p.get('round')!=s['director']['id'] or
                    (p.get('order')=='с семьёй' and not p.get('caregiver') and p['age']>=16)):
                p.update(order=route57(p,choices_for(p),s['director']['focus']),round=s['director']['id'],
                         order_source52='По плану',stamp=list(signature(p)),hits=0)
            valid = options(p)
            requested = p["role"]=="торговец" and s["request"] and any(v[0]=="saw" for v in valid)
            chosen,why=director_choice(p,valid) if not requested else (None,'')
            if director_live() and len(valid)==1 and (valid[0][0].startswith('field:') or valid[0][0] in ('unload58','lesson59')) and not chosen:
                chosen=valid[0];why=chosen[1]
            substitute=None if requested or chosen else shift57(p,valid)
            if substitute:
                chosen=substitute
                why=(why or 'смена задачи')+' · '+substitute[1]
            a,label,dest=next(v for v in valid if v[0]=='saw') if requested else chosen or rules_choice(p,valid)
            source=p.get('order_source52','Архивный план') if chosen else 'Правила'
            if chosen and (a.startswith('field:') or a=='unload58') and order(p)!='промысел':source='Цепочка ресурсов'
            if a=='lesson59':source='Переобучение Нова'
            if substitute: source='Подмена по плану'
            model_chosen=source=='Gemma' 
            elapsed=time.monotonic()-started
            speed=s["speed"]
            if requested:
                why = "по просьбе игрока"
            elif p["role"] == "торговец" and s["request"] and s["wood"] >= 2 and a in ("eat", "rest"):
                why = "просьба в очереди, сначала восстановление"
            elif chosen:
                pass
            elif a in ("rest", "eat") and emergency(p):
                why = "срочная потребность"
            elif len(valid) > 1:
                why = " · ".join(filter(None, [styles[p["style"]][0], why]))
            brain_mode = source + (" · " + why if why else "")
            thinking = ""
            active = dict(
                i=i, act=a, label=label, dest=dest, source=source, x=p["x"], y=p["y"]
            )
            ox, oy = p["x"], p["y"]
        # At high speed each action still commits; no skipped days.
        if dest:
            x,y=places[dest]
            with lock: active.update(x=x,y=y)
        with lock:
            before = copy.deepcopy(s)
            try:
                # Просьба после начала ожидания меняет приоритет уже следующего выбора.
                # Завершение ожидания само по себе ничего не списывает.
                if a != "batch" and a not in [v[0] for v in options(p)]:
                    # A click can change priorities during walking. Cancel only this
                    # uncommitted action; the next tick chooses a fresh valid one.
                    return
                if dest:
                    p.update(x=x, y=y, where=dest)
                result = apply(p, a, label)
                # Physical presence is independent of the assigned household.
                if dest:
                    p['inside_home'] = dest if dest.startswith('home') and dest[4:].isdigit() and int(dest[4:]) < s['houses'] and (a in ('eat','rest','care','eldercare') or (a == 'play' and label == 'Играть дома до конца тревоги')) else None
                p['blocked51']='' if chosen else why
                progress59(p,a,result,before)
                count_work(before,p,a)
                domestic=a in ('eat','rest','day_off','social','care','play','wait')
                track50(p,a,chosen,domestic)
                learn51(p,a,model_chosen,domestic,result)
                counters=s['counts49']
                counters['life' if domestic else 'work']+=1
                if chosen and not domestic and not model_chosen: s['body57']+=1
                if model_chosen and not domestic:
                    counters['assigned']+=1
                    s['assigned56']+=1
                if chosen: s['director']['life' if domestic else 'work']+=1
                minute=int(hour()*60)%1440
                p['acted49']=f"{minute//60:02d}:{minute%60:02d}"
                p['acted_day49']=s['day']
                p["action"] = result
                p["last_reason"] = source + " · " + (why or label)
                p["target"] = None
                p["memory"] = compact_memory(p["memory"] + [result],64)
                if a=='intro' or a==GOAL_ACTIONS.get(p.get("dream")) or (a=="apprentice" and p.get("dream") in ROLES and any(q["id"]==p.get("mentor") and q["role"]==p["dream"] for q in s["people"])):
                    p["goal_progress"]=p.get("goal_progress",0)+1
                s["turn"] += 1
                s['direct' if model_chosen else 'routine']+=1
                if chosen:
                    p['hits']+=1; s['director']['hits']+=1
                    record_effects(before,a,p)
                p['outcome']='День '+str(s['day'])+' · '+p['acted49']+' · '+source+' · '+result+(' · '+why if why and not chosen else '')
                note(
                    f"{s['turn']} · {source} · {p['name']} — {result}"
                    + (f" ({why})" if why else "")
                )
                ledger51(before,a)
                new_candidate()
                evaluate_projects()
                assign_homes()
                active = None
                if resident_id is None: save()
                if a=='build': observe_housing_progress61(before)
                last_turn_at=time.monotonic()
                if chosen: audit_exchange({'event':'executed','id':p['round'],'name':p['name'],'order':p['order']},dict(action=a,result=result,source=source,clock_hours=s['clock_hours']),0,None)
            except Exception:
                s.clear()
                s.update(before)
                raise

    except Exception as e:
        record_error(e)
        with lock:
            error = 'Ход остановлен: '+(str(e) or type(e).__name__)
            running = False
    finally:
        with lock:
            busy = False
            thinking = ""
            active = None


CLOCK_GAP=3.0

def clock_boundary(h, work):
    # Calls are sequenced per calendar hour, not per resident or model round.
    tod=(h+6)%24
    s['day_tick']=int((h%24)*s['day_length']/24)
    if h%3==0:
        for person in s['people']:
            person['hunger']=min(100,person['hunger']+5)
    before={k:s[k] for k in KEYS51}; before['day']=s['day']
    if s['done']:
        if tod==21:
            s['threat']=random.choice([0,0,1,2,3])
            if s['gate']: s['gate_closed']=True
            note('Ночь: волков замечено '+str(s['threat']))
        elif tod==6:
            s['threat']=0
            if s['gate']: s['gate_closed']=False
            note('Рассвет: лес затих')
            if random.random()<.15 and s['wild58']['Ягоды']<12:
                s['wild58']['Ягоды']=min(12,s['wild58']['Ягоды']+2);note('В лесу созрели ягоды')
        elif tod in (0,3) and s['threat']:
            # A watch covers the arrival at its ending boundary. Resolve the
            # raid before the next duty action, without interpreting an old or
            # absent guard as active. Fire keeps its original expiry semantics.
            if s['fire']>h or (s['watch']>=h and settlement_guard_present61()):
                note('Волки держатся вдали от охраны или огня')
            elif s['fence']==16 and s['gate_closed'] and s['damage']<4:
                if tech_active('reinforce') and random.random()<.25: tech_credit('reinforce',1)
                else: s['damage']+=1; note('Волки повредили ограждение')
            else:
                n=min(2,s['food'])
                if n and tech_active('store'): n-=1; tech_credit('store',1)
                s['food']-=n; pantry58(); note('Волки проникли к запасам: потеряно еды '+str(n))
    if h%24==0:
        lifecycle()
        s['history']=(s['history']+[dict(day=s['day'],turn=s['turn'],population=len(s['people']),food=s['food'],houses=s['houses'],births=s['births'],deaths=len(s['dead']),health=round(sum(p['health'] for p in s['people'])/max(1,len(s['people']))))])[-60:]
    pantry58()
    if s['day']!=before['day'] or any(s[k]!=before[k] for k in KEYS51):
        ledger51(before,'calendar')
    if work:
        # Each resident may act once every three game hours, staggered by resident ID.
        for pid in [p['id'] for p in s['people'] if p['id']%3==h%3]:
            if error: break
            step(resident_id=pid)

def advance_clock(real_seconds, *, rate=None, work=False):
    # A caller has to request a time advance explicitly. No wall-clock based restart catch-up.
    amount=float(real_seconds)*(rate51() if rate is None else rate)
    if not math.isfinite(amount) or amount<0: raise ValueError('Некорректное время')
    start=s['clock_hours']; end=round(start+amount,9)
    for h in range(int(start)+1,int(end)+1):
        s['clock_hours']=float(h)
        clock_boundary(h,work)
    s['clock_hours']=end

clock_ref=None
def clock_tick(now=None):
    global clock_ref
    now=time.monotonic() if now is None else now
    dt=0 if clock_ref is None else now-clock_ref
    clock_ref=now
    if running and not error and 0<dt<=CLOCK_GAP:
        rate=rate51()
        left=council_clock_left53()
        if left is not None: rate=min(rate,left/dt)
        if rate>0: advance_clock(dt,rate=rate,work=True)
        # A valid loop tick still polls the council result/timeout when the clock
        # is held. Elapsed time is already consumed; never replay it on release.
        return True
    return False

def adaptive_interval():
    return 1 / rate51()

def loop():
    next_save=time.monotonic()
    while not shutdown_requested.wait(.08):
        now=time.monotonic()
        with lock:
            try:
                monitor56(now)
                if not running and council_pending is not None and not council_pending['result'].empty():
                    director_tick(); save()
                ran=clock_tick(now)
                if ran and not error:
                    director_tick()
                    if now>=next_save:
                        save(); next_save=time.monotonic()+2
            except Exception as exc:
                record_error(exc)
                stop_clock_error(exc)

def stop_clock_error(exc):
    global running,error
    running=False
    error='Часы остановлены: '+(str(exc) or type(exc).__name__)

def view():
    # Homes are assigned on load and each turn. HTTP polling is read-only.
    people = []
    for i, p in enumerate(s["people"]):
        previous=waiting(p)
        if previous==p.get('action'): previous='Последнее · '+('день '+str(p['acted_day49'])+' ' if p.get('acted_day49',s['day'])!=s['day'] else '')+p.get('acted49','—')+' · '+previous
        q = dict(p,pack58=pack58(p),stage58=stage58(p), plan=previous,mind51=mind51(p))
        q["last_reason"]=p.get("last_reason", "Пока нет решения")
        if emergency(p):
            q["plan"] = "Нужно поесть" if emergency(p) == "eat" else "Сначала отдых"
        if active and i == active["i"]:
            q.update(
                x=active["x"],
                y=active["y"],
                target=active["dest"],
                plan=active["label"],
            )
        indoor=p.get('inside_home')
        q['inside_home']=indoor if isinstance(indoor,str) and indoor==p.get('where') and indoor.startswith('home') and indoor[4:].isdigit() and int(indoor[4:])<s['houses'] else None
        if active and i==active['i'] and active.get('dest') and active['dest']!=p.get('where'):
            q['inside_home']=None
        q["current_order"]=order(p)
        people.append(q)
    return dict(
        s,
        people=people,families59=families59(),steps59=display59(),brief58=brief58(),db58=db58(),
        skill_ranks61=SKILL_RANKS61,
        busy=busy,
        lab54=lab54,testing54=testing54,sync_status=status53(),speed=rate51(),actual51=rate51(),metrics51=metrics51(),forecast51=economics51(),adaptive_interval=round(adaptive_interval(),1),
        waiting_clock53=council_clock_held53(),
        ai_pending=int(bool(prayer_pending or resident_pending or council_pending is not None or migration_pending or (brain_task and brain_task.is_alive()))),
        running=running,
        error=error,
        thinking=thinking,
        brain_mode=brain_mode,
        active=active,
        reason=bottleneck(),
        era52=epoch52(),
        demography=demographic(),
        survival_active=survival_priority(),
        survival_goal=SURVIVAL_LABEL[survival_order()],
        season=["Весна","Лето","Осень","Зима"][s['age_clock']//91],
        calendar_month=s['age_clock']//28+1,calendar_day=s['age_clock']%28+1, hour=hour(),phase=phase(),night=night(),capacity=capacity(),
        sites_text50=sites_text50(),score50=grade50(s['director']) if s.get('director') else '',reserve50=reserve50(),gaps50=shortages50(),idle50=idle50(),
        goals_view=progress49(),technologies=tech_view(),
        guard=s.get('watch_id') if night() and s['watch']>s['clock_hours'] else None,
        council_status=council_pending['stage'] if council_pending else gemma_label(),
        live=director_live(),        gemma={k:v for k,v in gemma_info().items() if k!='checked'},
        seconds=int(time.monotonic() - started) if thinking else 0,
    )


HTML = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NOVA · Живой мир — Самостоятельный разум v0.62</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0e1d1a;color:#f1f2de;font:15px/1.35 system-ui,sans-serif;color-scheme:dark}
main{max-width:580px;margin:auto;padding:10px 12px 24px}header,.line,summary{display:flex;align-items:center;justify-content:space-between;gap:8px}
header{padding:2px 2px 11px}h1,h2,p{margin:0}h1{font:600 20px Georgia,serif}h1 span{font:750 13px system-ui;letter-spacing:2px;color:#edce8a;margin-right:7px}h2{font-size:16px;margin:15px 0 6px}
small,#version,.muted{color:#b2cabe;font-size:13px}#version{white-space:nowrap;font-variant-numeric:tabular-nums}
section{border:1px solid #3b5346;border-radius:15px;background:#182f29;overflow:hidden}
canvas{display:block;width:100%;aspect-ratio:600/680;background:#345139}
#project{padding:10px 12px 12px}#amount,#title{font-size:16px;color:#ffe4a8}#bar{display:flex;gap:3px;margin:8px 0}#bar i{height:7px;flex:1;border-radius:2px;background:#395249}#bar .on{background:#e7bd70}
#why{min-height:2.7em;font-size:14px}#stats{display:grid;grid-template-columns:repeat(4,1fr);text-align:center;margin-top:9px;border-top:1px solid #365148;padding-top:8px}
#stats small{display:block;font-size:12px}#stats b{font-size:17px;font-weight:600}
nav{display:grid;grid-template-columns:1.18fr .9fr 1fr;gap:6px;margin-top:11px}
button,textarea,select{background:#203933;color:inherit;font:inherit;border:1px solid #476556;border-radius:10px;padding:10px 8px;min-height:44px;cursor:pointer;touch-action:manipulation}button{font-weight:600}button:active{filter:brightness(1.28)}button:disabled{opacity:.53;cursor:default}
#start,#save{background:#f1cf88;color:#222d20;border-color:#e4bb69}#ask{color:#f5d692;border-color:#8c7951;background:#292f24;width:100%}
#status{margin:9px 0;font-size:14px;color:#cbdfd1}#reply{color:#eddaac;margin:6px 1px;font-size:14px}#reply:empty{display:none}
#people{display:grid;gap:5px}#people button{width:100%;text-align:left;font-weight:400;padding:8px 10px;background:#192f29;border-color:#304a40}
#people .current{border-color:#d4b77b}#people b{margin-right:6px}.plan{display:block;font-size:14px;margin-top:3px}.location{font-size:12px;color:#c7d6ca}
#log{font-size:14px}#log div{border-top:1px solid #324941;padding:9px 0}#log .model{color:#9ae1d4}#log .ask{color:#f9d894}
dialog{border:1px solid #48665b;background:#152c27;color:inherit;border-radius:16px;width:min(94%,480px);max-height:90dvh;padding:16px}
dialog::backdrop{background:#040d0ac7}dialog h2{margin:0}#close{font-size:22px;line-height:1;width:44px}label{display:block;font-weight:600;margin:12px 0 5px}textarea,select,#save{width:100%;font-size:16px}textarea{resize:vertical;cursor:text}#save{margin:12px 0 5px}#memory{font-size:13px;color:#c0d7c9;margin:8px 0}#saved,#err{color:#ffdb92}
@media(max-width:365px){main{padding:8px}button{font-size:14px;padding:9px 5px}h1{font-size:18px}#version{font-size:12px}}

main{padding-bottom:85px} .tabs{position:fixed;bottom:0;left:50%;transform:translateX(-50%);width:min(100%,580px);display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:4px;padding:7px 8px max(8px,env(safe-area-inset-bottom));background:#101f1b;z-index:5;border-top:1px solid #48665b}.tabs button{font-size:12px;padding:5px 1px;min-height:48px}.tabs button[aria-selected=true]{background:#e4c482;color:#18251b}.tabs span{display:block;font-size:19px}.pane[hidden]{display:none!important}#mapwrap{overflow:auto;max-height:55dvh}#mapwrap canvas{max-width:none;touch-action:pan-x pan-y}#zoomrow{display:flex;gap:5px;padding:4px}#zoomrow button{min-height:30px;padding:3px 12px}#quick{padding:8px;color:#ecd49c;font-size:13px}#status{min-height:2em}#archprofile{min-height:90px}#archsave{width:100%}#tech div{padding:6px;border-bottom:1px solid #365148}#work p{padding:5px}header{position:sticky;top:0;background:#0e1d1a;z-index:3} 
#population_summary{padding:8px 0;color:#ecd49c;font-size:13px}#status{font-size:12px;margin:4px 0;min-height:0}#err:empty{display:none}#pane-more select{width:100%;margin-bottom:10px}#pane-people button{min-height:56px}#pane-work p{margin:4px 0} body,button,canvas{-webkit-user-select:none;user-select:none}textarea,input{-webkit-user-select:text;user-select:text}#mapwrap{max-height:65dvh}#zoomrow button{flex:1} #mapwrap{max-height:70dvh}#pane-world:fullscreen{background:#0e1d1a;overflow:auto;padding:8px}#pane-world:fullscreen #mapwrap{height:calc(100dvh - 60px);max-height:none}#pane-world:fullscreen #map{min-height:100%;object-fit:contain}#pane-world:fullscreen #project,#pane-world:fullscreen #quick,#pane-world:fullscreen nav,#pane-world:fullscreen small,#pane-world:fullscreen #ask{display:none}#agentnotes{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:8px 0}#agentnotes button{text-align:left;font-size:12px;overflow-wrap:anywhere}#agentnotes b{display:block;color:#f1cf88}#agentnotes .thinking{border-color:#f1cf88} 
#pane-world section{display:flex;flex-direction:column;border:0;background:transparent}#mapwrap{order:2;max-height: none;height:auto;min-height:0;border-radius:12px;background:#345139;display:flex;align-items:center}#mapwrap canvas{flex-shrink:0;object-fit:contain}#zoomrow{order:3}#pane-world section>small{display:none}#project{display:contents}#stats{order:1;margin:0 0 6px;padding:5px 0;border:0;background:#182f29;border-radius:10px}#project>.line{order:4;padding:6px 3px}#bar{order:5;margin:2px 0}#why{order:6;min-height:0;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#quick{display:none}nav{margin-top:5px}nav button{min-height:36px;padding:4px}#status{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#pane-world:fullscreen #mapwrap{height:calc(100dvh - 55px)}#pane-world:fullscreen #map{min-height:0}#pane-world:fullscreen #project{display:none}#people{display:block}.person{display:flex;align-items:center;gap:10px;margin:5px 0}.portrait{width:48px;height:48px;flex:none;border-radius:12px;background:#304c3e;display:grid;place-items:center;font-size:26px}.personbody{flex:1;min-width:0}.personbody small{display:block}.personbody .plan{font-size:13px}.group{margin:12px 0}.group summary{padding:10px;background:#203933;border-radius:9px;cursor:pointer}.jobcard{background:#182f29;border:1px solid #365148;border-radius:12px;padding:10px;margin:7px 0}.jobcard p{font-size:13px;color:#c7d6ca}.meter{height:6px;background:#395249;border-radius:5px;overflow:hidden;margin:8px 0}.meter i{display:block;height:100%;background:#e7bd70}#agentnotes button{text-align:center;min-height:100px;display:grid;place-content:center;gap:5px}#agentnotes .agenticon{font-size:25px;color:#e7bd70}#agentnotes b{font-size:14px}#agentnotes span{font-size:12px}#pane-ai details,#pane-more details{margin:8px 0;padding:9px;border:1px solid #365148;border-radius:10px}#agentlast{white-space:pre-wrap;font-size:13px;color:#e7d8b1}#pane-more label{font-size:13px}#pane-more select{min-height:40px}#pane-more #log{max-height:50dvh;overflow:auto}
#children .person{width:100%;text-align:left;font-weight:400}#familytree p{padding:7px;border-bottom:1px solid #365148}#details .meter{margin:3px 0 10px}#stats{grid-template-columns:repeat(4,minmax(0,1fr));width:100%;box-sizing:border-box}#stats>*{min-width:0;font-size:12px}#cycleinfo{font-size:13px;color:#ecd49c;overflow-wrap:anywhere}
/* v35: local viewport layout. Only individual panels scroll. */
html,body{height:100%;overflow:hidden}
main{height:100vh;height:100dvh;max-width:580px;margin:auto;padding:6px 10px 0;display:flex;flex-direction:column;gap:5px;overflow:hidden}
#appbar{flex:none;min-width:0}
header{position:static;padding:1px 1px 3px}
h1{font-size:19px}h1 span{font-size:11px;letter-spacing:1.5px;margin-right:5px}
#status{margin:3px 0 4px;font-size:12px;white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#err{font-size:12px;overflow-wrap:anywhere;max-height:2.8em;overflow:auto;margin:2px 0}
#playbar{margin:0;display:grid;grid-template-columns:1.12fr 1fr 1fr;gap:5px}
#playbar button{font-size:13px;min-height:41px;padding:5px;white-space:nowrap}
#stop:not(:disabled){background:#f1cf88;color:#24291c;border-color:#e4bb69}
#start:disabled{background:#203933;color:inherit;opacity:.48}
.pane{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;padding:0 0 8px;scrollbar-width:thin}
.pane[hidden]{display:none!important}
#pane-world{display:flex;flex-direction:column;overflow:hidden;padding:0;gap:4px}
#pane-world section{flex:1;min-height:0;display:flex;flex-direction:column;gap:4px;overflow:hidden}
#stats{order:0;flex:none;margin:0;padding:5px 0;border-radius:10px}
#stats b{font-size:16px}#stats small{font-size:11px}
#project>.line{order:1;flex:none;padding:0 2px;min-height:20px}
#title,#amount{font-size:13px;line-height:1.22}#title{min-width:0}#amount{text-align:right;flex-shrink:0}
#bar{order:2;flex:none;margin:0 2px;gap:2px}#bar i{height:4px}
#why{order:3;flex:none;font-size:11px;line-height:1.25;padding:0 2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#mapwrap{order:4;flex:1;min-height:0;height:auto;max-height:none;display:flex;justify-content:safe center;align-items:safe center;overflow:auto;overscroll-behavior:contain;border-radius:10px;background:#345139;scrollbar-width:thin}
#mapwrap canvas{width:auto;height:auto;max-width:none;max-height:none;flex:none;object-fit:contain}
#zoomrow{order:5;flex:none;padding:0;gap:4px}
#zoomrow button{min-height:38px;padding:3px 5px;font-size:13px}
#ask{flex:none;min-height:34px;font-size:12px;padding:4px 8px}
#ask[hidden]{display:none}#reply{flex:none;max-height:2.6em;overflow:auto;margin:0;padding:0 2px;font-size:12px}
.tabs{position:static;transform:none;left:auto;bottom:auto;width:auto;flex:none;gap:4px;margin:0 -4px;padding:4px 3px max(5px,env(safe-area-inset-bottom));border-radius:0}
.tabs button{min-height:46px;font-size:11px;padding:2px 0;line-height:1.2}
.tabs span{font-size:18px;line-height:1.25}
#pane-people .line h2,#pane-work h2,#pane-ai h2,#pane-more h2{margin:6px 0 4px}
#pane-people .line small{font-size:11px;text-align:right}
#population_summary{padding:4px 2px;font-size:12px;line-height:1.4}
#people .person,#children .person{min-height:51px;padding:6px 8px;margin:4px 0;gap:8px}
.portrait{width:36px;height:36px;border-radius:9px;font-size:20px}
.personbody .plan{font-size:12px;line-height:1.3}
.group{margin:6px 0}.group summary{padding:8px 10px;min-height:40px}
#agentnotes{gap:5px;margin:6px 0}
#agentnotes button{min-height:76px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;padding:5px 6px;text-align:center}
#agentnotes b{font-size:13px}#agentnotes .agenticon{font-size:18px;line-height:1}
#agentnotes span:not(.agenticon){font-size:11px;line-height:1.25;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#goalcard{background:#182f29;border:1px solid #365148;border-radius:11px;padding:8px 10px;margin:3px 0 8px}
#goal{font-size:13px;color:#ecd49c;line-height:1.35;overflow-wrap:anywhere}
#goalcard h2{margin:0 0 4px}
#cdiag{font-size:12px;overflow-wrap:anywhere;margin:5px 0}
#pane-ai details,#pane-more details{margin:6px 0;padding:8px;border-radius:10px}
#pane-ai details summary,#pane-more details summary{min-height:30px;cursor:pointer}
#pane-ai details summary::-webkit-details-marker,#pane-more details summary::-webkit-details-marker{display:none}
#pane-ai details summary:after,#pane-more details summary:after{content:'+';color:#ecd49c;font-size:18px}
#pane-ai details[open] summary:after,#pane-more details[open] summary:after{content:'−'}
#pane-more select{margin:0 0 5px;min-height:42px}
.settingrow{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:center;gap:8px;margin:4px 0}
.settingrow label{margin:0;font-size:13px;font-weight:500}
#pane-more .settingrow select{margin:0;font-size:13px;padding:7px}
.worldbuttons{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:7px 0}
.worldbuttons button{font-size:12px}
.worldbuttons .reset{grid-column:1/-1;color:#f6cba8;border-color:#87614a}
#pane-more #log{max-height:none;overflow:visible;font-size:12px}
#pane-more #demography{font-size:13px;line-height:1.4}
#pane-world:fullscreen,#pane-world.map-focus{background:#0e1d1a;padding:8px;display:flex;flex-direction:column;overflow:hidden;gap:4px}
#pane-world.map-focus{position:fixed;inset:0;z-index:30}
#pane-world:fullscreen section,#pane-world.map-focus section{flex:1}
#pane-world:fullscreen #mapwrap,#pane-world.map-focus #mapwrap{height:auto;max-height:none;flex:1;min-height:0}
#pane-world:fullscreen #map,#pane-world.map-focus #map{min-height:0}
#pane-world:fullscreen #project,#pane-world.map-focus #project,#pane-world.map-focus #ask,#pane-world.map-focus #reply,#pane-world:fullscreen #reply{display:none}
@media(max-width:365px){main{padding:5px 7px 0;gap:4px}h1{font-size:17px}#version{font-size:11px}#playbar button{font-size:12px}#status{font-size:11px}#title,#amount{font-size:12px}.tabs button{font-size:10px}}
@media(max-height:490px){#playbar button{min-height:34px}#status{-webkit-line-clamp:1}#zoomrow button{min-height:32px}.tabs button{min-height:38px}.tabs span{font-size:14px}#why{display:none}}
/* v36: scalable resident directory, independent modal scrolling. */
#pane-people{overflow:auto;position:relative}
#pane-people .line{min-height:26px}
#population_summary{padding:2px 0;text-align:right;font-size:11px;line-height:1.25}
#peoplefilters{position:sticky;top:0;z-index:2;background:#0e1d1a;padding:4px 0 3px;display:grid;gap:4px}
.people-search{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:5px}
.people-search input,.people-search select{color:inherit;background:#203933;border:1px solid #476556;border-radius:9px;min-width:0;width:100%;min-height:38px;font:13px system-ui;padding:6px 8px}
.people-search input::placeholder{color:#a9c1b3}
.agefilters{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}
.agefilters button{min-height:36px;padding:4px 2px;font-size:12px;white-space:nowrap}
.agefilters button[aria-pressed=true]{background:#e4c482;color:#18251b;border-color:#e4c482}
.agefilters span{font-weight:700}
#peoplefound{color:#b2cabe;font-size:11px;min-height:0;line-height:1.25}
#peoplefound:empty{display:none}
#peopleempty{padding:14px 8px;color:#b2cabe}
#people,#children,#elders{display:block}
.residentgroup{margin:5px 0}
.residentgroup>summary{padding:7px 9px;min-height:35px;font-size:13px;background:#203933;border-radius:8px}
.residentgroup>summary:after{content:'+';color:#ecd49c;font-size:16px}
.residentgroup[open]>summary:after{content:'−'}
#pane-people .residentgroup .person{width:100%;text-align:left;font-weight:400;display:grid;grid-template-columns:32px minmax(0,1fr) auto;gap:7px;align-items:center;min-height:53px;padding:5px 7px;margin:4px 0;background:#192f29;border-color:#304a40;border-radius:9px}
#pane-people .residentgroup .person.current{border-color:#e4c482}
#pane-people .residentgroup .portrait{width:32px;height:32px;font-size:17px;border-radius:8px}
.personbody{min-width:0}.personline{display:flex;align-items:baseline;gap:5px;flex-wrap:wrap}
.personline b{margin:0;font-size:14px}
.personline small{font-size:11px;color:#b2cabe}
.personbody .plan{font-size:12px;line-height:1.22;margin:1px 0;overflow-wrap:anywhere}
.personmetrics{white-space:nowrap;align-self:center;display:grid;text-align:right;gap:2px;font-size:10px;color:#b2cabe;line-height:1.2}
.personmetrics .low{color:#ffb38e}
#familytree .familyrow{padding:7px 5px;border-bottom:1px solid #365148;font-size:12px;overflow-wrap:anywhere}
#familytree .familyrow:last-child{border:0}
#familytree .familyrow small{display:block;color:#b2cabe}
#population_reason{padding:6px;font-size:12px;line-height:1.4;color:#ecd49c}
#edit[open]{display:flex;flex-direction:column;overflow:hidden;padding:0;width:min(94%,480px);max-height:min(90dvh,var(--resident-vh,90dvh));position:fixed;top:var(--resident-top,50%);bottom:auto;left:0;right:0;margin:0 auto;transform:translateY(-50%)}
.residentheader{flex:none;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 12px;background:#203933;border-bottom:1px solid #48665b}
.residentheading{min-width:0}.residentheading h2{margin:0;font-size:17px;overflow-wrap:anywhere}.residentheading p{color:#b2cabe;font-size:12px;margin-top:2px;overflow-wrap:anywhere}
#edit #close{width:42px;height:42px;flex:none;padding:0}
.residentbody{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;padding:9px 12px}
.residenttask{font-size:13px;line-height:1.4;color:#ecd49c;background:#182f29;border:1px solid #365148;border-radius:9px;padding:7px 9px;margin-bottom:8px;overflow-wrap:anywhere}
#edit #details{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin:0 0 8px}
.vital{min-width:0;font-size:11px;background:#203933;padding:6px;border-radius:8px}
.vital strong{display:block;line-height:1.15;font-size:16px;margin-top:1px}
#edit .vital .meter{height:4px;margin:5px 0 0}
#edit .vital .meter i.low{background:#e99778}
.residentbody details{border:1px solid #365148;border-radius:9px;margin:6px 0;padding:7px 9px}
.residentbody details summary{font-size:13px;min-height:27px;cursor:pointer}
.residentbody details summary:after{content:'+';color:#ecd49c;font-size:16px}
.residentbody details[open] summary:after{content:'−'}
#residentfamily,#residentskills,#memory{font-size:12px;color:#c7d6ca;line-height:1.45;margin-top:5px;overflow-wrap:anywhere}
#residentfamily p,#memory p{margin:3px 0}
#residentskills .meter{margin:3px 0 7px;height:5px}
#edit label{font-size:12px;margin:8px 0 4px}
#edit textarea,#edit select{font-size:14px;min-height:40px}
#edit textarea{resize:vertical;max-height:160px}
#edit small{font-size:11px}
.residentfooter{flex:none;padding:7px 12px max(8px,env(safe-area-inset-bottom));background:#203933;border-top:1px solid #48665b}
#edit #save{margin:0;width:100%;min-height:42px;font-size:14px}
#edit #saved{font-size:12px;max-height:3em;overflow:auto;margin:0 0 4px}
#edit #saved:empty{display:none}
@media(max-width:365px){.agefilters button{font-size:11px}.people-search input,.people-search select{font-size:12px}.personmetrics{font-size:9px}.personline b{font-size:13px}.personline small{font-size:10px}}
#zoomrow{grid-template-columns:.5fr .5fr 1.65fr 1fr 1.25fr}
#zoomrow #soundquick{font-size:11px;white-space:nowrap}
#mapwrap{background:#2a4438}
.avcheck{display:flex;align-items:center;gap:10px;min-height:35px;padding:5px 4px;font-size:14px}
.avcheck input{width:18px;height:18px;accent-color:#e0bd79}
#soundvolume{width:55%;accent-color:#e0bd79}
#voicetest{margin-top:5px;font-size:13px;min-height:36px}
#voicestatus{font-size:12px;line-height:1.4;margin-top:5px}
#playbar{grid-template-columns:1.2fr 1fr .66fr .66fr!important}
#quick_speed{min-width:0;width:100%;padding:4px 6px;text-align:center;font-weight:700;color:#f5dda2;background:#1b372f}
#society{margin:5px 0 12px}
#society p{margin:5px 0}
</style><style>
</style><style>
#pane-world #stats{grid-template-columns:minmax(0,.8fr) minmax(0,.95fr) minmax(0,1.35fr) minmax(72px,1.1fr);gap:3px;align-items:center;padding:4px 5px;text-align:center}
#stats > div{overflow-wrap:anywhere}#stats b{line-height:1.15}#stats .stockBuild61 b{font-size:13px}
#stats #stockBoardsRoad61{color:#a9cabb}#stats #openStores61{white-space:normal;min-width:0;min-height:38px;padding:4px;font-size:11px;color:#ead29d;background:#294238;border-color:#56715e;line-height:1.15}
#pane-world:is(:fullscreen,.map-focus) #stats{display:none}
</style><style>.workai61{overflow-wrap:anywhere}.workai61 .waHead61{padding:9px 2px 6px}.workai61 .waHead61 small{color:#ddb974;font-size:10px;letter-spacing:.16em;font-weight:700}
.workai61 .waHead61 h2{font:600 23px Georgia,serif;color:#f7e9cb;margin:3px 0 5px!important}
.workai61 .waCard61,.workai61#pane-ai #master{border:1px solid #486355;border-radius:12px;background:#1b342b;padding:10px 12px;margin:0 0 7px}
.workai61 .waCard61 b{color:#efd09a}.workai61 .waCard61 p,.workai61 .waLine61 p{margin:3px 0;font-size:13px;color:#d1dfd3}
.workai61 #aiNow61 #master{background:transparent;border:0;padding:7px 0 0;margin:6px 0 0;border-top:1px solid #486355;color:#ffe4aa}.workai61 #aiNow61 #master p{margin-top:4px}.workai61 #aiDiagnostics61 .aiTools61{color:#efd09a;font-size:14px;margin:9px 0 3px}.workai61 #master .waResult61{padding:7px 9px;margin:8px 0;border-left:2px solid #8fbba1;background:#172e26;color:#c2e5cf}
.workai61 .waMeta61{color:#b7ccbf;font-size:12px}.workai61 .waFold61{border:1px solid #3a584a;border-radius:10px;padding:7px 9px;margin:7px 0;background:#162a24}
.workai61 .waFold61 > summary{min-height:33px;cursor:pointer;list-style:none;justify-content:flex-start;gap:7px;font-weight:650}
.workai61 .waFold61 > summary::-webkit-details-marker{display:none}.workai61 .waFold61 > summary > span{flex:1}
.workai61 .waFold61 > summary::after{content:'+';color:#ead095;font-size:17px}.workai61 .waFold61[open] > summary::after{content:'−'}
.workai61 .waFold61 i{display:inline-block;width:18px;color:#dfbd80;font-style:normal}.workai61 .waFold61 > div{margin-top:4px}
.workai61 .waLine61{padding:7px 3px;border-bottom:1px solid #365346}.workai61 .waLine61:last-child{border-bottom:0}.workai61 .waLine61 b{color:#f0d39f;font-weight:650}
.workai61 .waNew61{color:#b9dfbc;background:#2b4938;border-radius:6px;padding:2px 5px;font-size:11px;white-space:nowrap}
.workai61 .waButtons61{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:6px;margin:7px 0}.workai61 .waButtons61 button{min-height:36px}
.workai61 #origin53,.workai61 #sync53{display:block;color:#aecdba}.workai61 #cdiag{color:#d5be8e}
.workai61 #roster > div{padding:6px 2px}.workai61 .waBadge61{padding:2px 6px;border:1px solid #8f774b;border-radius:6px;color:#f1d59b}
</style><style>.craft58{background:#162e28;border:1px solid #49665d;border-radius:13px;padding:11px;margin:8px 0;font-size:14px;line-height:1.45;overflow-wrap:anywhere}.craft58 b{color:#f5d388}.craft58 p,#bio58 p,#dead58 p,#db58 p{margin:5px 0;color:#ceddd4;font-size:13px}#mass58{width:100%;height:8px;accent-color:#e7c277}#bio58 p,#db58 p,#dead58 details{padding:6px 8px;border-left:2px solid #977c45;background:#142721}#load58{margin-top:6px}#dead58{max-height:46vh;overflow:auto}</style><style>#master{padding:12px;background:#203d33;color:#ffe4aa}#master p{margin-top:6px;color:#eef5e8}#roster>div{padding:10px 4px;border-bottom:1px solid #355044}#roster b{color:#efce8d}#roster small{display:block;margin-top:3px}a[download]{display:block;padding:12px;color:#ffda94}#pane-mind{overflow-wrap:anywhere;padding-bottom:18px}#pane-mind a{color:#ffda94}#pane-mind h2{margin:8px 0}#filter51{width:100%;margin:6px 0}.mindentry{padding:12px;margin:8px 0;background:#192f29;border-radius:12px;border-left:3px solid #799e86}.mindentry b,#personal51 b{color:#f3d79f}.mindentry p,#personal51 p{font-size:14px;line-height:1.42;margin:6px 0}.mindentry .reply51{color:#aadfbc}.mindentry .fix51{color:#ffcb98}#impact51{padding:10px;margin-bottom:6px;background:#213d34;border-radius:10px}#impact51 summary{color:#f3d79f;cursor:pointer}#measures51 small{margin-top:5px}#overview51{border-color:#e5bd7a}#quick_speed{font-size:12px;padding:2px}#pane-mind small{display:block;line-height:1.45}.tabs button{min-width:0}</style><style>
#observer60-open{order:3;flex:none;align-self:stretch;text-align:left;min-height:36px;margin:0 2px;padding:4px 9px;border-color:#776545;background:linear-gradient(110deg,#213c32,#1b3028);color:#ffe4a8;font-size:12px;font-weight:650}
#observer60-open::after{content:'›';float:right;font-size:16px}
#pane-world:fullscreen #observer60-open,#pane-world.map-focus #observer60-open{display:none}
#observer60{width:min(calc(100% - 20px),480px);max-width:none;max-height:calc(100dvh - 20px);padding:12px;border:1px solid #8c7951;background:radial-gradient(ellipse at top left,#2c4739,#142822 57%);overflow:auto;overflow-wrap:anywhere}
#observer60 .ob60-head{display:flex;align-items:center;justify-content:space-between;gap:7px;margin-bottom:7px}
#observer60 h2{font:700 23px Georgia,serif;color:#ffe4a8}
#observer60 p,#observer60 h3{margin:0}
#observer60 .ob60-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px}
#observer60 .ob60-stat,#observer60 .ob60-card{border:1px solid #486253;background:#182f29;border-radius:10px;padding:6px 8px}
#observer60 .ob60-stat b{display:block;font-size:16px;color:#f1f2de}
#observer60 .ob60-stat small,#observer60 .ob60-sub{font-size:12px;color:#c6d4c9}
#observer60 .ob60-card{margin-top:7px}
#observer60 h3{font:700 15px system-ui;color:#f1cf88;margin-bottom:2px}
#observer60 #observer60-transit{margin-top:5px}
#observer60 .ob60-row{padding:4px 0;border-top:1px solid #3b5346;display:grid;gap:2px}
#observer60 .ob60-row small{font-size:12px;color:#c6d4c9}
#observer60 .ob60-live{color:#b3dec0}#observer60 .ob60-wait{color:#f1cf88}
#observer60 #observer60-residents{max-height:34dvh;overflow:auto;scrollbar-width:thin}
</style><style>
/* Dedicated, non-stretched camera only for «Экран». */
#screen61-bar{display:none}
#pane-world:is(:fullscreen,.map-focus){padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom);gap:0}
#pane-world:is(:fullscreen,.map-focus) section{gap:0}
#pane-world:is(:fullscreen,.map-focus) #screen61-bar{order:0;flex:none;display:flex;align-items:center;min-width:0;gap:4px;min-height:36px;padding:3px 8px;background:#10251d;color:#f2e4b0;font-size:11px;font-variant-numeric:tabular-nums}
#screen61-time{font-weight:800;white-space:nowrap}
#screen61-world{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#pane-world:is(:fullscreen,.map-focus) #mapwrap{height:auto;max-height:none;min-height:0;flex:1;margin:0;border:0;border-radius:0;overflow:auto;align-items:flex-start;justify-content:flex-start;touch-action:pan-x pan-y;scrollbar-width:none}
#pane-world:is(:fullscreen,.map-focus) #mapwrap::-webkit-scrollbar{display:none}
#pane-world:is(:fullscreen,.map-focus) #mapwrap.screen61-overview{align-items:safe center;justify-content:safe center}
#pane-world:is(:fullscreen,.map-focus) #map{object-fit:fill;touch-action:pan-x pan-y}
#pane-world:is(:fullscreen,.map-focus) #zoomrow{order:5;display:grid;grid-template-columns:.53fr .53fr 1.45fr 1fr 1fr .83fr;gap:4px;padding:4px 5px 5px;margin:0;background:#10251d}
#pane-world:is(:fullscreen,.map-focus) #zoomrow :is(button,select){font-size:12px;min-height:42px;min-width:0;margin:0;padding:3px 2px;white-space:nowrap}
#pane-world:is(:fullscreen,.map-focus) #zoomrow #soundquick{display:none}
#screen61-pause,#screen61-speed{display:none}
#pane-world:is(:fullscreen,.map-focus) #zoomrow :is(#screen61-pause,#screen61-speed){display:block}
#pane-world:is(:fullscreen,.map-focus) #full{color:#ffe4a8;border-color:#8c7951}
</style><style>
#pane-mind .j61-title{font:700 25px Georgia,serif;color:#ffe4a8;margin:4px 0 8px}
#pane-mind .j61-date{font:700 13px system-ui;color:#f1cf88;margin:7px 0 3px;letter-spacing:.02em}
#pane-mind .j61-entry{margin:4px 0;padding:7px 9px;min-width:0;overflow-wrap:anywhere;border:1px solid #3f584a;border-radius:9px;background:linear-gradient(112deg,#203830,#162b25)}
#pane-mind .j61-entry small{color:#e5c184;font-size:11px;letter-spacing:.02em}
#pane-mind .j61-entry b{display:block;color:#f2f2df;font-size:14px;margin-top:2px}
#pane-mind .j61-entry p,#pane-mind .j61-empty{color:#c4d1c5;font-size:12px;margin:3px 0}
#pane-mind .j61-fold{margin:8px 0;border:1px solid #3b5346;border-radius:9px;padding:0 8px;min-width:0;overflow-wrap:anywhere}
#pane-mind .j61-fold>summary{min-height:44px;padding:10px 2px;cursor:pointer;font-weight:700;color:#f1cf88}
#pane-mind .j61-fold>summary small{color:#c4d1c5;margin-left:5px}
#pane-mind #log{max-height:55dvh;overflow:auto;overscroll-behavior:contain}
</style><style>
#observer60 .milestone61{border-color:#796646;background:linear-gradient(120deg,#243d31,#162e25)}
#observer60 .milestone61 h3{font-size:16px}
#observer60 #milestone61-era{color:#c6d4c9}
#observer60 #milestone61-next{font-size:14px;font-weight:700;margin:4px 0}
#observer60 #milestone61-steps{padding:0;margin:3px 0 1px;list-style:none}
#observer60 #milestone61-steps li{border-top:1px solid #3b5346;padding:4px 0;font-size:12px;overflow-wrap:anywhere}
#observer60 #milestone61-steps .mileDone61{color:#b3dec0}#observer60 #milestone61-steps .mileTodo61{color:#f1cf88}
</style><style>
#pane-people #peoplefilters{gap:2px;padding-top:2px}
#pane-people #residentfilters61>summary{font-size:12px;min-height:44px;padding:5px 8px;cursor:pointer}
#pane-people #residentfilters61{margin:0 0 2px;border:1px solid #304a40;border-radius:8px;padding:0 7px}#pane-people #residentHousing61{font-size:12px;color:#bfd1c4;margin:4px 2px}#pane-people #people.residentgroup{margin:0}#pane-people .residentaction61{display:flex;align-items:baseline;gap:4px}#pane-people .residentaction61 .plan{flex:1;min-width:0}#pane-people .residentaction61 .residentblock61{max-width:44%;flex:none}
#pane-people .residentgroup .person{display:block;min-height:44px;padding:3px 7px;margin:2px 0;border-radius:7px}
#pane-people .personbody{display:block;min-width:0}
#pane-people .residentline61{display:flex;min-width:0;align-items:baseline;gap:6px}
#pane-people .residentline61 b,#pane-people .residentline61 small{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#pane-people .residentline61 b{flex:0 1 auto;font-size:14px;color:#f1f2de}
#pane-people .residentline61 small{flex:1 1 42%;text-align:right;color:#bfd1c4;font-size:11px}
#pane-people .personbody .plan,#pane-people .residentblock61{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px;line-height:1.18;margin:0}
#pane-people .residentblock61{color:#f1cf88;font-size:11px}
</style><style>
/* Keep ordinary map width full; when height is tight, swipe to see the edges. */
#pane-world:not(:fullscreen):not(.map-focus) #mapwrap{overscroll-behavior:auto}
#pane-world #mapwrap,#pane-world #map{touch-action:pan-x pan-y}
</style><style>
#pane-people .residentgroup .person{display:grid;grid-template-columns:32px minmax(0,1fr);gap:6px;min-height:44px}
.residentArt61{width:32px;height:32px;flex:none;display:block;border:1px solid #58745f;border-radius:8px;overflow:hidden;background:#203b31}
.residentArt61 svg{width:100%;height:100%;display:block}
#edit #residentPortrait61{width:52px;height:52px;border-radius:10px}
#edit .residentheading{min-width:0;flex:1}
#edit #close{width:44px;height:44px}
#edit .residentNow61{background:#1c342b;border-color:#496858;border-radius:11px;padding:7px 9px;margin:0 0 7px}
#edit h3{font-size:13px;color:#edce8a;margin:8px 0 4px}
#edit .residentNow61 h3{margin:0 0 4px}
#edit #residenttask{padding:0;background:none;border:0;margin:0 0 6px;font-size:13px;overflow-wrap:anywhere}
#edit #residenttask p{margin:3px 0}
#edit #residenttask b{color:#eed39d}
#edit #details{margin:0}
#edit .residentbody>details>summary{min-height:32px}
#edit #residentProfile61{white-space:pre-wrap;overflow-wrap:anywhere;background:#152a23;border-left:2px solid #8f7951;padding:5px 8px;color:#d9e8dc;font-size:13px}
#edit #threshold{display:block;color:#b4cabc;margin:4px 0}
#edit .skillLine61{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 7px}
#edit .skillName61{flex:1 1 85px;min-width:0;overflow-wrap:anywhere}
#edit .skillRank61{flex:none;border:1px solid #566d58;background:#243d31;color:#ecdaa9;border-radius:8px;padding:1px 6px;font-size:11px;line-height:1.3}
#edit .skillPoints61{flex:none;color:#d3e6d5;font-variant-numeric:tabular-nums}
#edit #residentSkillRanks61{font-size:12px;color:#b8cbbc;margin:8px 0;overflow-wrap:anywhere}
</style><style>
#pane-ai .waHead61{padding:5px 2px 3px}
#pane-ai .aiHead61,#pane-ai .aiSummary61{display:flex;align-items:center;gap:7px}
#pane-ai .aiIcon61{width:18px;flex:none;color:#d8b77d;text-align:center;font-size:14px;font-weight:700}
#pane-ai .aiSummary61{font-size:12px;color:#ead09c;margin:7px 0 0}
#pane-ai #master .aiHeadline61{margin-left:25px;font-size:14px;color:#e9f3e8}
#pane-ai #gemmastatus{margin:3px 0 0 25px}
#pane-ai #aiClock61:not([hidden]){display:block;margin-left:25px;color:#e7c283}
#pane-ai #aiConnectionJump61{margin:7px 0 0;width:100%;min-height:40px}
#pane-ai #aiConnectionJump61[hidden]{display:none}
#pane-ai #master .waResult61{margin:4px 0 2px}
#pane-ai details summary::after{content:'';width:6px;height:6px;flex:none;margin:0 4px;border:solid #e3c992;border-width:0 1.5px 1.5px 0;transform:rotate(45deg)}
#pane-ai details[open]>summary::after{transform:rotate(225deg)}
</style><style>
#pane-work .worksIcon62{width:21px;height:21px;vertical-align:-5px;margin-right:5px;display:inline-block;flex:0 0 21px}
#pane-work .worksGlyph62{display:inline-block;vertical-align:middle;margin-right:2px}
#pane-work .worksGlyph62 .worksIcon62{margin-right:3px}
#pane-work .worksArtTitle62{min-width:0;overflow-wrap:anywhere}
#pane-work .worksStock62{margin:4px 0;font-size:13px;line-height:1.35;overflow-wrap:anywhere}
#pane-work .workHypotheses62{color:#c5bd9b;margin:5px 0 2px}
</style></head>
<body><main><div id="appbar"><header><h1><span>NOVA</span>Живой мир</h1><div id="version">v0.62</div></header><p id="status" role="status">Загружаю мир…</p><p id="err" role="alert"></p><nav id="playbar" aria-label="Управление симуляцией"><button id="start">Запустить</button><button id="stop">Пауза</button><button id="step">+1 ч</button><select id="quick_speed" aria-label="Скорость мира"><option value="0">Авто</option><option value="0.25">×¼</option><option value="0.5">×½</option><option value="1">×1</option><option value="2">×2</option><option value="4">×4</option><option value="5">×5</option><option value="10">×10</option></select></nav></div>
<div class="pane" id="pane-world"><section><div id="screen61-bar"><span id="screen61-time"></span><span id="screen61-world"></span></div><div id="mapwrap"><canvas id="map" width="1200" height="1360" role="img" aria-label="Карта поселения"></canvas></div><div id="zoomrow"><button id="minus">−</button><button id="plus">+</button><button id="resetzoom">Сброс вида</button><button id="full">Экран</button><button id="screen61-pause" type="button">Пуск</button><select id="screen61-speed" aria-label="Скорость мира на карте"></select><button id="soundquick" aria-label="Включить или выключить звук">🔊 Звук</button></div><small>Нажми на жителя, чтобы открыть карточку.</small>
<div id="project"><div class="line"><b id="title">Первый дом</b><b id="amount"></b></div>
<div id="bar"></div><p id="why"></p><button id="observer60-open" type="button" aria-haspopup="dialog">Сводка поселения</button><div id="stats" aria-label="Краткие запасы">
<div><small>Еда</small><b id="stockFood61">—</b></div><div><small>Брёвна</small><b id="stockWood61">—</b></div>
<div class="stockBuild61"><small>Доски</small><b id="stockBoards61">—</b><small id="stockBoardsRoad61"></small></div>
<button id="openStores61" type="button">Все запасы</button></div></div></section>
<div id="quick"></div>

</div>
<div class="pane" id="pane-people" hidden>
<div class="line"><h2>Жители</h2><small id="population_summary"></small></div>
<div id="peoplefilters"><div class="people-search"><input id="peoplequery" type="search" autocomplete="off" placeholder="Имя или профессия" aria-label="Поиск жителей"><select id="peoplestatus" aria-label="Статус жителей"><option value="all">Любой статус</option><option value="blocked">Нужны материалы</option></select></div>
<p id="peoplefound" aria-live="polite"></p></div>
<details id="residentfilters61"><summary>Семьи и поколения</summary><p id="residentHousing61"></p><div class="settingrow"><label for="peoplesort">Сортировка</label><select id="peoplesort" aria-label="Сортировка жителей"><option value="default">По списку</option><option value="name">По имени</option><option value="age">По возрасту</option><option value="health">По здоровью</option><option value="role">По профессии</option></select></div>
<div class="agefilters" role="group" aria-label="Возраст жителей"><button data-pop="all" aria-pressed="true">Все <span id="countall">0</span></button><button data-pop="adult" aria-pressed="false">16–64 <span id="countadult">0</span></button><button data-pop="child" aria-pressed="false">Дети <span id="countchild">0</span></button><button data-pop="elder" aria-pressed="false">65+ <span id="countelder">0</span></button></div>
<details class="group" id="familygroup"><summary id="familycount">Семьи и связи</summary><div id="familytree"></div></details>
<details class="group" id="generationgroup"><summary>Рождаемость и условия для семьи</summary><p id="population_reason"></p><div id="families59"></div><div class="settingrow"><label for="birth_rate">Зачатие за игровой месяц</label><select id="birth_rate"><option value="0">Пауза</option><option value="2">Низкая · 2%</option><option value="5">Естественная · 5%</option><option value="10">Повышенная · 10%</option></select></div></details>
<details class="group" id="memorial58"><summary id="memtitle58">Память поселения</summary><div id="dead58"></div></details>
</details>
<div id="peopleempty" hidden>Нет жителей по этому фильтру.</div>
<div class="residentgroup" id="people"></div>
</div><div class="pane workai61" id="pane-work" hidden>
<div class="waHead61"><small>ПОСЕЛЕНИЕ</small><h2>Работы сейчас</h2></div>
<div id="work"></div>
<details class="waFold61"><summary><span><span class="worksGlyph62" data-works62="house" aria-hidden="true"></span>Строительство</span><small id="buildMeta61"></small></summary><div id="buildDetails61"></div><details><summary>Как строится дом</summary><p>2 камня и бревно → топор. Для каркаса нужны топор и 6 брёвен. Со второго дома добавьте связующее. Затем доставьте 12 досок.</p></details></details>
<details class="waFold61"><summary><span><span class="worksGlyph62" data-works62="workshop" aria-hidden="true"></span>Ремёсла</span><small id="craftMeta61"></small></summary><section class="craft58"><b id="chain58"></b><div id="craftJobs61"></div><details><summary>Откуда берутся материалы</summary><p>Камень → нож → 2 смолы → клей. Для пресса нужны 2 бревна, 4 доски и клей. Для рыбалки нужна удочка из бревна. Инструменты общие.</p></details></section></details>
<details class="waFold61" id="allStores61"><summary><span><span class="worksGlyph62" data-works62="store" aria-hidden="true"></span>Склад и ресурсы</span></summary><div id="db58"></div></details>
<details class="waFold61"><summary><span><span class="worksGlyph62" data-works62="discovery" aria-hidden="true"></span>Открытия</span><small id="discoverMeta61"></small></summary><div id="discover61"></div><p id="ideas58" class="workHypotheses62"></p></details>
<details class="waFold61"><summary><span>Поручения жителям</span></summary><div id="supply61"></div></details>
<details class="waFold61"><summary><span>Общество и обучение</span></summary><div id="society"></div></details></div>
<div class="pane workai61" id="pane-ai" hidden>
<div class="waHead61"><h2>Нова</h2></div>
<section class="waCard61" id="aiNow61"><div class="aiHead61"><span class="aiIcon61" aria-hidden="true">◉</span><b id="aiActivity61">Проверяем связь</b></div><p id="gemmastatus" role="status">Пока нет статуса модели.</p><small id="aiClock61" hidden></small><div id="master" aria-label="Решение Новы"></div><button id="aiConnectionJump61" type="button" hidden>Проверка и подключение</button></section>
<details class="waFold61" id="aiDiagnostics61"><summary><span>Подробности и настройки</span><small id="testBadge61" hidden>Идёт тест</small></summary>
<details id="aiConnection61"><summary>Проверка и подключение</summary>
<p class="waMeta61">Если Нова не отвечает, проверь, запущена ли локальная Gemma в Termux. Проверка генерации просит короткий ответ и не меняет план поселения.</p>
<p id="cdiag"></p><small id="sync53"></small><small id="probe61"></small><small id="origin53"></small><details id="manualRequest61"><summary>Ручная просьба для первого дома</summary><button id="ask">Попросить распилить брёвна</button><p id="reply" aria-live="polite"></p></details>
<div class="waButtons61"><button id="gemmatoggle">Временно только правила</button><button onclick="act('gemma_probe')">Проверить генерацию</button><button onclick="if(confirm('Запросить новый план?'))act('council_reset')">Запросить новый план</button></div>
</details>
<details id="planDetails61"><summary>План и поручения жителям</summary><div id="planDetailsBody61"></div><p id="cycleinfo"></p><div id="roster"></div></details>
<details><summary>Цели и стратегия</summary>
<details class="waFold61"><summary><span>Дела поселения</span></summary><div id="goalcard"><p id="goal"></p><p id="civic"></p></div></details>
<details class="waFold61"><summary><span>Цели и дневник правителя</span></summary><div id="diary49"></div></details>
<details class="waFold61"><summary><span>Дерево технологий</span></summary><div id="technologies"></div></details>
<details class="waFold61"><summary><span>История проектов и решений</span></summary><div id="architect"></div></details>
<details><summary>Стратегия развития</summary><label for="archprofile">Общая стратегия поселения</label><textarea id="archprofile" maxlength="500"></textarea><button id="archsave">Сохранить стратегию</button></details>
</details>
<details id="aiExports61"><summary>Тесты и журналы</summary>
<details><summary>Тесты в отдельном мире</summary><small>На паузе проверяй копию поселения. Основной мир не изменится.</small><div class="waButtons61"><button id="test54" onclick="act('lab54')">Тест Gemma · 4 жителя</button><button id="suite60" onclick="act('suite60')">Проверить движок</button><button id="copy60" onclick="act('copy60')">Gemma · моё поселение</button></div><p id="out54" style="white-space:pre-wrap;overflow-wrap:anywhere"></p><a href="/test" target="_blank">Открыть результат теста</a> · <a href="/test" download="NOVA_TEST60.txt">Скачать результат</a></details>
<p id="aistats"></p><a href="/ai-audit" download="NOVA_LOG60.txt">Скачать журнал ответов Gemma</a> · <a href="/report" target="_blank">Отчёт</a>
<details><summary>Архив молитв до v0.47</summary><div id="prayerlog"></div></details>
<details hidden><summary>Настроить агента</summary><select id="agent"><option>Архитектор</option><option>Критик</option><option>Управляющий</option><option>Исследователь</option></select><p id="agentlast"></p><textarea id="agentprofile" maxlength="500"></textarea><button id="agentsave">Сохранить промт агента</button></details>
</details>
</details></div>
<div class="pane" id="pane-mind" hidden>
<h2 class="j61-title">Журнал поселения</h2>
<div id="journal61-events" aria-label="Последние важные события"></div>
<details class="j61-fold" id="journal61-all"><summary>Все записи и подробности <small id="journal61-count"></small></summary><select id="filter" aria-label="Фильтр полных записей"><option value="all">Все события</option><option value="important">Избранные</option></select><div id="log"></div></details>
<details class="j61-fold" id="journal61-mind"><summary>Журнал сознания</summary>
<div class="line"><h3>Журнал сознания</h3><a href="/mind" target="_blank">Открыть текст ↗</a></div>
<section id="overview51" class="mindentry"></section>
<details open id="impact51"><summary>Влияние Gemma</summary><div id="measures51"></div></details>
<select id="filter51" aria-label="Раздел журнала"><option value="all">Все записи</option><option value="ask">Молитвы и благословения</option><option value="fix">Поправки к плану</option><option value="done">Выполненные поручения</option></select>
<h2>Хроника Новы</h2><p id="era52"></p><div id="book52"></div><div id="entries51"></div></details></div>
<div class="pane" id="pane-more" hidden>
<h2>Изображение и звук</h2>
<div class="settingrow"><small id="recoverMapHint61">Если карта пропала. Переключает графику на «Экономия».</small><button id="recoverMap" type="button" aria-describedby="recoverMapHint61">Восстановить карту</button></div>
<div class="settingrow"><label for="quality">Графика</label><select id="quality"><option value="max">Максимум · 1500 × 1700</option><option value="balanced">Баланс</option><option value="eco">Экономия</option></select></div>
<label class="avcheck"><input id="showlabels" type="checkbox"> Названия на карте</label>
<label class="avcheck"><input id="soundenabled" type="checkbox"> Звуки мира и работы</label>
<label class="avcheck"><input id="musicenabled" type="checkbox"> Тихая музыка</label>
<label class="avcheck"><input id="voiceenabled" type="checkbox"> Русская озвучка событий</label>
<div class="settingrow"><label for="soundvolume">Громкость</label><input id="soundvolume" type="range" min="0" max="100" value="55" aria-label="Громкость"></div>
<p id="voicestatus" class="muted"></p><button id="voicetest">Проверить голос</button>
<h2>Статистика мира</h2><p id="demography"></p>
<h2>Настройки</h2>
<div class="settingrow"><label for="speed">Скорость календаря</label><span id="speed">×1</span></div>
<div class="settingrow"><label for="age_speed">Взросление</label><select id="age_speed"><option value="1">По календарю</option></select></div>


<details><summary>Сохранение и сброс мира</summary><p class="muted">Сначала поставь мир на паузу.</p><div class="worldbuttons"><button onclick="act('backup')">Сохранить копию</button><button onclick="if(confirm('Восстановить последнюю копию?'))act('restore')">Загрузить копию</button><button class="reset" onclick="if(confirm('Начать новый мир? Старый будет сохранён в резервной копии.'))act('reset')">Новый мир / сброс</button></div><p id="worldmsg"></p></details>
</div><div class="tabs" role="tablist"><button data-tab="world" aria-selected="true"><span>⌂</span>Мир</button><button data-tab="people"><span>♟</span>Жители</button><button data-tab="work"><span>⚒</span>Работы</button><button data-tab="ai"><span>◎</span>ИИ</button><button data-tab="mind"><span>✧</span>Журнал</button><button data-tab="more"><span>☰</span>Ещё</button></div>
<dialog id="houseinfo"><div class="line"><h2 id="housetitle"></h2><button onclick="this.closest('dialog').close()">×</button></div><div id="housepeople"></div></dialog><dialog id="edit" aria-labelledby="name">
<div class="residentheader"><span id="residentPortrait61" class="residentArt61" aria-hidden="true"></span><div class="residentheading"><h2 id="name"></h2><p id="residentmeta"></p></div><button id="close" aria-label="Закрыть карточку">×</button></div>
<div class="residentbody" id="residentbody">
<section class="residentNow61"><h3>Сейчас</h3><div id="residenttask" class="residenttask"></div><div id="details"></div></section>
<details id="residentSkills61"><summary>Навыки и семья</summary>
<h3 id="skilltitle">Навыки</h3><div id="residentskills"></div><p id="residentSkillRanks61" hidden></p>
<h3>Семья и дом</h3><p id="residentPlace61"></p><div id="residentfamily"></div>
<section class="craft58"><b id="stage58"></b><div id="load58"></div><progress id="mass58" max="1" value="0"></progress><p id="job58"></p></section>
</details>
<details id="residentLife61"><summary>Личность и память</summary>
<label for="style">Стиль жителя</label><select id="style">
<option value="careful">Осторожность</option><option value="steady">Баланс</option><option value="driven">Упорство</option></select><small id="threshold"></small>
<h3>Сохранённое описание и инструкция</h3><p id="residentProfile61"></p>
<label for="profile">Изменить этот текст</label><textarea id="profile" maxlength="500" rows="4"></textarea>
<small>Это уже существующее поле: когда Gemma готовит личное наставление, в запрос могут попасть первые 160 символов. Текст не приказывает жителю действовать напрямую.</small>
<p id="guide50"></p><div id="personal51"></div>
<h3>Последние события</h3><div id="memory"></div>
<h3>Жизненный путь</h3><div id="bio58"></div>
</details>
</div><div class="residentfooter"><p id="saved" role="status"></p><button id="save" disabled>Сохранить изменения</button></div></dialog>
<dialog id="observer60" aria-labelledby="observer60-title">
<div class="ob60-head"><h2 id="observer60-title">Поселение</h2><button id="observer60-close" type="button" aria-label="Закрыть обзор">×</button></div>
<div id="milestone61" class="ob60-card milestone61" hidden><h3>Следующий рубеж</h3><p id="milestone61-era" class="ob60-sub"></p><p id="milestone61-next"></p><ul id="milestone61-steps"></ul></div>
<div id="observer60-stocks" class="ob60-stats" aria-label="Запасы"></div>
<p id="observer60-transit" class="ob60-sub"></p>
<div class="ob60-card"><h3>Жильё</h3><p id="observer60-housing" class="ob60-sub"></p><p id="observer60-project"></p><p id="observer60-reason" class="ob60-sub"></p></div>
<div class="ob60-card"><h3>Жители</h3><div id="observer60-residents"></div></div>
</dialog>
</main>
<script>
'use strict';
// The renderer is cosmetic only. Every building, person and resource is read from /state.
const $=id=>document.getElementById(id),canvas=$('map'),colors=['#ffd189','#f5a7b2','#bbeb8c','#8cd9fc'];
const loc={forest:'Лес',mill:'Лесопилка',market:'Рынок',farm:'Ферма',site:'Стройка'};
let g=canvas.getContext('2d',{alpha:false});
const W=600,H=680,homeSlots=[[460,290],[345,285],[230,250],[480,205]];
const zoneList=[['river',115,490,'Река'],['mountain',470,480,'Горы'],['wild',120,625,'Дикий лес'],['ruins',460,620,'Руины']];
const modes={max:{scale:2.5,ms:50,detail:1},balanced:{scale:2,ms:75,detail:.65},eco:{scale:1.4,ms:125,detail:.33}};
function pref(key,def){try{return localStorage.getItem('nova38-'+key)??def}catch{return def}}
function putPref(key,val){try{localStorage.setItem('nova38-'+key,val)}catch{}}
let visualMode=pref('quality48','balanced');if(!modes[visualMode])visualMode='max';
let quality=modes[visualMode],animTime=0,mapPeople=[],motion=new Map(),last='',ground=document.createElement('canvas'),baseGround=document.createElement('canvas'),baseQuality='',labelsEnabled=pref('labels','yes')==='yes';
const rgb=(r,g,b,a=1)=>'rgba('+r+','+g+','+b+','+a+')';
function rng(seed){return ()=>{seed=(seed*16807)%2147483647;return seed/2147483647}}
const box=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)};
function oval(x,y,w,h,c,rot=0){g.fillStyle=c;g.beginPath();g.ellipse(x,y,Math.max(.1,w),Math.max(.1,h),rot,0,Math.PI*2);g.fill()}
function path(points,c,w=0){g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));if(w){g.strokeStyle=c;g.lineWidth=w;g.stroke()}else{g.closePath();g.fillStyle=c;g.fill()}}
function gradient(x,y,x2,y2,stops){const a=g.createLinearGradient(x,y,x2,y2);for(const [pos,c] of stops)a.addColorStop(pos,c);return a}
function shadow(x,y,rx,ry,alpha=.35){const a=g.createRadialGradient(x,y,1,x,y,rx);a.addColorStop(0,rgb(7,20,17,alpha));a.addColorStop(1,rgb(7,20,17,0));oval(x,y,rx,ry,a)}
function resetTransform(){g.setTransform(quality.scale,0,0,quality.scale,0,0);g.lineCap='round';g.lineJoin='round'}
function configureVisualMode(v){
 if(!modes[v])v='max';visualMode=v;quality=modes[v];putPref('quality48',v);
 const width=Math.round(W*quality.scale),height=Math.round(H*quality.scale);
 for(const c of [canvas,ground,baseGround]){c.width=width;c.height=height}
 baseQuality='';last='';resetTransform()
}
configureVisualMode(visualMode);
function recoverMap(){
 configureVisualMode('eco');$('quality').value='eco';
 g=canvas.getContext('2d',{alpha:false});last='';baseQuality='';
 requestFit();if(state)draw(state)
}
$('recoverMap').onclick=recoverMap;
for(const layer of [canvas,ground,baseGround]){
 layer.addEventListener?.('contextlost',e=>{e.preventDefault();baseQuality='';last='';setTimeout(recoverMap,250)});
 layer.addEventListener?.('contextrestored',()=>{g=canvas.getContext('2d',{alpha:false});baseQuality='';last=''});
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden){last='';baseQuality=''}});
function stone(x,y,k=1,tint='#859089'){
 g.save();g.translate(x,y);g.scale(k,k);shadow(3,3,13,6,.45);
 path([[-10,2],[-9,-5],[-2,-10],[8,-8],[13,-1],[8,4],[-5,5]],'#354741');
 path([[-10,-1],[-9,-5],[-2,-10],[8,-8],[11,-3],[2,1]],tint);
 path([[-2,-10],[8,-8],[11,-3],[3,-1]],'#b1b9a0');path([[-8,-4],[-2,-9],[1,-7]],'#d6dbbf',.8);
 g.restore()
}
function grass(x,y,k,r){
 let c=['#637b3b','#455e2f','#9da259','#b5b971'][Math.floor(r()*4)];
 for(let j=0;j<3;j++)path([[x+j*k,y],[x+(j-1)*k,y-(2+r()*4)*k]],c,.65*k)
}
function fern(x,y,k=1){
 g.save();g.translate(x,y);g.scale(k,k);
 for(let i=0;i<6;i++){const a=-2.75+i*.46;for(let j=1;j<6;j++){let t=j*2,xx=Math.cos(a)*t,yy=Math.sin(a)*t;oval(xx,yy,4*(1-j/7),1.4,'#6c9147',a+.6);oval(xx,yy,3*(1-j/7),1.2,'#9bad5c',a-.5)}}
 g.restore()
}
function baseTerrain(){
 const screen=g;g=baseGround.getContext('2d',{alpha:false});
 try{resetTransform();const r=rng(88017);
 box(0,0,W,H,gradient(0,0,590,680,[[0,'#738853'],[.32,'#789656'],[.65,'#527b4c'],[1,'#335e4b']]));
 // Irregular sunlit meadows, damp forest floor and mottled earth.
 for(let j=0;j<110;j++){
  let x=r()*W,y=r()*H,rx=23+r()*64,ry=14+r()*50;
  const grd=g.createRadialGradient(x,y,1,x,y,rx);grd.addColorStop(0,j%3===0?'#b0b75b35':j%3===1?'#294b3540':'#8e6f3a25');grd.addColorStop(1,'#00000000');oval(x,y,rx,ry,grd,r()*.8)
 }
 for(let j=0;j<15000*quality.detail;j++){
  let x=r()*W,y=r()*H,k=.3+r()*1.7;oval(x,y,k,k*.65,j%4===0?'#c9ce8034':j%4===1?'#253c2c3d':j%4===2?'#d9d4ad21':'#809b5b35')
 }
 for(let j=0;j<740*quality.detail;j++){let x=r()*W,y=r()*H;grass(x,y,.65+r()*.9,r);if(j%19===0)fern(x,y,.6+r()*.5)}
 for(let j=0;j<quality.detail*105;j++){let x=r()*W,y=r()*H;if(x<40||x>560||y>390)stone(x,y,.22+r()*.45)}
 for(let i=0;i<34*quality.detail;i++){let x=10+r()*580,y=365+r()*310;if(i%3===0)for(let j=0;j<6;j++){oval(x+r()*14,y+r()*8,1.6,1.8,i%2===0?'#eddf9c':'#ca8d94')}}
 baseQuality=visualMode}finally{g=screen}
}
function pine(x,y,k,seed=1){
 const r=rng(Math.max(1,seed));g.save();g.translate(x,y);g.scale(k,k);
 shadow(11,6,33,10,.55);
 path([[-3,4],[-3,-35],[2,-41],[5,3]],gradient(-4,0,5,0,[[0,'#533b26'],[.5,'#9c774a'],[1,'#503622']]));
 for(let j=0;j<5;j++){
  const width=23-j*3.5,height=-7-j*11,top=height-26;
  const points=[[-width*.85,height+3],[-width,height-1],[-width*.57,height-11],[-width*.45,height-12],[0,top],[width*.46,height-11],[width*.72,height-5],[width,height+1],[width*.58,height+5],[3,height+3],[-width*.36,height+6]];
  path(points,gradient(-width,top,width,height,[[0,'#557f57'],[.43,'#2b684b'],[1,'#123f36']]));
  path([[0,top],[-width*.57,height-11],[-width,height-1],[-width*.45,height+1]],'#98bb783d');
  for(let z=0;z<Math.ceil(14*quality.detail);z++){
   let a=r()*2-1,b=r(),xx=a*width*(.35+.65*b),yy=top+7+b*23;
   path([[xx,yy],[xx-2.9,yy+4]],z%3===0?'#99b87572':'#173f2a88',.85)
  }
 }
 g.restore()
}
function broadleaf(x,y,k,seed){
 const r=rng(seed);g.save();g.translate(x,y);g.scale(k,k);shadow(9,6,27,9,.4);
 path([[-4,3],[-3,-25],[2,-34],[5,3]],'#694f32');path([[0,-14],[-13,-28]],'#694f32',3);
 for(let j=0;j<18;j++){let a=r()*Math.PI*2,rr=5+r()*17,xx=Math.cos(a)*rr,yy=-34+Math.sin(a)*rr*.7;
 const c=g.createRadialGradient(xx-3,yy-4,1,xx,yy,13);c.addColorStop(0,j%3===0?'#abc579':'#78a65d');c.addColorStop(1,'#305c39');oval(xx,yy,11+r()*4,8+r()*4,c)}
 g.restore()
}
function road(pts,width=20){
 path(pts,'#374e3c99',width+7);path(pts,'#786244',width+3);path(pts,'#b19b72',width);path(pts,'#c6b18b',width*.63);
 const r=rng(112+Math.round(pts[0][0]));
 for(let i=1;i<pts.length;i++){
  let [a,b]=pts[i-1],[x,y]=pts[i],dx=x-a,dy=y-b,len=Math.hypot(dx,dy);
  for(let k=0;k<len*quality.detail/3;k++){let t=r(),off=(r()-.5)*width*.8;oval(a+dx*t-dy/len*off,b+dy*t+dx/len*off,1+r()*1.4,.5+r()*.7,k%2?'#86745588':'#e9d5a388')}
  for(let k=0;k<len/8;k++){let t=r(),off=(r()>.5?1:-1)*width*.55;grass(a+dx*t-dy/len*off,b+dy*t+dx/len*off,.8,r)}
 }
}
function logPiece(x,y,k=1){g.save();g.translate(x,y);g.scale(k,k);shadow(8,3,20,5,.4);path([[0,-5],[28,-8],[33,-3],[31,5],[2,7]],gradient(0,-8,0,7,[[0,'#c19a5f'],[.44,'#8d5c33'],[1,'#523e2b']]));for(let j=0;j<3;j++)path([[3,-2+j*3],[30,-5+j*3]],'#4f3b2b80',.8);oval(1,1,6,6,'#4f3924');oval(0,0,4.8,4.5,'#f0cc92');oval(0,0,2.7,2.8,'#c99858');oval(-.2,.5,1.4,1.4,'#ecc381');g.restore()}
function windowpane(x,y,w,h,skew=0){
 path([[x-2,y-2],[x+w+2,y+skew-2],[x+w+2,y+h+skew+2],[x-2,y+h+2]],'#473827');
 path([[x,y],[x+w,y+skew],[x+w,y+h+skew],[x,y+h]],gradient(x,y,x+w,y+h,[[0,'#ffe7a7'],[1,'#cf8c49']]));
 path([[x+w/2,y+skew/2],[x+w/2,y+h+skew/2]],'#6a4c31',1.2);path([[x,y+h/2],[x+w,y+h/2+skew]],'#6a4c31',1.2)
}
function building(x,y,roof,k=1,variant=0,floors=1){
 const r=rng(600+variant*77+Math.floor(x));g.save();g.translate(x,y);g.scale(k,k);
 shadow(9,8,67,19,.65);
 for(let level=1;level<floors;level++){path([[-45,-37],[9,-15],[9,9],[-45,-11]],'#bd9768');path([[9,-15],[46,-39],[46,-13],[9,9]],'#886344');windowpane(-24,-23,13,12,5);windowpane(22,-21,12,12,-6);g.translate(0,-27)}
 path([[-44,-7],[10,14],[50,-10],[47,-17],[-6,-31],[-46,-14]],'#3a4435');
 path([[-45,-37],[9,-15],[9,9],[-45,-11]],gradient(-43,-37,10,13,[[0,'#e1bd88'],[1,'#947043']]));
 path([[9,-15],[46,-39],[46,-13],[9,9]],gradient(9,-15,46,-30,[[0,'#af8051'],[1,'#694b33']]));
 for(let j=0;j<6;j++){const dy=j*5;path([[-44,-36+dy],[9,-14+dy]],'#745338',1.15);path([[-44,-34+dy],[9,-12+dy]],'#f4d6a16b',.8);path([[10,-14+dy],[45,-37+dy]],'#493a2e',1);oval(-45,-35+dy,2.6,2.2,'#b38451')}
 for(let j=0;j<18*quality.detail;j++){let a=-42+r()*48,b=-31+r()*20+(a+42)*.39;path([[a,b],[a+4+r()*4,b+2]],'#77563a55',.7)}
 for(const point of [[-45,-37,-45,-11],[8,-15,8,9],[46,-39,46,-13]])path([[point[0],point[1]],[point[2],point[3]]],'#5e4631',3);
 // Roof projection, individual roof shingles with a highlight edge.
 const roofDark=variant===1?'#4b5a51':variant===2?'#754d31':'#683b2f';
 const roofLight=variant===1?'#819997':variant===2?'#c7a36a':'#d38b52';
 const A=[-52,-39],B=[-25,-79],C=[31,-57],D=[10,-11];
 path([A,B,C,D],gradient(-45,-78,25,-15,[[0,roofLight],[.45,roof],[1,roofDark]]));
 path([B,[10,-99],[63,-66],C],gradient(-10,-99,45,-47,[[0,roofLight],[1,roofDark]]));
 path([C,[63,-66],[49,-38],D],gradient(48,-66,15,-11,[[0,roofDark],[1,'#382b27']]));
 const mix=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
 for(let row=0;row<7;row++){
  let t=(row+1)/8,U=mix(A,B,t),V=mix(D,C,t);
  path([U,V],'#35282380',1);path([[U[0],U[1]-1],[V[0],V[1]-1]],'#e5ac775e',.8);
  for(let j=0;j<7;j++){let f=(j+(row%2)*.5)/7,L=mix(U,V,f),U2=mix(A,B,(row+2)/8),V2=mix(D,C,(row+2)/8),R=mix(U2,V2,f);if(f<1)path([L,R],'#50352c78',.7)}
 }
 path([B,[10,-99],[63,-66]],'#e6b27a',1.5);path([A,D,[49,-38]],'#372b25',2);
 // Chimney brickwork, door, timber cross-braces, illuminated panes.
 path([[27,-72],[27,-88],[34,-91],[41,-87],[41,-68]],'#625d52');path([[27,-88],[34,-91],[42,-88],[35,-84]],'#c3b6a1');
 box(29,-86,11,3,'#403c37');for(let j=0;j<4;j++)path([[28,-83+j*4],[40,-80+j*4]],'#a89b8b',.8);
 path([[-31,-26],[-16,-20],[-16,0],[-31,-5]],'#473529');path([[-28,-22],[-19,-18],[-19,-2],[-28,-6]],'#725238');path([[-26,-21],[-26,-6]],'#b18551',1);oval(-20,-8,1.2,1.2,'#d5ba76');
 windowpane(-7,-22,11,12,4);windowpane(21,-21,13,11,-7);
 path([[-33,-5],[-16,1],[-12,6],[-28,0]],'#a89371');path([[-31,-2],[-17,3]],'#ded0a8',1);
 for(let j=0;j<3;j++){oval(-38+j*4,-2,2.5,2.2,'#6f6450')}
 g.restore()
}
function construction(x,y,progress,k=1){
 g.save();g.translate(x,y);g.scale(k,k);shadow(2,5,56,17,.4);
 path([[-46,-9],[8,11],[47,-14],[-7,-34]],'#a18f77');
 path([[-46,-9],[8,11],[8,17],[-46,-3]],'#77715e');path([[8,11],[47,-14],[47,-8],[8,17]],'#685f50');
 for(let j=0;j<Math.min(7,progress);j++){let yy=-7-j*4;path([[-42,yy],[8,yy+17],[8,yy+21],[-42,yy+4]],'#bf8f56');path([[8,yy+17],[43,yy-4],[43,yy],[8,yy+21]],'#795538')}
 for(const [xx,yy] of [[-42,-10],[8,10],[43,-12],[-5,-30]]){path([[xx,yy],[xx,yy-34]],'#6d4d31',5);path([[xx-1,yy-2],[xx-1,yy-34]],'#e2b375',1.2)}
 if(progress>=7){path([[-49,-37],[-25,-70],[29,-49],[12,-11]],'#caa47444');path([[-49,-37],[-25,-70],[29,-49],[12,-11],[-49,-37]],'#99693f',4);for(let j=1;j<5;j++)path([[-49+j*5,-37-j*6],[12+j*3,-11-j*7]],'#9c6d43',2)}
 g.restore()
}
function market(){
 shadow(152,315,64,18,.5);
 path([[99,284],[156,303],[207,287],[150,268]],'#9c8059');
 path([[112,262],[112,310]],'#483b2b',5);path([[192,262],[192,310]],'#483b2b',5);
 path([[109,283],[192,283],[192,305],[109,305]],gradient(109,283,109,305,[[0,'#deb87d'],[1,'#7a542f']]));
 for(let j=0;j<6;j++){let yy=286+j*3;path([[111,yy],[190,yy]],'#704c2f',.7)}
 const stripes=['#9a493b','#e9cd9d','#9a493b','#e9cd9d','#9a493b','#e9cd9d','#9a493b'];
 for(let j=0;j<7;j++){let x=97+j*15;path([[112+j*11,237],[123+j*11,237],[x+15,269],[x,269]],gradient(x,237,x,270,[[0,stripes[j]],[1,j%2?'#bda274':'#6e342e']]));oval(x+7.5,269,7.5,4.5,stripes[j]);path([[112+j*11,237],[x,269]],'#633d3050',.75)}
 for(let j=0;j<8;j++){let xx=118+j*9;oval(xx,282,4.5,3.5,j%3===0?'#c0c65d':j%3===1?'#b97b42':'#dfaa52');oval(xx-1,281,1.4,1.3,'#f4dfa0')}
 for(let j=0;j<2;j++)logPiece(201,301+j*7,.45)
}
function farm(s){
 const r=rng(831);shadow(464,93,65,11,.3);
 path([[399,21],[519,22],[528,101],[408,103]],'#493b2d');
 path([[402,24],[517,25],[524,100],[408,99]],gradient(401,24,523,101,[[0,'#8d6440'],[.5,'#665037'],[1,'#493b2e']]));
 for(let j=0;j<8;j++){let x=408+j*14;path([[x,26],[x+4,97]],'#3c3128',4);path([[x+2,26],[x+6,97]],'#b48956',1.2)}
 for(let j=0;j<8;j++)for(let k=0;k<5;k++){let x=412+j*14+k*.5,y=34+k*13;
 for(let i=0;i<3;i++){let xx=x+(i-1)*2.5,top=y-8-r()*5;path([[xx,y],[xx-.5,top]],'#92a549',1.2);oval(xx-.5,top,1.25,2.9,'#e8c477',.1)}
 }
 for(let j=0;j<4;j++){let x=399+j*41;box(x-2,20,4,7,'#96754d');box(x+4,99,4,7,'#96754d')}
 path([[399,24],[518,24],[526,102],[405,102],[399,24]],'#b4a071',1.5);
}
function riverStatic(){
 road([[290,405],[205,459],[115,490],[120,625]],12);
 const pts=[[0,438],[54,448],[92,461],[135,501],[183,517],[223,532]];
 path(pts,'#8d8b69',44);path(pts,'#435f59',37);path(pts,'#265d6a',31);path(pts,gradient(30,440,190,530,[[0,'#518fa0'],[.5,'#3e8297'],[1,'#286277']]),24);
 path(pts,'#79bdbe33',11);
 const r=rng(11239);
 for(let j=0;j<24;j++){let a=5+r()*216,b=439+a*.43+(j%2?-22:22);stone(a,b,.22+r()*.43,'#8d9f96');if(j%3===0)fern(a,b,.6+r()*.3)}
 // Small plank bridge, fixed on the walking route.
 g.save();g.translate(126,491);g.rotate(-.72);shadow(2,0,29,12,.45);box(-25,-8,50,16,'#62472d');
 for(let j=0;j<10;j++){box(-24+j*5,-7,4.5,14,'#c49760');path([[-24+j*5,-6],[-24+j*5,7]],'#6b4e31',.7)}
 path([[-26,-9],[26,-9]],'#eed1a0',2);path([[-26,10],[26,10]],'#755033',2);g.restore()
}
function mountain(x,y){
 const r=rng(4417);shadow(x,y+18,116,34,.62);
 for(let j=0;j<6;j++){
  let a=x-94+j*35+r()*5,base=y+19+r()*12,peak=base-66-r()*46,wide=28+r()*20;
  path([[a-wide,base],[a-wide*.64,base-28],[a-7,peak+9],[a,peak],[a+12,peak+26],[a+wide,base]],gradient(a-wide,peak,a+wide,base,[[0,'#a4a9a0'],[.4,'#6e7b78'],[1,'#3d4c4f']]));
  path([[a,peak],[a+12,peak+26],[a+wide,base],[a+3,base-4]],'#43565a');
  path([[a-7,peak+9],[a,peak],[a+12,peak+26],[a+6,peak+20],[a,peak+29],[a-6,peak+17],[a-15,peak+23]],'#e0e5d8');
  for(let j=0;j<8*quality.detail;j++){let y2=peak+24+r()*(base-peak-24),x2=a+(r()-.5)*wide*(y2-peak)/(base-peak);path([[x2,y2],[x2-4,y2+9],[x2+4,y2+13]],j%2?'#b8c1b04d':'#34495181',1)}
 }
 for(let j=0;j<27;j++)stone(x-93+r()*188,y+12+r()*23,.27+r()*.58,'#949c8a');
 // entrance of the mine, timber support.
 shadow(x+3,y+24,22,11,.62);oval(x+3,y+14,15,14,'#101f20');box(x-13,y+12,31,15,'#141e1d');path([[x-15,y+29],[x-15,y+7],[x-8,y+2],[x+12,y+2],[x+20,y+7],[x+20,y+29]],'#9c784b',5);
 path([[x-14,y+10],[x+19,y+10]],'#d3b078',2);path([[x-6,y+29],[x-1,y+40]],'#85745a',2);path([[x+7,y+29],[x+14,y+40]],'#85745a',2)
}
function ruins(x,y){
 const r=rng(882);shadow(x,y+22,105,26,.5);
 path([[x-89,y+7],[x+2,y-15],[x+85,y+11],[x-4,y+37]],'#a1a08a');
 for(let j=0;j<35;j++){let a=x-75+r()*150,b=y-4+r()*28;stone(a,b,.25+r()*.3,'#b5b8a1')}
 for(let j=0;j<4;j++){
  const a=x-57+j*35,top=y-46+(j===2?13:0);
  box(a-9,top,18,y+17-top,gradient(a-9,top,a+9,top,[[0,'#d3d0b4'],[.5,'#aaa991'],[1,'#6e7767']]));
  for(let k=0;k<4;k++)path([[a-6+k*4,top+5],[a-6+k*4,y+12]],'#e1dcc077',.9);
  box(a-13,top-4,26,7,'#c4c0a4');box(a-14,y+12,28,6,'#92917a');
  path([[a-8,top+9],[a+2,top+18],[a-2,top+24]],'#777e70',.85)
 }
 path([[x-73,y-48],[x-7,y-79],[x+65,y-51],[x+58,y-45],[x-7,y-70],[x-66,y-41]],'#9a9e88');
 path([[x-73,y-48],[x-7,y-79],[x+65,y-51]],'#d4d3bc',1.5);
 for(let j=0;j<8;j++)fern(x-75+r()*150,y+10+r()*27,.7)
}
function fogZone(x,y){
 const r=rng(Math.floor(x+y+4));
 for(let j=0;j<12;j++)pine(x-83+j%4*47,y-45+Math.floor(j/4)*31,.68+r()*.2,100+j);
 for(let j=0;j<18;j++){const a=x-88+j%6*34,b=y-45+Math.floor(j/6)*33;const c=g.createRadialGradient(a,b,1,a,b,30);c.addColorStop(0,'#a8bbb653');c.addColorStop(1,'#efffff00');oval(a,b,31,22,c)}
}
const fencePts=[[45,155],[165,155],[285,155],[405,155],[550,155],[550,205],[550,255],[550,305],[550,350],[425,350],[300,350],[175,350],[45,350],[45,305],[45,255],[45,205],[45,155]];
function fences(s){
 for(let i=0;i<Math.min(16,s.fence);i++){
  if(s.gate&&i===13)continue;
  const [x,y]=fencePts[i],[x2,y2]=fencePts[i+1],n=Math.max(1,Math.floor(Math.hypot(x2-x,y2-y)/10));
  path([[x+4,y+5],[x2+4,y2+5]],'#132b2480',8);
  path([[x,y-3],[x2,y2-3]],'#503d2b',3);
  path([[x,y-10],[x2,y2-10]],'#a67b4c',3);
  for(let j=0;j<=n;j++){if(i<s.damage&&j%3===1)continue;let t=j/n,a=x+(x2-x)*t,b=y+(y2-y)*t;
   path([[a-3,b+1],[a-3,b-13],[a,b-18],[a+3,b-13],[a+3,b+1]],gradient(a-3,b-12,a+3,b-12,[[0,'#ddb17a'],[.6,i<s.damage?'#a36143':'#9a7044'],[1,'#61442c']]));path([[a-1,b-12],[a-1,b-2]],'#d5a16a',.8)
  }
 }
 if(s.gate){for(let j=0;j<2;j++){let x=45+(s.gate_closed?0:18*j),y=255+50*j;
 path([[x-3,y+4],[x-3,y-22],[x+3,y-24],[x+4,y+4]],'#ba9057')}
 path([[45,255-4],[s.gate_closed?45:72,s.gate_closed?305-4:270]],'#b88a53',5);
 path([[45,255-12],[s.gate_closed?45:72,s.gate_closed?305-12:262]],'#d7b582',4)}
}
function terrain(s){
 if(baseQuality!==visualMode)baseTerrain();
 const screen=g;g=ground.getContext('2d',{alpha:false});
 try{resetTransform();box(0,0,W,H,'#627b4d');g.drawImage(baseGround,0,0,W,H);
 const r=rng(22419);
 // Paths match the simulated locations. Decorative paths introduce no gameplay routes.
 for(const pts of [[[95,105],[175,149],[220,141],[280,100],[370,126],[460,90]],[[150,310],[226,241],[253,181],[280,100]],[[150,310],[303,295],[399,304],[460,290],[370,221],[314,177],[280,100]],[[460,90],[420,188],[370,221]]])road(pts,19);
 road([[150,350],[290,405],[470,480],[460,620]],13);road([[290,405],[115,490],[120,625]],12);
 for(let j=0;j<14;j++){let y=385+j*23;pine(12+r()*14,y,.6+r()*.3,811+j);pine(589-r()*10,y,.6+r()*.3,901+j)}
 // Render harvested stumps instead of pretending the forest remains unchanged.
 for(let i=0;i<30;i++){
  let x=24+i%6*26+r()*7,y=37+Math.floor(i/6)*23+r()*8;
  if(i<s.trees){if(i%8===6)broadleaf(x,y,.85,340+i);else pine(x,y,.73+r()*.24,500+i)}
  else{shadow(x+4,y+2,9,5,.4);box(x-4,y-6,8,7,'#65492f');oval(x,y-6,5.8,3.8,'#c9a46d');oval(x,y-6,3.5,2.1,'#e4c28b');path([[x,y-6],[x+2,y-7]],'#896637',.6)}
 }
 for(let j=0;j<20;j++){let x=16+r()*568,y=165+r()*185;if(x<58||x>552){fern(x,y,.7+r()*.5);if(j%3===0)stone(x,y,.45)}}
 building(280,100,'#936d45',.89,2);
 // sawmill wheel and distinct resource piles.
 shadow(241,102,24,8,.5);oval(242,94,23,23,'#463423');oval(242,94,19.5,19.5,'#b08b58');oval(242,94,16.8,16.8,'#594b35');
 for(let i=0;i<8;i++){let a=i*Math.PI/4;path([[242,94],[242+18*Math.cos(a),94+18*Math.sin(a)]],'#c49f68',2.8)}
 oval(242,94,5,5,'#d0b37d');
 for(let i=0;i<Math.min(5,s.wood);i++)logPiece(317,105-i*7,.9);
 for(let i=0;i<Math.min(5,s.boards);i++){path([[341,116-i*5],[379,116-i*5],[387,112-i*5],[349,112-i*5]],'#efce94');box(341,116-i*5,38,3,'#b48d59')}
 farm(s);market();
 for(let j=0;j<Math.min(s.houses,4);j++){let [x,y]=homeSlots[j];building(x,y,j%2?'#a77145':'#b96540',j===0?.93:.77,j===1?2:0,s.house_levels[j])}
 if(!s.done)construction(460,290,s.progress,.95);
 else if(s.expand){const [x,y]=homeSlots[Math.min(s.houses,3)];construction(x,y,s.progress,.8)}
 if(s.school)building(290,323,'#6c7f9b',.47,1);else if(s.community_build?.kind==='school')construction(290,323,Math.round(s.community_build.progress/8*12),.44);
 for(const [k,x,y,color] of [['storehouse',206,190,'#926847'],['yard',383,199,'#4a8374']]){
  if(s.sites50.includes(k))building(x,y,color,.48,k==='yard'?1:2);
  else if(s.community_build?.kind===k)construction(x,y,Math.round(12*s.community_build.progress/s.community_build.cost),.47)
 }
 if(s.projects.some(d=>!d.archived))building(310,185,'#5b8080',.58,1);
 s.projects.filter(d=>d.done&&!d.archived).slice(-6).forEach((d,i)=>{
  let x=65+i*92,y=371;
  if(/склад|амбар|веранд|навес|мастерск/i.test(d.item))building(x,y,'#95683f',.38,2);
  else if(d.effect==='food'){box(x-23,y-18,46,18,'#60482f');for(let j=0;j<6;j++)for(let k=0;k<2;k++)grass(x-20+j*7,y-3-k*7,1.6,r)}
  else if(d.effect==='defense'){shadow(x,y,24,8,.5);for(let j=0;j<5;j++)path([[x-23+j*10,y],[x-23+j*10,y-23],[x-20+j*10,y-29],[x-17+j*10,y-23],[x-17+j*10,y]],'#b38d58');path([[x-25,y-9],[x+24,y-9]],'#6d4a2d',3)}
  else{stone(x,y,.95,'#a3a79d');box(x-9,y-16,18,4,'#c9b996')}
 });
 for(const [k,x,y] of zoneList){
  if(!s.regions[k]?.found){fogZone(x,y);continue}
  if(k==='river')riverStatic();
  if(k==='mountain')mountain(x,y);
  if(k==='wild'){for(let j=0;j<24;j++){let a=x-92+j%6*36+r()*6,b=y-73+Math.floor(j/6)*31+r()*5;if(j%7===0)broadleaf(a,b,.83,477+j);else pine(a,b,.65+r()*.3,780+j)}for(let j=0;j<8;j++)fern(x-75+r()*150,y+25+r()*16,.65+r()*.3)}
  if(k==='ruins')ruins(x,y)
 }
 fences(s);
 }finally{g=screen}
}
function tag(x,y,t,c,w){
 if(!labelsEnabled)return;
 g.font='600 13px system-ui,sans-serif';g.textAlign='center';
 let width=Math.min(150,Math.max(w,Math.ceil(g.measureText(t).width+14)));
 g.fillStyle='#0b1b1ae8';g.beginPath();g.roundRect(x-width/2,y-9,width,19,5);g.fill();g.strokeStyle='#c2c3a33d';g.lineWidth=.75;g.stroke();g.fillStyle=c;g.fillText(t,x,y+4,width-9)
}
let dayBlend=0.0,lastDay=null;
function lighting(s){
 let nightTarget=s.night?.76:s.hour>=18?.28:s.hour<8?.21:0;
 dayBlend=lastDay===null?nightTarget:dayBlend+(nightTarget-dayBlend)*.08;lastDay=nightTarget;
 if(dayBlend>.015)box(0,0,W,H,rgb(13,29,71,dayBlend*.78));
 if(dayBlend>.09){for(const [x,y] of homeSlots.slice(0,s.houses)){for(const [dx,dy] of [[-3,-11],[27,-21]]){let pulse=.86+.12*Math.sin(animTime/600+x);let a=g.createRadialGradient(x+dx,y+dy,1,x+dx,y+dy,27*pulse);a.addColorStop(0,rgb(255,195,102,dayBlend*.8));a.addColorStop(1,'#ffbc5900');oval(x+dx,y+dy,27*pulse,20*pulse,a)}}}
 const vig=g.createRadialGradient(300,290,200,300,340,460);vig.addColorStop(0,'#00000000');vig.addColorStop(.73,'#132c2012');vig.addColorStop(1,'#10251f79');box(0,0,W,H,vig)
}
function smoke(s){
 if(!s.running)return;
 for(let i=0;i<Math.min(s.houses,4);i++){let [x,y]=homeSlots[i],k=i===0?.93:.77;
 for(let j=0;j<5*quality.detail;j++){let t=(animTime/2400+j/5+x*.003)%1;oval(x+31*k+t*12+Math.sin(t*5+i)*5,y-88*k-t*34,3+t*8,2+t*4,rgb(221,225,215,.28*(1-t)))}
 }
}
function waterFX(s){
 if(!s.regions.river?.found)return;
 for(let j=0;j<10*quality.detail;j++){let t=(animTime/6000+j/10)%1,x=5+t*211,y=438+x*.43+(j%3-1)*4;path([[x-4,y],[x+9,y+2]],rgb(189,233,227,.3+.16*Math.sin(t*6.28)),1)}
}
let wheelAngle=0,lastWheelTime=0;
function wheelFX(s){
 if(s.running&&s.active?.act==='saw'){
  wheelAngle+=(lastWheelTime?Math.min(110,Math.max(0,animTime-lastWheelTime)):0)/460;
  oval(242,94,17,17,'#594b35');
  for(let i=0;i<8;i++){let a=i*Math.PI/4+wheelAngle;path([[242,94],[242+17*Math.cos(a),94+17*Math.sin(a)]],'#d1af73',2.7)}
  oval(242,94,5,5,'#d0b37d')
 }
 lastWheelTime=animTime;
}
function isRain(s){return Math.floor(s.turn/96)%7===4}
function weatherFX(s){
 if(!isRain(s))return;
 // Cosmetic weather: no changes to resources, metabolism or decisions.
 box(0,0,W,H,'#9eabb51a');
 const n=Math.floor(72*quality.detail);
 for(let j=0;j<n;j++){let x=(j*151+animTime*.075)%660-30,y=(j*87+animTime*.27)%H;path([[x,y],[x-4,y+13]],'#b7d3df5e',.7)}
}
function fire(x,y){
 shadow(x,y,22,8,.5);path([[x-8,y+3],[x+8,y-2]],'#6f4b33',4);path([[x-7,y-2],[x+8,y+3]],'#946139',4);
 let t=animTime/120,a=g.createRadialGradient(x,y-5,1,x,y-5,32);a.addColorStop(0,'#ffa45385');a.addColorStop(1,'#ff8d2600');oval(x,y-5,32,26,a);
 path([[x-7,y],[x-5,y-9-Math.sin(t)*3],[x-1,y-4],[x+2,y-17-Math.cos(t)*3],[x+5,y-7],[x+9,y]],'#e56b2e');
 path([[x-4,y],[x,y-9],[x+3,y-4],[x+5,y]],'#ffe59d');
 for(let j=0;j<4;j++){let t2=(animTime/900+j*.25)%1;oval(x+Math.sin(t2*8+j)*6,y-9-t2*24,.8,.9,rgb(255,215,116,1-t2))}
}
function person(p,x,y,walking,i,s){
 const k=p.age<4?.48:p.age<7?.64:p.age<12?.79:p.age<16?.9:p.age>=65?.94:1;
 let roleColor=({'лесоруб':'#9f734e','строитель':'#ce9b5d','фермер':'#8cad66','торговец':'#9b879f','ученик':'#77a6c6'}[p.role]||colors[p.id%4]);
 g.save();g.translate(x,y);g.scale(k,k);shadow(3,6,13,5,.65);
 if(s.active?.i===i){g.strokeStyle='#f7db9c';g.lineWidth=1.5;g.beginPath();g.ellipse(0,5,13,6,0,0,Math.PI*2);g.stroke()}
 const step=walking&&s.running?Math.sin(animTime/88+i*2)*2.5:0;
 path([[-3,-1],[-4,3+step],[-5,7+step]],'#473e35',3.4);path([[3,-1],[4,3-step],[5,7-step]],'#473e35',3.4);oval(-5,7+step,3,1.65,'#2d2925');oval(5,7-step,3,1.65,'#2d2925');
 path([[-6,-9],[-8,-1],[-5,2],[5,2],[8,-1],[6,-9],[0,-11]],gradient(-7,-9,8,2,[[0,roleColor],[1,'#403d34']]));
 path([[-6,-7],[-8,-2+step]],roleColor,3.5);path([[6,-7],[8,-2-step]],roleColor,3.5);
 oval(-8,-2+step,1.9,2.1,'#d6a77d');oval(8,-2-step,1.9,2.1,'#d6a77d');
 path([[-5,-2],[5,-2]],'#473a2b',1.5);box(-1,-3,2.5,1.8,'#d3b16b');
 oval(0,-13,5.8,6.2,gradient(-5,-18,5,-9,[[0,'#f9d6ad'],[1,'#b88360']]));
 let hair=p.age>=65?'#c8c2b0':p.sex==='f'?'#70462e':'#3d332b';path([[-5,-13],[-6,-18],[-2,-20],[4,-19],[6,-16],[5,-13],[3,-16],[-2,-16],[-4,-13]],hair);
 if(p.sex==='f')path([[-5,-17],[-7,-10],[-5,-8]],hair,2.8);
 if(p.id===s.elder){oval(0,-23,3,2,'#f9d471')}
 oval(-2,-13.4,.65,.65,'#302b2a');oval(2,-13.4,.65,.65,'#302b2a');path([[-1,-10],[1,-10]],'#996d54',.6);
 if(p.age>=65){path([[1,1],[5,8]],'#c3a278',1.4)}
 if(p.carry){g.save();g.translate(8,-4);if(p.cargo_role==='лесоруб'){for(let j=0;j<3;j++)logPiece(0,-j*3,.40)}else if(p.cargo_role==='фермер'){oval(2,1,5,5,'#a27645');for(let j=0;j<4;j++)oval(-1+j*2,-2,1.7,2.1,'#c3c974')}else{for(let j=0;j<3;j++)box(-1,-j*2,13,1.7,'#e1bb7d')}g.restore()}
 if(s.running&&s.speed<=2&&s.active?.i===i&&['cut','saw','build','farm'].includes(s.active.act)){
  let a=Math.sin(animTime/130)*.75;g.save();g.translate(8,-3);g.rotate(a);path([[0,0],[10,-11]],'#b48b5c',1.6);
  if(s.active.act==='farm')path([[7,-10],[13,-10],[12,-7]],'#d7e0cb',1.7);else path([[6,-12],[12,-13],[14,-8],[8,-7]],'#c0c8c3');
  g.restore();
  for(let j=0;j<3;j++){let t=(animTime/450+j/3)%1;oval(10+t*9,-2-t*9+4*t*t,1,1,rgb(230,189,124,(1-t)*.8))}
 }
 g.restore();
}
function wolves(s){
 for(let i=0;i<s.threat;i++){let t=animTime/180+i,x=556+Math.sin(t/9)*8+i*11,y=178+i*24+Math.cos(t/8)*3;
 shadow(x,y+5,15,6,.55);
 path([[x-10,y],[x-6,y-5],[x+5,y-5],[x+9,y-2],[x+7,y+4],[x-5,y+4]],'#565c59');path([[x-9,y],[x-16,y-7]],'#565c59',3);oval(x+10,y-5,4,4,'#888b81');path([[x+7,y-7],[x+8,y-12],[x+10,y-8]],'#797f79');oval(x+11,y-5,.8,.8,'#f8c77d');
 for(let j=0;j<3;j++)path([[x-5+j*6,y+2],[x-6+j*6+Math.sin(t+j)*2,y+9]],'#454b49',2)
 }
}
function draw(s){
 const key=[visualMode,s.trees,Math.min(5,s.wood),Math.min(5,s.boards),s.progress,s.houses,s.house_levels.join(','),s.school,s.sites50.join(','),JSON.stringify(s.community_build),s.done,s.fence,s.gate,s.gate_closed,s.damage,s.expand,JSON.stringify(s.regions),JSON.stringify(s.projects.map(d=>[d.item,d.done]))].join('|');
 if(last!==key){terrain(s);last=key}
 resetTransform();box(0,0,W,H,'#627b4d');g.drawImage(ground,0,0,W,H);
 waterFX(s);smoke(s);wheelFX(s);
 let people=s.people.map((p,i)=>{
  let x=p.x+Math.cos(i*2.4)*(11+Math.floor(i/4)*8),y=p.y+Math.sin(i*2.4)*(11+Math.floor(i/4)*8);
  let m=motion.get(p.id)||{x,y},dist=Math.hypot(m.x-x,m.y-y);
  m.x+=(x-m.x)*.27;m.y+=(y-m.y)*.27;motion.set(p.id,m);return {x:m.x,y:m.y,i,p,walking:dist>2}
 }).sort((a,b)=>a.y-b.y);
 let live=new Set(s.people.map(p=>p.id));for(const id of motion.keys())if(!live.has(id))motion.delete(id);
 mapPeople=people;for(const v of people)person(v.p,v.x,v.y,v.walking,v.i,s);
 wolves(s);lighting(s);weatherFX(s);if(s.fire>s.clock_hours)fire(510,325);
 // A little drifting pollen by day / fireflies at night. Cosmetic, deterministic.
 if(s.running&&visualMode!=='eco'){for(let j=0;j<12*quality.detail;j++){let x=(j*149+animTime/95)%W,y=90+(j*83)%540+Math.sin(animTime/1300+j)*6,a=.3+.25*Math.sin(animTime/330+j);oval(x,y,dayBlend>.3?1.2:.8,dayBlend>.3?1.2:.8,rgb(255,233,156,a))}}
 for(const [k,x,y,n] of zoneList)tag(x,y+40,s.regions[k]?.found?n:'Неизвестно','#f8ebc8',85);
 if(s.school)tag(290,326,'Школа','#f8ebc8',62);
 for(let j=0;j<Math.min(s.houses,homeSlots.length);j++)if(s.house_levels[j]>=2)tag(homeSlots[j][0],homeSlots[j][1]+15,s.house_levels[j]+' этажа','#f8ebc8',58);
 const roofWork=s.community_build;
 if(roofWork?.kind==='floor'&&roofWork.level===3&&homeSlots[roofWork.home]){const [hx,hy]=homeSlots[roofWork.home];tag(hx,hy+34,'Этаж '+roofWork.progress+'/'+roofWork.cost,'#f8ebc8',88)}
 if(s.sites50.includes('yard'))tag(383,212,'Учебный двор','#f8ebc8',90);
 if(s.sites50.includes('storehouse'))tag(206,203,'Склад','#f8ebc8',60);
 if(s.projects.some(d=>!d.archived))tag(310,198,'Мастерская','#f8ebc8',92);
 tag(87,176,'Лес','#f8ebc8',52);tag(280,145,'Лесопилка','#f8ebc8',100);tag(472,134,'Ферма','#f8ebc8',68);
 tag(150,348,'Рынок','#f8ebc8',70);tag(460,329,s.done?'Дом':'Стройка','#f8ebc8',78);
 for(const {x,y,i,p} of people)if(s.active?.i===i)tag(Math.max(45,Math.min(555,x)),Math.max(18,y-31),p.name,colors[p.id%4],65);
 canvas.setAttribute('aria-label',s.done?'Карта живого поселения, домов '+s.houses:'Строительство первого дома, досок '+s.progress)
}

let techTreeKey='',state,editing,pending=false,posting=false,connectionFailures=0,healthProbe=false,lastStateText='',lastProgressAt=Date.now();
function el(tag,t,cls=''){const x=document.createElement(tag);x.className=cls;x.textContent=t;return x}
for(let i=0;i<12;i++)$('bar').append(el('i',''));
const cargo=p=>p.pack58?.units?' · '+p.pack58.title+' ×'+p.pack58.units:'';
function threshold(){
 $('threshold').textContent='Стиль сохраняется и отображается, но не меняет правила голода, сна или отдыха.';
}
let populationFilter='all',baseProfile='',baseStyle='',residentSignature='',residentWorldKey=null;
const residentCards=new Map();
const ageGroup=p=>p.age<16?'child':p.age>=65?'elder':'adult';
const residentName=(s,id)=>s.people.find(q=>q.id===id)?.name||s.dead.find(q=>q.id===id)?.name||'Неизвестно';
const homeName=p=>p.home==null?'Без дома':'Дом № '+(p.home+1);
const roleName=p=>p.age<16?(p.age<7?'Ребёнок':'Ученик'):
 [p.role,p.specialty&&p.specialty.toLocaleLowerCase('ru')!==p.role?.toLocaleLowerCase('ru')?p.specialty:''].filter(Boolean).join(' · ')||'Профессия не указана';
const placeName=p=>p.where?.startsWith('home')?homeName(p):({forest:'Лес',mill:'Лесопилка',market:'Рынок',farm:'Ферма',site:'Стройка',river:'Река',mountain:'Горы',wild:'Дикий лес',ruins:'Руины',school:'Школа'}[p.where]||'');
function vital(name,val,reverse=false){
 const v=Math.max(0,Math.min(100,Math.round(val))),o=el('div','','vital'),m=el('div','','meter'),bar=el('i','');
 bar.style.width=v+'%';if(reverse?v>=65:v<35)bar.classList.add('low');m.append(bar);o.append(el('span',name),el('strong',v+'%'),m);return o
}
function isDirty(){return $('profile').value!==baseProfile||$('style').value!==baseStyle}
function updateSaveState(){ $('save').disabled=!state?.people.some(p=>p.id===editing)||!isDirty() }
function residentViewport(){
 const vv=window.visualViewport;
 if(vv){$('edit').style.setProperty('--resident-vh',Math.max(120,vv.height-16)+'px');$('edit').style.setProperty('--resident-top',(vv.offsetTop+vv.height/2)+'px')}
}
window.visualViewport?.addEventListener('resize',residentViewport);
window.visualViewport?.addEventListener('scroll',residentViewport);
// Rank thresholds are supplied by the live read-only view, never duplicated here.
function renderResidentSkills61(p,s){
 const skill=Object.entries(p.skill||{});
 const ranks=Array.isArray(s.skill_ranks61)?s.skill_ranks61:[];
 $('skilltitle').textContent='Навыки · '+skill.length;
 const guide=$('residentSkillRanks61');
 guide.hidden=!ranks.length;
 guide.textContent=ranks.length?'Ранги по баллам: '+ranks.map(([min,title])=>title+' с '+min).join(' · ')+'.':'';
 const rows=skill.map(([name,val])=>{
  const data=Number.isFinite(val)?val:null;
  const rank=data===null?null:[...ranks].reverse().find(([min])=>data>=min);
  const row=el('div','','residentSkill61'),line=el('div','','skillLine61'),meter=el('div','','meter'),bar=el('i','');
  line.append(el('span',name,'skillName61'),el('span',data===null?'—':String(data).replace('.',',')+' балл.','skillPoints61'));
  if(rank)line.append(el('span',rank[1],'skillRank61'));
  bar.style.width=Math.max(0,Math.min(100,data??0))+'%';meter.append(bar);row.append(line,meter);
  return row;
 });
 $('residentskills').replaceChildren(...(rows.length?rows:[el('p','Навыков пока нет')]));
}
function updateResidentCard(s){
 if(!$('edit').open)return;
 const p=s.people.find(q=>q.id===editing);
 if(!p){$('residenttask').textContent='Житель больше не находится в поселении.';$('save').disabled=true;return}
 const active=s.people[s.active?.i]?.id===p.id?s.active:null;
 const facts=residentFacts61(p,active);
 const sig=JSON.stringify([facts,p.profile,residentArtKey61(p),s.skill_ranks61,p.pack58,p.bio58,p.training59,p.feedback59,p.name,p.role,p.specialty,p.age,p.home,p.where,p.health,p.energy,p.hunger,p.skill,p.parents,p.partner,p.mentor,p.caregiver,p.day_off,p.care_children,s.elder,p.coins,p.carry,p.plan,p.action,p.memory,p.current_order,p.goal_progress,p.mind51,p.life51,p.lessons51,p.guide50,p.guide_day50,p.dream,p.blessing,p.last_advice,p.last_reason,s.people.filter(q=>q.parents.includes(p.id)).map(q=>q.name)]);
 if(sig===residentSignature)return;residentSignature=sig;
 $('name').textContent=p.name;
 const art=$('residentPortrait61');if(art.dataset.id!==String(p.id)||art.dataset.key!==residentArtKey61(p)){art.replaceChildren(residentPortrait61(p));art.dataset.id=String(p.id);art.dataset.key=residentArtKey61(p)}
 $('residentProfile61').textContent=p.profile||'Текст не задан.';
 const m51=p.mind51;
 $('personal51').replaceChildren(el('b',m51.aim),el('p',[m51.trait,m51.mood,'Близкий человек — '+m51.friend,'Частое дело — '+(m51.preferred||'пока нет')].join(' · ')),...(p.life51?.history||[]).slice(-3).reverse().map(t=>el('p',t)));
 if(p.lessons51?.length){
  const notes=el('div','');notes.append(el('h3','Личная память · '+p.lessons51.length));
  for(const l of [...p.lessons51].reverse())notes.append(el('p','День '+l.day+' · '+l.advice),el('small',l.task+' · '+(l.result||l.obstacle||'нет подтверждения')));
  $('personal51').append(notes);
 }
 $('guide50').textContent=p.guide50?'Наставление Gemma · день '+p.guide_day50+' · '+p.guide50:'';
 const bag=p.pack58;
 $('stage58').textContent=p.stage58+' · '+(p.age<16?'Мечта — '+(p.dream||'выбирает ремесло'):p.role);
 $('load58').textContent=bag.title+(bag.units?' ×'+bag.units:'')+' · '+bag.mass+' / '+bag.limit+' кг';
 $('mass58').max=Math.max(1,bag.limit);$('mass58').value=bag.mass;
 $('job58').textContent=(p.training59?'Обучение · '+p.training59.role+' '+p.training59.n+'/2 · ':'')+(p.feedback59||'')+' · '+(p.current_order?'Поручение · '+p.current_order+' · ':'')+(p.last_reason||'')+(p.guide50?' · Нова — '+p.guide50:'');
 $('bio58').replaceChildren(...[...(p.bio58||[])].reverse().map(t=>el('p',t)));
 $('residentmeta').textContent=roleName(p)+' · '+p.age+' лет · '+(p.sex==='m'?'Мужской':'Женский')+' · '+homeName(p)+(p.previous57?' · раньше '+p.previous57:'');
 const main=$('residenttask');main.replaceChildren();
 const item=(label,text)=>{if(!text)return;const row=el('p','');row.append(el('b',label+': '),document.createTextNode(text));main.append(row)};
 item('Поручение',p.current_order||'Нет');
 if(active?.label)item('Выполняет',active.label);
 if(p.acted49)item('Последнее действие',p.action||'Нет записи');
 else if(p.action&&!/^ожидает$/iu.test(p.action))item('Запись',p.action);
 else if(!active?.label)item('Последнее действие','Пока не записано');
 if(facts.waiting)item('Мешает',facts.blocker);
 if(p.acted49&&p.last_reason&&p.last_reason!=='Пока нет решения')item('Почему тогда',p.last_reason);
 $('details').replaceChildren(vital('Здоровье',p.health),vital('Силы',p.energy),vital('Голод',p.hunger,true));
 $('residentPlace61').textContent=placeName(p)?'Место по записи: '+placeName(p):'';
 const children=s.people.filter(q=>q.parents.includes(p.id));
 $('residentfamily').replaceChildren(el('p',homeName(p)),el('p','Партнёр: '+(p.partner==null?'Нет':residentName(s,p.partner))),el('p','Родители: '+(p.parents.map(id=>residentName(s,id)).join(', ')||'Не указаны')),el('p','Дети: '+(children.map(q=>q.name).join(', ')||'Нет')),el('p','Монеты: '+p.coins));
 $('residentfamily').append(el('p','Причина действия: '+p.last_reason));
 if(p.last_advice)$('residentfamily').append(el('p','Совет Gemma: '+p.last_advice));
 if(p.age<16)$('residentfamily').append(el('p','Грамотность: '+(p.skill['грамотность']||0)+' · Навык мечты: '+(p.skill[p.dream]||0)));
 if(p.current_order)$('residentfamily').append(el('p',(p.order_source52||'Архивный план')+' · '+p.current_order));
 if(p.dream)$('residentfamily').append(el('p','Мечта: '+p.dream+' · шагов к цели: '+(p.goal_progress||0)),el('p','Благословение: '+p.blessing));
 if(p.caregiver)$('residentfamily').append(el('p','Присмотр: '+(p.care_children||[]).map(id=>residentName(s,id)).join(', ')));
 if(p.day_off)$('residentfamily').append(el('p','Сегодня выходной (кроме срочных дел)'));
 if(p.id===s.elder)$('residentfamily').append(el('p','Избран старостой'));
 if(p.mentor!=null)$('residentfamily').append(el('p','Наставник: '+residentName(s,p.mentor)));
 renderResidentSkills61(p,s);
 $('memory').replaceChildren(...(p.memory.length?p.memory.slice(-8).reverse().map(t=>el('p',t)):[el('p','Пока нет записей')]));
 updateSaveState()
}
function editById(id){
 const p=state?.people.find(q=>q.id===id);if(!p)return;
 editing=id;residentSignature='';baseProfile=p.profile;baseStyle=p.style;
 $('style').value=p.style;threshold();$('profile').value=p.profile;$('saved').textContent='';
 for(const key of ['residentSkills61','residentLife61'])$(key).open=false;
 residentViewport();$('edit').showModal();$('residentbody').scrollTop=0;updateResidentCard(state)
}
function edit(i){const p=state?.people[i];if(p)editById(p.id)}
function closeResident(){if(!isDirty()||confirm('Закрыть без сохранения изменений?'))$('edit').close()}
$('close').onclick=closeResident;$('edit').addEventListener('cancel',e=>{if(isDirty()){e.preventDefault();closeResident()}});
$('style').onchange=()=>{threshold();updateSaveState()};$('profile').oninput=updateSaveState;
function sortedResidents(pp,order){
 const list=[...pp];
 if(order==='name')list.sort((a,b)=>a.name.localeCompare(b.name,'ru')||a.id-b.id);
 else if(order==='age')list.sort((a,b)=>a.age-b.age||a.id-b.id);
 else if(order==='health')list.sort((a,b)=>a.health-b.health||a.id-b.id);
 else if(order==='role')list.sort((a,b)=>roleName(a).localeCompare(roleName(b),'ru')||a.name.localeCompare(b.name,'ru')||a.id-b.id);
 return list
}
function residentFacts61(p,active){
 const action=p.action||'Нет записи о действии';
 const plan=p.plan||'';
 const blocker=/^Жду (?:доски(?: |$)|материалы:)/iu.test(plan)?plan:'';
 const resting=p.day_off||/^(?:Спать|Сон|Отдых|Отдохнуть|Восстановить силы|Выходной)/iu.test(action);
 const live=active?.label||'';
 return {label:live?'Сейчас':p.acted49?'Последнее':'Запись',action:live||action,
         blocker,waiting:!!blocker&&!live&&!resting};
}
// Decorative, offline code-native artwork. The founder marker does not
// depend on profession, which may change, and a namesake gets a role emblem.
function residentArtKey61(p){
 if(p.id===0&&p.name==='Торен'&&p.sex==='m'&&p.birth_day===-10&&p.parents?.length===0)return 'toren';
 if(p.age<16)return 'sprout';
 return {'лесоруб':'forest','строитель':'home','фермер':'grain','торговец':'market','рыбак':'river','учитель':'book','лекарь':'leaf'}[p.specialty]||
     {'лесоруб':'forest','строитель':'home','фермер':'grain','торговец':'market','рыбак':'river'}[p.role]||'resident';
}
function residentPortrait61(p){
 const key=residentArtKey61(p);
 const accents=['#d3b47b','#a4c3ae','#c4ae91','#9ab6bf','#c7a292'];
 const accent=accents[(Math.abs(p.id)||0)%accents.length];
 const ns='http://www.w3.org/2000/svg';
 const svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 64 64');svg.setAttribute('aria-hidden','true');svg.setAttribute('focusable','false');svg.dataset.portrait=key;
 function shape(tag,props){
  const node=document.createElementNS(ns,tag);for(const [name,value] of Object.entries(props))node.setAttribute(name,value);
  svg.append(node);
 }
 const path=(d,fill)=>shape('path',{d,fill});
 shape('rect',{width:64,height:64,rx:9,fill:'#253e34'});
 shape('circle',{cx:32,cy:30,r:26,fill:key==='toren'?'#7c8b64':'#345448'});
 path('M0 55 16 39 32 49 47 31 64 49V64H0Z','#1a322a');
 if(key==='toren'){
  path('M2 46 13 29h-5l9-13 8 13h-4l10 17H2Zm40 1 8-15h-4l8-14 8 14h-4l6 15Z','#354b39');
  path('M4 64q2-16 18-22l8-3 15 5q13 4 16 20Z','#27372b');
  path('M14 64l10-18 10-4 15 8 3 14Z','#6c7859');
  path('M27 34h13v12l-8 9-7-7Z','#aa7758');
  path('M20 20q1-11 13-12 13 0 15 13l-2 17-8 9-12-4-7-12Z','#5b4637');
  path('M25 20q9-6 18 0l1 11-6 9-9-2-5-7Z','#c99971');
  path('M20 24l1-9 7-7 11 1 6 4 3 11-7-5-10-3-6 6-5 8Z','#42362c');
  path('M27 31l4 5 7 1 5-5-2 9-7 4-7-4Z','#624c3c');
  path('M27 24h5v2h-5Zm10 0h5v2h-5Z','#302f27');
  path('M32 26h3l1 7-4-1Zm-7 18 9 8 10-7 4 6-14 8-12-9Z','#a98b58');
  return svg;
 }
 const emblems={
  forest:'M32 13 21 30h6L17 43h13v8h4v-8h13L37 30h6Z',
  home:'M12 30 32 15l20 15-3 5-17-13-17 13Zm8 6 12-9 12 9v15H34V39h-5v12H20Z',
  grain:'M31 22h3v30h-3Zm3 7c9-2 12-6 13-12-7 1-12 5-13 12Zm-4 6c-8-1-12-5-13-12 7 1 12 5 13 12Zm4 5c8-1 12-5 13-12-7 1-12 5-13 12Zm-4 8c-9-2-12-6-13-12 7 1 12 5 13 12Z',
  market:'M14 27h36l-4-10H18Zm3 6h4v17h-4Zm26 0h4v17h-4ZM15 49h34v4H15Zm11-15h12v12H26Z',
  river:'M12 34c12-12 19-11 29-4l9-5v18l-9-5c-10 7-17 8-29-4Zm8 1h3v-3h-3Z',
  book:'M13 17q10-2 17 4v30q-7-5-17-3Zm38 0q-10-2-17 4v30q7-5 17-3Z',
  leaf:'M17 40q2-13 13-15 3-12 19-11-1 21-13 29-11 7-19-3Zm2 11 16-16-3-3-16 16Z',
  sprout:'M30 29q-15-1-15-14 14 0 17 12 4-12 17-12 0 13-15 14v20h-4Z',
  resident:'M24 24a8 8 0 1 1 16 0 8 8 0 1 1-16 0ZM16 50q1-15 16-15t16 15Z'
 };
 path(emblems[key],accent);return svg;
}
function residentCard(p,active){
 let card=residentCards.get(p.id);
 if(!card){const b=el('button','','person');b.type='button';b.onclick=()=>editById(p.id);card={b,sig:''};residentCards.set(p.id,card)}
 const f=residentFacts61(p,active),role=roleName(p);
 const sig=JSON.stringify([p.name,role,f,residentArtKey61(p)]);
 if(card.sig!==sig){
  card.sig=sig;card.b.classList.toggle('current',!!active);
  const line=el('span','','residentline61');
  line.append(el('b',p.name),el('small',role));
  const body=el('span','','personbody');
  const action=el('span','','residentaction61');
  action.append(el('span',f.label+': '+f.action,'plan'));
  if(f.waiting){
   const blocked=el('small',f.blocker,'residentblock61');blocked.title=f.blocker;
   action.append(blocked);
  }
  body.append(line,action);
  const art=el('span','','residentArt61');art.setAttribute('aria-hidden','true');art.append(residentPortrait61(p));
  card.b.replaceChildren(art,body);
 }
 return card.b
}
function setResidentList(s,pp,activeId){
 const node=$('people'),order=pp.map(p=>p.id).join(',');
 const cards=pp.map(p=>residentCard(p,p.id===activeId?s.active:null));
 if(node.dataset.order!==order){node.replaceChildren(...cards);node.dataset.order=order}
}
function familyDirectory(s){
 const rows=[],pairs=new Set(),byid=new Map(s.people.map(p=>[p.id,p])),childrenByPair=new Map();
  for(const c of s.people.filter(p=>p.parents.length===2)){const key=[...c.parents].sort((a,b)=>a-b).join(':');if(!childrenByPair.has(key))childrenByPair.set(key,[]);childrenByPair.get(key).push(c)}
 for(const p of s.people){
  const q=byid.get(p.partner); if(!q||q.partner!==p.id)continue;
  const key=[p.id,q.id].sort((a,b)=>a-b).join(':'); if(pairs.has(key))continue;pairs.add(key);
  const kids=childrenByPair.get(key)||[];
  rows.push([p.name+' и '+q.name,(p.home!=null&&p.home===q.home?homeName(p):'Раздельное жильё')+' · '+(kids.length?'Дети: '+kids.map(c=>c.name).join(', '):'Детей нет')]);
 }
 for(const c of s.people.filter(p=>p.parents.length)){
  const key=[...c.parents].sort((a,b)=>a-b).join(':');if(!pairs.has(key))rows.push([c.name,'Родители: '+c.parents.map(i=>residentName(s,i)).join(', ')])
 }
 $('familycount').textContent='Семьи и связи · '+pairs.size;
 const signature=JSON.stringify(rows);
 if($('familytree').dataset.signature!==signature){$('familytree').dataset.signature=signature;
  $('familytree').replaceChildren(...(rows.length?rows.map(([a,b])=>{const row=el('div','','familyrow');row.append(el('b',a),el('small',b));return row}):[el('p','Семейных связей пока нет','muted')]))
 }
}
function profiles(s){
 // A new world may reuse numeric IDs. Reset cache if time moves backward.
 if(residentWorldKey!==null&&s.turn<residentWorldKey){residentCards.clear();$('people').dataset.order='';$('people').replaceChildren()}
 residentWorldKey=s.turn;
 const pp=s.people,counts={adult:0,child:0,elder:0};pp.forEach(p=>counts[ageGroup(p)]++);
 const liveIds=new Set(pp.map(p=>p.id));for(const id of residentCards.keys())if(!liveIds.has(id))residentCards.delete(id);
 $('population_summary').textContent='Всего '+pp.length;
 $('residentHousing61').textContent='Домов '+s.houses+' · свободных мест '+Math.max(0,s.capacity-pp.length);
 $('countall').textContent=pp.length;$('countadult').textContent=counts.adult;$('countchild').textContent=counts.child;$('countelder').textContent=counts.elder;
 $('population_reason').textContent=s.demography.explanation+' · Семей репродуктивного возраста: '+s.demography.pairs+' · Возможных пар нового поколения: '+s.demography.future_pairs+' · '+s.demography.reason+' · Шанс '+s.demography.day_rate+'% за день при выполнении условий';
 updateResidentCard(s);
 if($('pane-people').hidden)return;
 const term=$('peoplequery').value.trim().toLocaleLowerCase('ru');
 const byMaterials=$('peoplestatus').value==='blocked';
 const activeId=s.active?.i==null?null:s.people[s.active.i]?.id;
 const matches=sortedResidents(pp.filter(p=>
   (populationFilter==='all'||ageGroup(p)===populationFilter)&&
   (!byMaterials||residentFacts61(p,p.id===activeId?s.active:null).waiting)&&
   (!term||[p.name,p.role,p.specialty,roleName(p),homeName(p),p.current_order].filter(Boolean).join(' ').toLocaleLowerCase('ru').includes(term))
 ),$('peoplesort').value);
 $('peoplefound').textContent=populationFilter!=='all'||term||byMaterials?'Найдено '+matches.length+' из '+pp.length+(populationFilter!=='all'?' · '+({adult:'16–64',child:'Дети',elder:'65+'}[populationFilter]):''):'';
 $('peopleempty').hidden=matches.length>0;
 setResidentList(s,matches,activeId);
 familyDirectory(s);
}
function showMatchingGroups(){if(state)profiles(state)}
$('peoplequery').oninput=showMatchingGroups;$('peoplesort').onchange=showMatchingGroups;$('peoplestatus').onchange=showMatchingGroups;
for(const b of document.querySelectorAll('[data-pop]'))b.onclick=()=>{populationFilter=b.dataset.pop;for(const c of document.querySelectorAll('[data-pop]'))c.setAttribute('aria-pressed',String(c===b));showMatchingGroups()};
function job(title,progress,total,worker,reason){let b=el('div','','jobcard'),line=el('div','','line');line.append(el('b',title),el('small',progress+'/'+total));let meter=el('div','','meter'),fill=el('i','');fill.style.width=Math.max(0,Math.min(100,progress/total*100))+'%';meter.append(fill);b.append(line,meter,el('p',worker),el('p',reason));return b}
// Format existing entries only: numerical action prefixes are turns, never dates.
function journal61Event(raw){
 const stamped=raw.match(/^День (\d+) *[·:—] *(.*)$/i);
 const day=stamped?Number(stamped[1]):null;
 const text=stamped?stamped[2]:raw;
 const event=(kind,title,detail='')=>({day,kind,title,detail});
 let m;
 if(text==='Дом готов'||(/^\d+ · [^·]+ · [^·]+ — /.test(text)&&/ · Дом готов(?=$| · | \()/.test(text)))return event('Стройка','Новый дом готов');
 if(m=text.match(/^Улучшение · (Дом № \d+) · (.+)$/))return event('Стройка',m[1]+' расширен',m[2]);
 if(text==='Открытие · школа построена')return event('Стройка','Школа построена');
 if(m=text.match(/^Gemma · ([^·]+) — готово$/))return event('Стройка','Постройка готова: '+m[1]);
 if(m=text.match(/^Жильё · (.+) · (дом № \d+) · жилищное ограничение снято$/))return event('Жильё',m[1]+' обрели подходящее жильё',m[2]);
 if(m=text.match(/^Открытие · ([^·]+?)(?: · (.+))?$/)){
  const detail=m[2]||'';
  return detail.startsWith('найдено ') ? event('Исследование',m[1],detail) : event('Открытие',m[1],detail);
 }
 if(m=text.match(/^Ночь: волков замечено ([1-9]\d*)$/))return event('Защита','У поселения замечены волки','Замечено: '+m[1]);
 if(text==='Волки держатся вдали от охраны или огня')return event('Защита','Волки держатся вдали','Помогли дозор или огонь.');
 if(text==='Волки повредили ограждение')return event('Защита','Волки повредили ограду');
 if(m=text.match(/^Волки проникли к запасам: потеряно еды (\d+)$/))return event('Защита','Волки добрались до запасов','Потеряно еды: '+m[1]);
 if(m=text.match(/^Родил(?:ся|ась) ([^·]+) · родители (.+)$/))return event('Семья','Пополнение в семье: '+m[1].trim(),'Родители: '+m[2]);
 if(m=text.match(/^Семья ждёт ребёнка · (.+)$/))return event('Семья','Семья ждёт ребёнка',m[1]);
 if(/ создали семью$/.test(text))return event('Семья',text);
 if(/ умер(?:ла)?$/.test(text)&&!text.includes(' · '))return event('Жители',text);
 if(m=text.match(/^Переселение · ([^·]+) · (Принят(?:а)?|Не принят(?:а)?)(?: · .*)?$/))return event('Переселение',m[1].trim()+' · '+m[2].toLowerCase());
 if(m=text.match(/^Выборы · (.+)$/))return event('Поселение',m[1]);
 return null;
}
let journal61Key='',journal61TechnicalKey='';
function renderJournal61(s){
 const important=s.log.map(journal61Event).filter(Boolean).slice(0,12);
 const key=JSON.stringify(important);
 if(key!==journal61Key){
  journal61Key=key;
  let seenDay=Symbol(), dated=important.some(q=>q.day!==null);
  const rows=[];
  for(const e of important){
   if(dated&&e.day!==seenDay){
    rows.push(el('h3',e.day===null?'Без указанного дня':'День '+e.day,'j61-date'));
    seenDay=e.day;
   }
   const card=el('article','','j61-entry');
   card.append(el('small',e.kind),el('b',e.title));
   if(e.detail)card.append(el('p',e.detail));
   rows.push(card);
  }
  $('journal61-events').replaceChildren(...(rows.length?rows:[el('p','Пока нет важных событий. Остальные записи доступны ниже.','j61-empty')]));
 }
 $('journal61-count').textContent=String(s.log.length);
 const visible=s.log.filter(v=>$('filter').value==='all'||/родил|Родил|умер|Совет|Критик|Архитектор|Управляющий|Исследователь|Открытие|Дом готов|семью/.test(v));
 const raw=JSON.stringify(visible);
 if(raw!==journal61TechnicalKey){
  journal61TechnicalKey=raw;
  $('log').replaceChildren(...(visible.length?visible.map(v=>el('div',v,v.includes('· Gemma ·')?'model':v.includes('Просьба')?'ask':'')):[el('p','Здесь появятся решения жителей и ответы на просьбу.')]));
 }
}

let sig51='';
function renderMind(s){
 if($('pane-mind').hidden)return;
 renderJournal61(s);
 const v=s.vision51, filter=$('filter51').value;
 const spent=Object.entries(s.today51.spent).map(([k,x])=>k+' −'+x).join(', ');
 $('era52').textContent=s.era52.name+' · следующий рубеж: '+s.era52.next;
 $('book52').replaceChildren(...s.book52.slice(0,5).map(e=>el('p','Замысел Gemma №'+e.plan+' · '+e.story)));
 $('overview51').replaceChildren(el('b',v.name?'Курс на год · '+v.name:'Gemma выбирает курс'),el('p',v.name?v.aim+' · осталось дней '+Math.max(0,v.until-s.day):'Первый план появится после ответа Gemma.'),el('p',s.forecast51),el('small','Расходы сегодня · '+(spent||'пока нет')),...s.goals_view.map(g=>el('small',g)));
 $('measures51').replaceChildren(...s.metrics51.map(v=>el('small',v)));
 const sig=JSON.stringify([s.journal51,filter]);if(sig===sig51)return;sig51=sig;
 const list=$('entries51');list.replaceChildren();
 for(const e of s.journal51){
  if(filter==='fix'&&!e.fixes.length||filter==='done'&&!e.result||filter==='ask'&&!e.person)continue;
  const card=el('article','','mindentry');
  card.append(el('b','День '+e.day+' · №'+e.id+' · '+e.goal));
  if(filter!=='ask'){
   card.append(el('p',e.reason),el('p','Проверка · '+e.check));
   for(const t of [e.project,e.arrival])if(t)card.append(el('small',t));
   for(const f of e.fixes)card.append(el('p',f,'fix51'));
  }
  card.append(el('p',e.name+' · '+e.prayer),el('p','Gemma · '+e.answer,'reply51'));
  if(e.blessed!==e.task)card.append(el('small','Выбор Gemma · '+e.blessed,'fix51'));
  card.append(el('small','Поручение · '+e.task),el('small','Результат · '+(e.result||e.obstacle||(e.summary?'не зафиксирован':'ожидается'))));
  if(e.summary&&filter!=='ask')card.append(el('p',e.summary));
  list.append(card);
 }
 if(!list.childElementCount)list.append(el('p','Здесь пока нет записей.'));
}
$('filter51').onchange=()=>{if(state)renderMind(state)};
let dbKey58='',deadKey58='';
// Read-only observer of the same committed snapshot as the map and the resident roster.
function observer60Model(s){
 const people=s.people||[],cargo=new Map();
 for(const p of people){const bag=p.pack58;if(bag&&Number.isFinite(bag.units)&&bag.units>0){const label=bag.title||'Груз без категории';cargo.set(label,(cargo.get(label)||0)+bag.units)}}
 const active=s.active&&people[s.active.i]&&s.active.label?people[s.active.i].id:null;
 const residents=people.map(p=>{
  const plan=p.plan||'',last=p.action||'Действие не записано';
  if(p.id===active)return [p.name,s.running?'Сейчас':'На паузе',s.active.label,'ob60-live'];
  if(/^(Жду |Каркас ·|Нужно поесть$|Сначала отдых$)/.test(plan))return [p.name,'Ожидание',plan,'ob60-wait'];
  if(/^Последнее · /.test(plan))return [p.name,'Последнее',plan.slice('Последнее · '.length),''];
  if(plan&&plan!==last)return [p.name,'Сведения',plan,''];
  return [p.name,'Последнее',last,''];
 });
 const floor=s.community_build?.kind==='floor'?s.community_build:null;
 let project='Новый дом не строится',pending=false;
 if(!s.done||s.expand){project=(!s.done?'Первый дом':'Дом № '+(s.houses+1))+' · '+s.progress+'/12 досок';pending=true}
 else if(floor){project=(floor.name||'Дом № '+(floor.home+1)+' · второй этаж')+' · '+floor.progress+'/'+floor.cost+' досок';pending=true}
 const haveBoards=s.boards>0,boardsWait=residents.find(r=>r[2]==='Жду доски с лесопилки');
 const reason=!pending?'':boardsWait&&!haveBoards&&!cargo.get('Доски')
  ?boardsWait[0]+' ждёт доски с лесопилки.'
  :'Причина возможного ожидания не указана.';
 const connected=people.filter(p=>p.home!=null).length;
 return {residents,cargo:[...cargo],project,reason,connected};
}
// The backend's era and technology view are authoritative. These are display
// checks, not simulation eligibility, and do not schedule work or spend goods.
function milestone61Model(s){
 const era=s.era52;
 if(!era?.next)return null;
 let next=era.next,steps=[],repeatsHousing=false;
 if(era.level===0&&!s.done&&Number.isFinite(s.progress)){
  repeatsHousing=true;
  steps=[
   [!!s.frame58,'Каркас'],
   [s.progress>=12,'Уложено досок: '+s.progress+'/12']
  ];
 }
 const id={2:'wheel_mill52',3:'lamps52',4:'rune52'}[era.level];
 const techs=s.technologies||[];
 const t=id&&techs.find(v=>v.tech_id===id);
 if(t&&t.status!=='done'){
  // Names in tech_view().requires are resolved from the actual recipe.
  steps=(t.requires||[]).flatMap(name=>{
   const dep=techs.find(v=>v.item===name);
   return dep?[[dep.status==='done',name]]:[];
  });
  if(id==='wheel_mill52'&&typeof s.regions?.river?.found==='boolean')steps.push([s.regions.river.found,'Разведка реки']);
  // Iron/knowledge have no construction reserve. Already started projects
  // are excluded: supplies may have been consumed.
  if(['iron','knowledge'].includes(t.material)&&['materials','available'].includes(t.status)&&Number.isFinite(s[t.material])&&Number.isFinite(t.cost)){
   steps.push([s[t.material]>=t.cost,(t.material==='iron'?'Железо':'Знания')+': '+s[t.material]+'/'+t.cost]);
  }
 }
 if(t&&id==='rune52'&&t.status==='done')next='Дальнейшие ремёсла';
 return {name:era.name,next,steps:steps.slice(0,3),repeatsHousing};
}
function renderMilestone61(v){
 const card=$('milestone61');
 card.hidden=!v;
 if(!v)return;
 $('milestone61-era').textContent='Сейчас · '+v.name;
 $('milestone61-next').textContent=v.next;
 $('milestone61-steps').hidden=!v.steps.length;
 $('milestone61-steps').replaceChildren(...v.steps.map(([ok,label])=>el('li',(ok?'Готово · ':'Не хватает · ')+label,ok?'mileDone61':'mileTodo61')));
}

let observer60Sig='';
function renderObserver60(s){
 const d=$('observer60');
 if(!d.open)return;
 const v=observer60Model(s);
 const milestone=milestone61Model(s);
 const sig=JSON.stringify([v,s.wood,s.boards,s.food,s.houses,s.capacity,milestone]);
 if(sig===observer60Sig)return;
 observer60Sig=sig;
 renderMilestone61(milestone);
 $('observer60-stocks').replaceChildren(...[[s.wood,'Брёвна'],[s.boards,'Доски'],[s.food,'Еда']].map(([n,label])=>{
  const box=el('div','','ob60-stat');box.append(el('b',String(n)),el('small',label));return box;
 }));
 const carried=v.cargo.map(([label,n])=>label+' ×'+n);
 $('observer60-transit').textContent='В пути: '+(carried.join(' · ')||'нет записанных грузов');
 $('observer60-housing').textContent='Домов '+s.houses+' · расселено '+v.connected+' из '+v.residents.length+' · вместимость '+s.capacity;
 $('observer60-project').textContent=v.project;
 $('observer60-project').hidden=!!milestone?.repeatsHousing;
 $('observer60-reason').textContent=v.reason;
 $('observer60-reason').hidden=!v.reason;
 $('observer60-residents').replaceChildren(...(v.residents.length?v.residents.map(([name,status,task,cls])=>{
  const row=el('div','','ob60-row');row.append(el('b',name+' · '+status,cls),el('small',task));return row;
 }):[el('p','Нет жителей','ob60-sub')]));
}
$('observer60-open').onclick=()=>{$('observer60').showModal();if(state)renderObserver60(state)};
$('observer60-close').onclick=()=>$('observer60').close();

const material61={wood:'брёвна',boards:'доски',iron:'железо'};
function roleLabel61(p){
 if(p.age<7)return 'Ребёнок';
 if(p.age<16)return 'Ученик';
 return p.specialty&&p.specialty.toLowerCase()!==p.role.toLowerCase()?p.role+' · '+p.specialty:p.role;
}
function workLine61(title,detail){
 const row=el('div','','waLine61');row.append(el('b',title));if(detail)row.append(el('p',detail));return row;
}
function aiEffectText61(name,delta){
 const n=new Intl.NumberFormat('ru',{maximumFractionDigits:8}).format(Math.abs(delta));
 if(delta<0)return name+': уменьшение на '+n;
 const exact={'еда доставлена':'Доставлено еды','доски':'Прибавилось досок на складе','брёвна':'Прибавилось брёвен на складе',
  'ремонт':'Устранено повреждений ограды','дома':'Построено домов','открытия':'Завершено разработок','деревья':'Посажено деревьев',
  'уложено досок':'Досок ушло на работы','этапы проекта':'Выполнено этапов','постройки':'Завершено построек',
  'железо':'Получено железа','здоровье':'Восстановлено здоровья','руда':'Получено руды','знания':'Получено знаний',
  'навыки взрослых':'Прирост навыков взрослых','навыки детей':'Прирост навыков детей'};
 return exact[name]?exact[name]+': '+n:name+': прибавилось '+n;
}
function aiHeading61(text,icon){
 const row=el('h3','','aiSummary61'),symbol=el('span',icon,'aiIcon61');
 symbol.setAttribute('aria-hidden','true');row.append(symbol,el('span',text));return row;
}
$('aiConnectionJump61').onclick=()=>{
 const outer=$('aiDiagnostics61'),inner=$('aiConnection61');
 outer.open=true;inner.open=true;inner.querySelector('summary').focus();inner.scrollIntoView({block:'nearest'});
};
function renderAIPanel61(s){
 const g=s.gemma,plan=s.director;
 const modes={thinking:'Модель готовит ответ',testing:'Идёт проверка на копии',disabled:'Модель выключена',
  offline:'Модель не на связи',retry:'Ждём новой попытки',loading:'Модель загружается или занята',checking:'Проверяем связь',ready:'Модель на связи'};
 $('aiActivity61').textContent=modes[g.status]||'Связь ещё не проверена';
 let statusText='';
 if(g.status==='ready'){
  statusText=g.generation_error?'Последний ответ не получен.':g.generated?'Модель уже ответила.':plan?'В этом запуске ответа ещё не было.':'Ждём первый ответ';
 }
 if($('gemmastatus').textContent!==statusText)$('gemmastatus').textContent=statusText;
 $('gemmastatus').hidden=!statusText;
 const clock=$('aiClock61');clock.hidden=!s.waiting_clock53;clock.textContent=s.waiting_clock53?'Часы ждут ответа модели.':'';
 const probe=[g.message,g.probe].filter(Boolean);$('probe61').textContent=[...new Set(probe)].join(' · ');
 $('aiConnectionJump61').hidden=!(['offline','retry','loading'].includes(g.status)||(g.status==='ready'&&g.generation_error));
 const stages={'Выбор стратегии':'Выбирает план','Уточнение изобретения':'Уточняет идею','Личное наставление':'Готовит совет жителю','Восстановление связи':'Проверяет связь'};
 const box=$('master'), detail=$('planDetailsBody61');detail.replaceChildren();box.replaceChildren();
 const activePlan=!!plan&&s.live;
 const current=g.status==='thinking'&&stages[s.council_status]?stages[s.council_status]:activePlan?'Ответ принят · '+plan.focus:'Поселение действует по правилам';
 box.append(aiHeading61('Что Нова делает','◎'),el('p',current,'aiHeadline61'));
 if(activePlan&&s.queue59.length)box.append(el('p','Дальше: '+s.queue59[0],'aiHeadline61'));
 box.append(aiHeading61('Что получилось','✓'));
 const effects=Object.entries(plan?.effects||{}).filter(([,v])=>Number.isFinite(v)&&v!==0).map(([name,v])=>aiEffectText61(name,v));
 const result=effects.length?(activePlan?'По принятому плану: ':'По прошлому плану: ')+effects.slice(0,2).join(' · ')+(effects.length>2?' · ещё '+(effects.length-2)+' в подробностях':''):
  plan?'По плану пока нет подтверждённых изменений.':'Принятого плана пока нет.';
 box.append(el('p',result,'waResult61'));
 if(plan){
  const headline=activePlan?'Текущий принятый план':'ПРОШЛЫЙ ПЛАН · НЕ АКТИВЕН';
  detail.append(el('b',headline+' · №'+plan.id+' · '+plan.focus));
  if(effects.length)detail.append(el('p','Изменения по этому плану: '+effects.join(' · ')));
  if(plan.proposed&&plan.proposed!==plan.focus)detail.append(el('p','Изначально Gemma предложила: '+plan.proposed));
  if(plan.reason)detail.append(el('p','Причина плана: '+plan.reason));
  if(s.live&&s.queue59.length)detail.append(el('p','Очередь: '+s.queue59.join(' → ')));
  if(plan.guide)detail.append(el('p','Наставление: '+plan.guide));
  for(const value of [plan.project,plan.site?'Стройка · '+plan.site:'',plan.vision?'Курс · '+plan.vision:'',plan.check?'Проверка · '+plan.check:'',plan.arrival,s.score50,s.sites_text50,plan.fixes?.length?'Поправки правил · '+plan.fixes.join(' / '):'',s.reviews[0]?'Предыдущий план · '+s.reviews[0]:''])if(value)detail.append(el('p',value));
 }
 $('cycleinfo').textContent=(activePlan?'План действует':'Действуют правила')+' · '+s.council_status;
 $('roster').replaceChildren(...s.people.map(p=>workLine61(p.name+' · '+roleLabel61(p),(p.current_order?'Поручение: '+p.current_order+' · ':'')+(p.outcome||p.action||''))));
}
function stockInTransit61(s,title){
 return s.people.reduce((sum,p)=>sum+(p.pack58?.title===title?p.pack58.units:0),0);
}
// Static in-app art. Data only selects an existing picture; never becomes SVG markup.
const worksArt62={
 house:'<path fill="#9a704a" d="M4 11l8-7 8 7v9H4z"/><path fill="#bd8556" d="M2 12l10-9 10 9"/><path fill="#3a5143" d="M10 14h4v6h-4z"/>',
 fence:'<path fill="#ac8151" d="M4 19V6l2-3 2 3v13zm12 0V6l2-3 2 3v13z"/><path d="M8 9h8m-8 6h8"/>',
 gate:'<path fill="#9b724a" d="M3 20V5h3v15m12 0V5h3v15"/><path d="M6 9h12v10H6zM7 10l10 8m0-8l-10 8"/>',
 frame:'<path d="M4 20V10l8-6 8 6v10M4 10h16M4 19h16m-15-1l6-7m8 7l-6-7"/>',
 workshop:'<path fill="#ae8152" d="M3 13h18v4H3z"/><path d="M6 17v4m12-4v4M8 13V8l4-4h5v9m-7-3h5"/>',
 store:'<path fill="#96774f" d="M4 6h16v14H4z"/><path d="M4 11h16m-13 2l10 5m0-5l-10 5m-4-9h12"/>',
 discovery:'<path fill="#b29a65" d="M12 3l2.4 6.6L21 12l-6.6 2.4L12 21l-2.4-6.6L3 12l6.6-2.4z"/><path stroke="#8ba990" d="M19 4v4m-2-2h4"/>',
 logs:'<path fill="#805e41" d="M4 15l9-5 6 4-9 6zM4 9l9-5 6 4-9 6z"/><ellipse fill="#c8a470" cx="6.5" cy="11" rx="3" ry="3"/><ellipse fill="#c8a470" cx="6.5" cy="17" rx="3" ry="3"/><path stroke="#866843" d="M6 10h1v2M6 16h1v2"/>',
 boards:'<path fill="#c39a65" d="M3 15l13-8 5 3-13 8zm0-5l13-8 5 3-13 8zm0 8l2-1 3 2 11-7 2 1-13 8z"/>',
 food:'<path fill="#ad8855" d="M4 12h16l-2 7H6z"/><path stroke="#a1b98a" d="M12 12V4m0 2L8 5m4 4l4-3m-4 4l-4-2"/>',
 berries:'<path fill="#7ea575" stroke="#9bb587" d="M11 8Q8 2 4 6q3 4 7 2zm1 0q2-6 7-4-2 4-7 4z"/><path fill="none" stroke="#9bb587" d="M12 6v5"/><circle fill="#b9646d" stroke="#59333e" cx="9" cy="13" r="3.5"/><circle fill="#9b4e5d" stroke="#59333e" cx="16" cy="13" r="3.5"/><circle fill="#c87578" stroke="#59333e" cx="12.5" cy="18" r="3.5"/>',
 mushrooms:'<path fill="#e1c6a1" d="M9 10h5l1 9H8z"/><path fill="#b4815d" d="M3 12q0-8 8-8t9 8q-7 3-17 0z"/><path fill="#e2b980" d="M16 15q2-5 6-1v3h-6z"/><path d="M19 17v3"/>',
 fish:'<path fill="#8caeb2" d="M3 12l5-5q7-2 11 5-4 7-11 5zM3 12l-1-5v10z"/><circle fill="#2c413e" stroke="none" cx="15" cy="11" r="1.2"/>',
 herbs:'<path stroke="#a9c393" fill="#799e74" d="M11 19v-7q-7 1-8-7 7 0 8 6 2-7 9-7-1 9-9 9m0 2q6-4 7 0-3 4-7 2"/>',
 stone:'<path fill="#8e9b93" d="M3 16l4-8 6-3 7 6 1 7H4z"/><path stroke="#b1b9a7" d="M7 8l4 5 6-3m-6 3-2 5"/>',
 ore:'<path fill="#777e72" d="M3 17l4-9 6-3 7 6 1 7H4z"/><path fill="#b48b63" d="M7 12l4-3 3 3-2 4-4-1m7-4l3 2-2 3-2-2"/>',
 iron:'<path fill="#929f9e" d="M4 15l4-6 8-2 4 4-3 6-10 2z"/><path stroke="#c5ccba" d="M4 15l9-3 7-1m-7 1-2 5"/>',
 book:'<path fill="#927756" d="M3 5q6-2 9 2 3-4 9-2v13q-6-1-9 2-3-3-9-2z"/><path d="M12 7v13M6 9l3 1m6 0l3-1m-12 4l3 1m6 0l3-1"/>',
 resin:'<path fill="#c6a055" d="M12 4q6 7 6 11a6 6 0 0 1-12 0q0-4 6-11z"/><path stroke="#f4d5a1" d="M10 12q-2 4 0 5"/>',
 glue:'<path fill="#9c855f" d="M8 7h8v4l2 3v6H6v-6l2-3z"/><path fill="#cbb17b" d="M8 4h8v3H8zm1 11h6v3H9z"/>',
 axe:'<path stroke="#ba8b58" stroke-width="3" d="M6 20L16 5"/><path fill="#9fa9a3" d="M12 7l3-4 6 4-3 5z"/>',
 knife:'<path fill="#c4cbb4" d="M10 14L20 4q2 6-6 12z"/><path stroke="#a27850" stroke-width="3" d="M4 20l7-7"/>',
 rod:'<path stroke="#bb9d61" d="M4 20L16 4h4v10q0 4-3 4-2 0-2-2"/><path stroke="#9bb1ad" d="M17 10v3"/>',
 press:'<path d="M5 20V5h14v15M5 18h14m-7-15v13m-3-7h6"/><path fill="#9b8157" d="M8 14h8v3H8z"/>',
 saw:'<path fill="#9daea8" d="M8 11l12-6 1 3-2 2v2l-2 1v2l-3 1-5-1z"/><path fill="#8d6744" d="M3 14l4-5 3 4-3 5z"/>',
 cart:'<path fill="#9e7650" d="M4 6h16l-3 9H7z"/><path d="M4 6L2 3"/><circle fill="#5c6550" cx="8" cy="18" r="2"/><circle fill="#5c6550" cx="16" cy="18" r="2"/>',
 wheel:'<circle fill="#796445" cx="12" cy="12" r="8"/><path d="M12 4v16M4 12h16M7 7l10 10M17 7L7 17"/><circle fill="#bc9c62" cx="12" cy="12" r="2"/>',
 lantern:'<path fill="#a58753" d="M8 6h8l3 13H5zM9 5q3-5 6 0"/><path fill="#e8bd68" d="M9 10h6l2 6H7z"/>',
 field:'<path stroke="#acb784" d="M6 19l2-14m4 14V4m4 15 2-13M3 20h18"/><path stroke="#cfb577" d="M5 7l3 2 3-4m-1 5l2 2 3-4m-1 4l3 2 3-4"/>',
 water:'<path fill="#7ea3a7" d="M12 4q7 7 7 11a7 7 0 0 1-14 0q0-4 7-11z"/><path d="M8 15q1 3 4 3"/>',
 health:'<path fill="#9d7553" d="M4 8h16v12H4zM8 8V5h8v3"/><path stroke="#e4c998" d="M12 11v6m-3-3h6"/>',
 mountain:'<path fill="#839286" d="M3 19L10 6l4 6 3-4 5 11z"/><path stroke="#d0d3ba" d="M8 10l2 2 2-2"/>',
 grove:'<path fill="#7e9d77" d="M3 16l4-8 4 8zm8 0l5-11 5 11z"/><path d="M7 16v4m9-4v4"/>',
 ruins:'<path fill="#97947d" d="M4 20V8h4v12m8 0V6h4v14M3 8l5-3 7 1 3-3 3 3"/>'
};
const worksItems62={
 'Брёвна':['logs','Материал'],'Доски':['boards','Материал'],'Еда':['food','Запасы'],
 'Руда':['ore','Материал'],'Железо':['iron','Материал'],'Знания':['book','Знание'],
 'Рыба':['fish','Пища'],'Грибы':['mushrooms','Пища'],'Ягоды':['berries','Пища'],
 'Травы':['herbs','Добыча'],'Камень':['stone','Материал'],'Смола':['resin','Материал'],
 'Нож':['knife','Инструмент'],'Удочка':['rod','Инструмент'],'Топор':['axe','Инструмент'],
 'Клей':['glue','Материал'],'Пресс':['press','Инструмент'],'Каркас':['frame','Стройка']
};
const worksTech62={seed:'field',irrigation:'water',store:'store',saw:'saw',cart:'cart',axe:'axe',mine:'mountain',
 water:'water',sanitation:'water',clinic:'health',books:'book',watch:'fence',reinforce:'fence',
 wheel_mill52:'wheel',records52:'book',lamps52:'lantern',rune52:'lantern'};
const worksSite62={floor:'house',school:'book',storehouse:'store',yard:'frame',river:'water',mountain:'mountain',ruins:'ruins',wild:'grove'};
function worksSvg62(request){
 const id=Object.hasOwn(worksArt62,request)?request:'discovery';
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 for(const [key,val] of Object.entries({viewBox:'0 0 24 24',class:'worksIcon62','aria-hidden':'true',focusable:'false','data-work-art':id,'stroke':'#dec28a','stroke-width':'1.35','stroke-linecap':'round','stroke-linejoin':'round',fill:'none'}))svg.setAttribute(key,val);
 svg.innerHTML=worksArt62[id];
 return svg;
}
function worksDecor62(row,id){
 const title=row.querySelector('b');
 if(title){title.prepend(worksSvg62(id));title.classList.add('worksArtTitle62')}
 return row;
}
function worksStock62(text){
 const item=text.split(' ×',1)[0], p=el('p',text,'worksStock62');
 if(Object.hasOwn(worksItems62,item))p.prepend(worksSvg62(worksItems62[item][0]));
 return p;
}
function worksDiscovery62(s,name,v){
 const item=Object.hasOwn(worksItems62,name)?worksItems62[name]:null;
 const food=['Ягоды','Грибы','Рыба'].includes(name);
 const amount=s.stock58?.[name];
 const result=Number.isFinite(amount)?'на складе '+amount+(food?' (в запасе еды)':''):food?'входит в запас еды':'';
 return worksDecor62(workLine61(name,[item?.[1]||'Открытие',result,v.name,'День '+v.day].filter(Boolean).join(' · ')),item?.[0]||'discovery');
}
for(const mark of document.querySelectorAll('#pane-work [data-works62]'))mark.replaceChildren(worksSvg62(mark.dataset.works62));

function renderWorks61(s,site,siteName){
 const construction=[],crafts=[],exploration=[];
 const onRoad=stockInTransit61(s,'Доски');
 const boardsStatus='Доски: '+s.boards+' на складе · '+onRoad+' в пути';
 const homesWait=s.done&&s.defense&&s.damage?'Ремонт ограды получает доски первым. ':'';
 if(s.damage)construction.push(worksDecor62(workLine61('Ремонт ограды · повреждений '+s.damage,boardsStatus),'fence'));
 if(!s.done||s.expand)construction.push(worksDecor62(job('Дом № '+(s.houses+1),s.progress,12,s.frame58?'Уложено в дом · каркас готов':'Каркас ещё не готов',homesWait+(s.frame58?boardsStatus:s.brief58)),'house'));
 if(site)construction.push(worksDecor62(job(siteName,site.progress,site.cost,site.kind==='floor'?(site.level===3?'Уложено в третий этаж':'Уложено во второй этаж'):'Уложено в постройку',homesWait+boardsStatus),worksSite62[site.kind]||'house'));
 if(s.done&&s.defense&&s.fence<16)construction.push(worksDecor62(job('Ограда',s.fence,16,'Строительство',boardsStatus),'fence'));
 if(s.done&&s.defense&&!s.gate&&s.fence===16)construction.push(worksDecor62(job('Ворота',s.gate58||0,4,'Строительство',boardsStatus),'gate'));
 for(const project of s.projects.filter(p=>!p.done&&!p.archived)){
   const stop=s.survival_active&&['пополнить запасы еды','забота о здоровье','расширить жильё','ремонт и защита'].includes(s.survival_goal);
   const missing=Math.max(0,project.cost-(s[project.material]||0));
   crafts.push(worksDecor62(job(project.item,project.progress||0,3,s.people.find(p=>p.id===project.id)?.name||'Нет исполнителя',stop?'Пауза: выживание':project.progress?'В работе':missing?'Не хватает: '+(material61[project.material]||project.material)+' ×'+missing:'Материалы доступны'),worksTech62[project.tech_id]||'workshop'));
 }
 if(s.expedition)exploration.push(worksDecor62(workLine61('Экспедиция · '+({river:'Река',mountain:'Горы',ruins:'Руины',wild:'Дикий лес'}[s.expedition.region]||s.expedition.region),(s.people.find(p=>p.id===s.expedition.id)?.name||'Нет исполнителя')+' · '+(s.expedition.stage==='back'?'Возвращается':'Исследует')),worksSite62[s.expedition.region]||'discovery'));
 const active=[...construction,...crafts,...exploration];
 const head=el('section','','waCard61');
 if(s.live&&s.queue59.length)head.append(el('b','Шаг плана · '+s.queue59[0]));
 else head.append(el('b',active.length?'В работе · '+active.length:'Нет активных проектов'));
 if(s.last59)head.append(el('p','Последний итог · '+s.last59));
 const blocks=s.people.filter(p=>p.age>=16&&p.plan&&/^(Жду |Каркас · )/.test(p.plan));
 if(blocks.length)head.append(el('p',blocks.map(p=>p.name+': '+p.plan).join(' · ')));
 $('work').replaceChildren(head,...active.slice(0,3));
 $('buildMeta61').textContent=construction.length?String(construction.length):'';
 $('buildDetails61').replaceChildren(...(construction.length?construction.map(n=>n.cloneNode(true)):[el('p','Нет активных строительных проектов','waMeta61')]),el('small','Домов: '+s.houses+' · улучшено этажей: '+s.community_stats.upgrades+(s.school?' · школа готова':'')));
 $('craftMeta61').textContent=crafts.length?String(crafts.length):'';
 const box=$('craftJobs61');box.replaceChildren(el('p','Руда: '+s.ore+' · железо: '+s.iron,'waMeta61'),...crafts.map(n=>n.cloneNode(true)));
 const found=Object.entries(s.known58).filter(([,v])=>v&&Number.isFinite(v.day)).sort((a,b)=>b[1].day-a[1].day);
 const today=found.filter(([,v])=>v.day===s.day+1).length;
 $('discoverMeta61').replaceChildren(today?el('span','Сегодня: '+today,'waNew61'):el('span',found.length?String(found.length):''));
 $('discover61').replaceChildren(...exploration.map(n=>n.cloneNode(true)),el('p','Изучено мест: '+Object.values(s.regions).filter(v=>v.found).length+'/4 · знания '+s.knowledge,'waMeta61'),el('p','Лес · деревьев на корню: '+s.trees+' (не склад)','waMeta61'),...found.slice(0,8).map(([name,v])=>worksDiscovery62(s,name,v)),...(!found.length?[el('p','Записей об открытиях пока нет','waMeta61')]:[]));
 const guesses=Object.keys(s.ideas58).filter(k=>!s.known58[k]);
 $('ideas58').textContent=guesses.length?'Гипотезы, не проверено: '+guesses.join(', '):'';
 $('supply61').replaceChildren(...s.people.filter(p=>p.age>=16).map(p=>workLine61(p.name+' · '+roleLabel61(p),p.plan||p.action||'Ожидает')));
}

function render(s){
 $('families59').replaceChildren(...s.families59.map(x=>el('p',x)));
 $('chain58').textContent=s.brief58;
 const k58=JSON.stringify(s.db58);
 if(k58!==dbKey58){dbKey58=k58;$('db58').replaceChildren(...s.db58.map(worksStock62))}
 const tomb=JSON.stringify(s.dead.map(p=>[p.id,p.death_day]));
 if(tomb!==deadKey58){deadKey58=tomb;$('memtitle58').textContent='Память поселения · '+s.dead.length;
 $('dead58').replaceChildren(...[...s.dead].reverse().map(q=>{
 const d=el('details','');d.append(el('summary',q.name+' · '+q.age+' лет · '+q.role),el('p','День смерти · '+(q.death_day+1)),el('p','Родители · '+(q.parents||[]).map(i=>residentName(s,i)).join(', ')),el('p','Навыки · '+Object.entries(q.skill||{}).map(([a,b])=>a+' '+Math.round(b)).join(', ')),...(q.bio58||[]).map(t=>el('p',t)),...(q.memory||[]).slice(-4).map(t=>el('p',t)));return d}))}

 renderMind(s);
 state=s;
 renderScreen61(s);
 renderObserver60(s);
 updateAudio(s);
 if(!$('agentprofile').dataset.loaded){$('agentprofile').value=s.council_profiles[$('agent').value];$('agentprofile').dataset.loaded='1'}
 renderAIPanel61(s);
 $('diary49').replaceChildren(...s.goals_view.map(v=>el('p',v)),...s.diary49.slice(0,8).map(v=>el('p',v)));
 $('test54').disabled=s.testing54;
 for(const id of ['suite60','copy60'])$(id).disabled=s.testing54;
 $('test54').textContent=s.testing54?'Идёт тест…':'Тест Gemma · 4 жителя';$('out54').textContent=s.lab54;
 $('testBadge61').hidden=!s.testing54;
 $('aistats').textContent='Прямые поручения за всё время · '+s.counts49.assigned+' из '+s.counts49.work+' · Быт и ожидание · '+s.counts49.life+' · Запросов с учётом старого мира · '+s.ai_stats.requests;
 $('prayerlog').replaceChildren(...s.prayers.slice(-15).reverse().map(p=>{const d=el('div','','jobcard');d.append(el('b',p.name+' · день '+p.day),el('p',(p.request||'Старая запись')+' · '+(p.decision||'')),el('p',p.error?'Не применено: '+p.error:p.advice||p.goal||''));if(p.after)d.append(el('p','Было: '+(p.before||'—')),el('p','Стало: '+p.after));return d}));
 $('gemmatoggle').textContent=s.gemma.enabled?'Временно только правила':'Вернуть Gemma';
 $('cdiag').textContent=s.director_diag;
 if(document.activeElement!==$('birth_rate'))$('birth_rate').value=String(s.birth_rate);
 if(document.activeElement!==$('age_speed'))$('age_speed').value=String(s.age_speed);
 $('demography').textContent='Взрослые: '+s.people.filter(p=>p.age>=16).length+' · Дети: '+s.people.filter(p=>p.age<16).length+' · Ожидается детей: '+s.demography.pregnancies+' · Рождений: '+s.births+' · Смертей: '+s.dead.length+' · Открытий: '+s.projects.filter(d=>d.done&&!d.archived).length+' · Здоровье: '+Math.round(s.people.reduce((a,p)=>a+p.health,0)/Math.max(1,s.people.length))+'%';
 $('demography').textContent+=' · Трудоспособные: '+s.demography.working+' · Старшие 65+: '+s.demography.elders+' · Семьи репродуктивного возраста: '+s.demography.pairs+' · '+s.demography.explanation+' · '+s.demography.reason;

 if(!$('archprofile').dataset.loaded){$('archprofile').value=s.architect_profile;$('archprofile').dataset.loaded='1'}
 $('speed').textContent=s.waiting_clock53?'Авто · часы ждут окончания плана':(s.auto51?'Авто · ':'')+'1 игровой час за '+(1/s.speed).toFixed(2)+' с';
 if(document.activeElement!==$('quick_speed'))$('quick_speed').value=String(s.auto51?0:s.speed);
 $('sync53').textContent=s.sync_status;
 $('origin53').textContent='Исходный мир · '+s.origin53;
 const d=s.community_build, cname=d?(d.name|| (d.kind==='school'?'Школа':'Дом № '+(d.home+1)+' · второй этаж')):'';
 const e=s.election, elder=s.people.find(p=>p.id===s.elder);
 const candidate=s.candidate, stats=s.community_stats;
 $('civic').textContent=(elder?'Староста: '+elder.name:'Староста не выбран')+(candidate?' · Кандидат: '+candidate.name+' · '+candidate.specialty+' · '+(candidate.reason||'Ожидает'):'');
 const students=s.people.filter(p=>p.age>=7&&p.age<16),avg=students.length?Math.round(students.reduce((a,p)=>a+(p.skill['грамотность']||0),0)/students.length):0;
 const elected=e.votes?Object.entries(e.votes).filter(([id,v])=>v>0).map(([id,v])=>residentName(s,Number(id))+': '+v).join(', '):'Нет голосования';
 $('society').replaceChildren(el('p','День '+s.day+' · '+s.phase+' · мест '+s.people.length+'/'+s.capacity),el('p','Староста: '+(elder?.name||'—')+' · '+elected),job('Грамотность учеников',avg,100,students.length+' учеников','Школа: '+(s.school?'открыта':'обучение дома')),el('p','Уроков: '+stats.lessons+' · помощи мастерам: '+stats.help+' · общений: '+stats.visits+' · выходных: '+stats.days_off),...s.people.filter(p=>p.caregiver).map(p=>el('p',p.name+' присматривает: '+(p.care_children||[]).map(id=>residentName(s,id)).join(', '))),el('p','Дежурный: '+(s.guard==null?'Нет':residentName(s,s.guard))),el('p','Переселенцы: принято '+stats.accepted+' · отказано '+stats.declined),...(candidate?[el('p',candidate.name+' · '+candidate.specialty+' · '+(candidate.reason||'Ожидает решения'))]:[]),...s.migration_log.slice(-3).reverse().map(x=>el('p',x.name+' · '+x.decision+' · '+x.source+' · '+x.reason,'muted')));
 const current=s.projects.find(d=>!d.done);$('quick').textContent=d?cname+' · '+d.progress+'/'+d.cost+' досок':current?current.item+' · '+(current.progress||0)+'/3 · '+(s.people.find(p=>p.id===current.id)?.name||'Нет исполнителя'):s.expand?'Дом № '+(s.houses+1)+' · '+s.progress+'/12':'Жители: '+s.people.length+' · Дома: '+s.houses;

 $('version').textContent='v0.62 · '+String(Math.floor(s.hour)).padStart(2,'0')+':'+String(Math.floor(s.hour%1*60)).padStart(2,'0')+' · Г'+(s.world_year+1)+' / М'+s.calendar_month+' / Д'+s.calendar_day+' · '+s.season;
 $('title').textContent=s.done?(s.houses>1?'Домов построено — '+s.houses:'Дом построен'):s.houses?'Строительство':'Первый дом';
 let value=s.done?(s.damage||s.fence<16?Math.round(s.fence/16*12):0):s.progress;
  if(s.done)$('title').textContent=s.expand?'Строится дом № '+(s.houses+1):(s.damage?'Ремонт ограждения':current?current.item:s.fence<16?'Защита поселения':'Развитие поселения'); if(s.expand)value=s.progress; else if(s.damage)value=Math.max(0,12-Math.ceil(s.damage/16*12)); else if(current)value=(current.progress||0)*4; else if(s.fence===16&&!s.damage)value=0;
 $('amount').textContent=s.done&&!s.expand?(s.damage?'Повреждений: '+s.damage+'/4':current?(current.progress||0)+' / 3 этапов':s.fence<16?s.fence+' / 16 забора':s.expedition?'Экспедиция':'Стабильно'):value+' / 12 досок';
 if(d&&!s.expand&&!s.damage){$('title').textContent=cname;value=Math.round(d.progress/d.cost*12);$('amount').textContent=d.progress+' / '+d.cost+' досок'}
 [...$('bar').children].forEach((x,i)=>x.className=i<value?'on':'');
 $('why').textContent=s.reason;
 $('stockFood61').textContent=s.food;
 $('stockWood61').textContent=s.wood;
 $('stockBoards61').textContent=s.boards+' склад';
 $('stockBoardsRoad61').textContent=stockInTransit61(s,'Доски')+' в пути';
 $('start').disabled=s.running||s.busy&&!s.running;$('stop').disabled=!s.running;$('step').disabled=s.busy||s.running;
 $('ask').disabled=s.request||s.done;
 $('ask').hidden=s.done;
 $('manualRequest61').hidden=s.done;
 $('reply').textContent=!s.done&&s.reply?'Лесопилка — «'+s.reply+'»':'';
 const total=Math.floor(s.hour*60), stamp=String(Math.floor(total/60)).padStart(2,'0')+':'+String(total%60).padStart(2,'0');
 let status='День '+(s.day+1)+' · '+stamp+' · '+(s.waiting_clock53?'Часы ждут окончания плана':s.running?'Мир живёт':'Пауза')+(s.gemma.status==='thinking'?' · Gemma думает':'');
 if(s.busy&&!s.running)status+=' · Затем пауза';
 $('status').textContent=s.error||status+' · '+s.council_status;
 profiles(s);
 const rows=s.projects.map(d=>{let b=el('div','');b.style.cssText='padding:10px;border-bottom:1px solid #476556';let p=s.people.find(p=>p.id===d.id);let progress=d.archived?(d.progress||0):d.done?3:d.progress||0;let reason=d.archived?'Архив · без активного эффекта':d.done?'Готово · '+(d.benefit||'Без эффекта'):progress?'В работе':s[d.material]<d.cost?'Ожидает материалы':'Готов к работе';b.append(el('b',d.item+' · '+progress+'/3'),el('p',(p?.name||'Нет исполнителя')+' · '+d.profession),el('p',d.task),el('small',reason+' · '+d.cost+' '+(({wood:'брёвна',boards:'доски',iron:'железо'}[d.material]||d.material))));return b});
 renderWorks61(s,d,cname);
 $('goal').textContent=!s.people.length?'Поселение вымерло':s.survival_active?'Выживание: '+s.survival_goal+' · '+s.demography.explanation+' · '+s.demography.reason:s.damage?'Ремонт ограждения · повреждений '+s.damage+'/4':s.expand||!s.done?'Построить дом':current?current.item:s.fence<16?'Достроить забор · '+s.fence+'/16':!s.gate?'Построить ворота':s.expedition?(s.regions[s.expedition.region].found?'Добывать ресурсы':'Исследовать новые земли'):(s.iron<2?'Развивать добычу железа':s.boards<4?'Пополнить запас досок':'Развивать ремёсла');
 const tech=s.technologies||[], branches=[...new Set(tech.map(x=>x.branch))];
 const tk=JSON.stringify(tech);if(!$('pane-ai').hidden&&tk!==techTreeKey){techTreeKey=tk;
 $('technologies').replaceChildren(el('p','Gemma выбирает одну разработку за раз. Освоено: '+tech.filter(x=>x.status==='done').length+'/'+tech.length,'muted'),...branches.map(branch=>{
    const box=el('div','');box.append(el('h2',branch));
    for(const t of tech.filter(x=>x.branch===branch)){
      const card=el('div','','jobcard'),line=el('div','','line');line.append(el('b',t.item),el('small',({done:'Освоено',working:'Строится',available:'Доступно',locked:'Закрыто',materials:'Нужны материалы',school:'Нужна школа',depleted:'Ресурс исчерпан'})[t.status]||t.status));card.append(line,el('p',t.benefit));
      if(t.status==='done')card.append(el('small','Фактический результат: '+t.usage+' · '+t.unit));
      else card.append(el('small','Цена: '+t.cost+' '+({wood:'брёвен',boards:'досок',iron:'железа'}[t.material])+(t.requires.length?' · Нужны: '+t.requires.join(', '):'')));
      box.append(card);
    }return box
 }));}
 $('architect').replaceChildren(...(s.evaluations||[]).slice(-5).reverse().map(e=>el('p',e.project+' · '+(e.legacy?'Оценка v0.39 (история) · ':'')+e.result+' · бонус урожая +'+e.bonus+' · замеров '+e.samples+(e.observed===null?'':' · урожай за работу '+e.observed),'muted')),...rows,...s.architect_log.slice(0,5).map(x=>el('p',x,'muted')));
 if(!$("pane-world").hidden)draw(s)
}
async function refresh(){
 if(pending)return;pending=true;
 try{const r=await fetch('/state',{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('Нет ответа ('+r.status+')');const raw=await r.text();const next=JSON.parse(raw);
 if(!state||state.turn!==next.turn||state.hour!==next.hour||!state.running||!next.running||next.waiting_clock53)lastProgressAt=Date.now();
 if(raw!==lastStateText||connectionFailures){render(next);lastStateText=raw}
 if(next.running&&Date.now()-lastProgressAt>Math.max(20000,next.adaptive_interval*1500+5000))$('status').textContent='Часы стоят · ход '+next.turn+' · проверяю сервер';
 if(connectionFailures&&/timed out|timeout|failed to fetch/i.test($('err').textContent))$('err').textContent='';connectionFailures=0;if(r.headers.get('X-Nova-Cached')==='1')$('status').textContent='Мир занят · последний снимок '+state.turn}
 catch(e){
  connectionFailures++;$('status').textContent='Связь потеряна · повтор '+connectionFailures+' · ход '+(state?.turn??'—');
  if(connectionFailures>=1&&!healthProbe){healthProbe=true;fetch('/health',{cache:'no-store',signal:AbortSignal.timeout(2500)})
   .then(r=>{if(!r.ok)throw Error('health');return r.json()}).then(h=>{if(connectionFailures)$('status').textContent='Мир отвечает · ход '+h.turn+' · Gemma: '+(h.gemma?.message||'неизвестно')+' · повтор'})
   .catch(()=>{if(connectionFailures)$('status').textContent='NOVA не отвечает · открой Termux · ход '+(state?.turn??'—')}).finally(()=>{healthProbe=false})}
 }
 finally{pending=false}
}
async function act(a,d){
 if(posting)return;posting=true;$('err').textContent='';
 try{
 const r=await fetch('/'+a,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d||{}),signal:AbortSignal.timeout(12000)}),v=await r.text();
 if(!r.ok)throw Error(v);
 if(a==='profile'&&editing===d.id){const unchanged=$('profile').value===d.profile;baseProfile=d.profile.trim();baseStyle=d.style;if(unchanged)$('profile').value=baseProfile;$('saved').textContent=v;updateSaveState()} if(['backup','restore','reset'].includes(a)){$('worldmsg').textContent=v;delete $('agentprofile').dataset.loaded;delete $('archprofile').dataset.loaded;}
 lastStateText='';await refresh()
 }catch(e){$(a==='profile'?'saved':['backup','restore','reset'].includes(a)?'worldmsg':'err').textContent=e.message}
 finally{posting=false}
}
$('quick_speed').onchange=()=>act('speed',{speed:Number($('quick_speed').value)});
$('gemmatoggle').onclick=()=>{if(state)act('gemma',{enabled:!state.gemma.enabled})};
$('save').onclick=()=>act('profile',{id:editing,profile:$('profile').value,style:$('style').value});
for(const a of ['start','stop','step','ask'])$(a).onclick=()=>act(a);
let zoom=1,fitQueued=false,screen61=false,screen61Overview=false,screen61Zoom=1,screen61Center=null,screen61Original=[0,0];
function map61Geometry(w,h,focus,overview,z){
 // One scale for both axes. Cover is for portrait focus, contain remains available.
 const base=focus&&!overview?Math.max(w/600,h/680):Math.min(w/600,h/680);
 const scale=base*z;
 return [Math.max(1,Math.round(600*scale)),Math.max(1,Math.round(680*scale))];
}
function fitMap(anchor=null){
 const wrap=$('mapwrap'),canvas=$('map'),w=wrap.clientWidth,h=wrap.clientHeight;
 if(!w||!h)return;
 const oldW=canvas.offsetWidth,oldH=canvas.offsetHeight;
 const prior=screen61&&!screen61Overview&&oldW&&oldH?
  [(wrap.scrollLeft+w/2)/oldW,(wrap.scrollTop+h/2)/oldH]:null;
 // Ordinary zoom starts from width fit, not contain. On short screens
 // the native viewport scrolls vertically; the art is never stretched.
 let width,height;
 if(screen61)[width,height]=map61Geometry(w,h,true,screen61Overview,screen61Zoom);
 else{
  width=Math.max(1,Math.round(w*zoom));height=Math.max(1,Math.round(width*680/600));
 }
 const changed=canvas.style.width!==width+'px'||canvas.style.height!==height+'px';
 if(canvas.style.width!==width+'px')canvas.style.width=width+'px';
 if(canvas.style.height!==height+'px')canvas.style.height=height+'px';
 if(anchor){
  const r=canvas.getBoundingClientRect();
  wrap.scrollTo(pinch61Scroll(wrap.scrollLeft,r.left,r.width,anchor.u,anchor.x),
                pinch61Scroll(wrap.scrollTop,r.top,r.height,anchor.v,anchor.y));
 }else if(screen61){
  const center=screen61Center||(changed?prior:null);
  if(screen61Overview&&screen61Zoom===1)wrap.scrollTo(0,0);
  else if(center)wrap.scrollTo(Math.max(0,center[0]*width-w/2),Math.max(0,center[1]*height-h/2));
 }
 screen61Center=null;
}
function requestFit(){if(fitQueued)return;fitQueued=true;requestAnimationFrame(()=>{fitQueued=false;fitMap()})}
function setZoom(v){if(screen61){if(screen61Overview)return;screen61Zoom=Math.max(1,Math.min(3,v))}else zoom=Math.max(1,Math.min(3,v));fitMap()}
new ResizeObserver(requestFit).observe($('mapwrap'));
window.addEventListener('resize',requestFit);requestFit();
// Pinching the canvas scrolls its viewport; rendering and hit-test use the
// same world coordinates and the same canvas bounding rectangle throughout.
let mapPinch61=null,mapSilentTap61=0;
function pinch61Point(a,b){
 return {x:(a.clientX+b.clientX)/2,y:(a.clientY+b.clientY)/2,
         distance:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)};
}
function pinch61Scroll(scroll,canvasStart,scaledLength,mapPoint,finger){
 return Math.max(0,scroll+canvasStart+scaledLength*mapPoint-finger);
}
function pinch61Begin(e){
 if(mapPinch61||e.touches.length!==2)return;
 const [a,b]=Array.from(e.touches),point=pinch61Point(a,b);
 const rect=$('map').getBoundingClientRect();
 if(point.distance<8||!rect.width||!rect.height)return;
 const clamp=(v)=>Math.max(0,Math.min(1,v));
 mapPinch61={ids:[a.identifier,b.identifier],distance:point.distance,
            zoom:screen61?screen61Zoom:zoom,focus:screen61,overview:screen61Overview,
            u:clamp((point.x-rect.left)/rect.width),v:clamp((point.y-rect.top)/rect.height)};
 if(e.cancelable)e.preventDefault();
}
function pinch61Move(e){
 if(!mapPinch61){pinch61Begin(e);return}
 const pinch=mapPinch61;
 const [a,b]=pinch.ids.map(id=>Array.from(e.touches).find(t=>t.identifier===id));
 if(!a||!b)return;
 if(e.cancelable)e.preventDefault();
 if(pinch.focus!==screen61||pinch.overview!==screen61Overview){mapPinch61=null;return}
 const p=pinch61Point(a,b);
 const next=Math.max(1,Math.min(3,pinch.zoom*p.distance/pinch.distance));
 if(screen61)screen61Zoom=next;else zoom=next;
 fitMap({x:p.x,y:p.y,u:pinch.u,v:pinch.v});
 mapSilentTap61=performance.now()+350;
}
function pinch61End(e){
 if(!mapPinch61)return;
 if(e.cancelable)e.preventDefault();
 mapSilentTap61=performance.now()+350;
 if(e.type==='touchcancel'||mapPinch61.ids.some(id=>!Array.from(e.touches).some(t=>t.identifier===id)))mapPinch61=null;
}
const pinchWrap61=$('mapwrap');
pinchWrap61.addEventListener('touchstart',pinch61Begin,{passive:false});
pinchWrap61.addEventListener('touchmove',pinch61Move,{passive:false});
pinchWrap61.addEventListener('touchend',pinch61End,{passive:false});
pinchWrap61.addEventListener('touchcancel',pinch61End,{passive:false});

$('map').onclick=e=>{if(!state||performance.now()<mapSilentTap61)return;const r=$('map').getBoundingClientRect(),x=(e.clientX-r.left)*600/r.width,y=(e.clientY-r.top)*680/r.height;let q=mapPeople.reduce((a,b)=>Math.hypot(b.x-x,b.y-7-y)<Math.hypot(a.x-x,a.y-7-y)?b:a,{x:1e6,y:1e6});if(Math.hypot(q.x-x,q.y-7-y)<18&&q.p){editById(q.p.id);return}let h=homeSlots.findIndex(([a,b],i)=>i<state.houses&&Math.abs(a-x)<43&&y>b-75&&y<b+20);if(h>=0){let pp=state.people.filter(p=>p.home===h);$('housetitle').textContent='Дом '+(h+1)+' · '+pp.length+'/'+(state.house_levels[h]===2?6:4)+' · '+state.house_levels[h]+' эт.';$('housepeople').replaceChildren(...pp.map(p=>el('p',p.name+' · '+p.age+' лет · '+(p.caregiver?'Присмотр за детьми':p.action))));$('houseinfo').showModal()}};
function renderScreen61(s){
 if(!screen61)return;
 const stamp=String(Math.floor(s.hour)).padStart(2,'0')+':'+String(Math.floor(s.hour%1*60)).padStart(2,'0');
 const active=s.active&&s.people[s.active.i];
 $('screen61-time').textContent=stamp+(s.waiting_clock53?' · план':s.running?'':' · пауза');
 $('screen61-world').textContent='Жителей '+s.people.length+' · '+(!s.done||s.expand?'стройка '+s.progress+'/12':'домов '+s.houses)+(active?' · '+active.name+': '+s.active.label:'');
 $('screen61-pause').textContent=s.running?'Пауза':'Пуск';
 $('screen61-pause').disabled=s.busy&&!s.running;
 if(document.activeElement!==$('screen61-speed'))$('screen61-speed').value=String(s.auto51?0:s.speed);
}
function screen61Switch(overview){
 mapPinch61=null;
 screen61Overview=overview;screen61Zoom=1;screen61Center=[.53,.40];
 $('mapwrap').classList.toggle('screen61-overview',overview);
 $('resetzoom').textContent=overview?'К поселению':'Вся карта';
 $('plus').disabled=$('minus').disabled=overview;
 requestFit();
}
function focusLabel(){
 const pane=$('pane-world'),focus=document.fullscreenElement===pane||pane.classList.contains('map-focus');
 const wrap=$('mapwrap');
 if(focus!==screen61){
  mapPinch61=null;
  if(focus){screen61Original=[wrap.scrollLeft,wrap.scrollTop];screen61=true;screen61Switch(false)}
  else{
   screen61=false;screen61Overview=false;screen61Center=null;wrap.classList.remove('screen61-overview');
   $('resetzoom').textContent='Сброс вида';$('plus').disabled=$('minus').disabled=false;
   requestAnimationFrame(()=>{fitMap();wrap.scrollTo(...screen61Original)});
  }
 }
 $('full').textContent=focus?'Выйти':'Экран';
 if(state)renderScreen61(state);
 requestFit();
}
document.addEventListener('fullscreenchange',focusLabel);
document.addEventListener('keydown',e=>{
 const pane=$('pane-world');
 if(e.key==='Escape'&&pane.classList.contains('map-focus')&&!document.querySelector('dialog[open]')){
  pane.classList.remove('map-focus');focusLabel();
 }
});
$('full').onclick=async()=>{
 const pane=$('pane-world');
 if(pane.classList.contains('map-focus')){pane.classList.remove('map-focus');focusLabel();return}
 if(document.fullscreenElement===pane){await document.exitFullscreen();focusLabel();return}
 try{await pane.requestFullscreen()}catch(e){pane.classList.add('map-focus')}
 focusLabel()
};
$('screen61-pause').onclick=()=>{if(state)act(state.running?'stop':'start')};
$('screen61-speed').innerHTML=$('quick_speed').innerHTML;
$('screen61-speed').onchange=()=>act('speed',{speed:Number($('screen61-speed').value)});
$('plus').onclick=()=>setZoom((screen61?screen61Zoom:zoom)+.5);
$('minus').onclick=()=>setZoom((screen61?screen61Zoom:zoom)-.5);
$('resetzoom').onclick=()=>{if(screen61)screen61Switch(!screen61Overview);else{setZoom(1);$('mapwrap').scrollTo(0,0)}};
for(const b of document.querySelectorAll('[data-tab]'))b.onclick=()=>{for(const p of document.querySelectorAll('.pane'))p.hidden=p.id!=='pane-'+b.dataset.tab;for(const t of document.querySelectorAll('[data-tab]'))t.setAttribute('aria-selected',String(t===b));$('pane-'+b.dataset.tab).scrollTop=0;if(b.dataset.tab==='mind'&&state)renderMind(state);if(b.dataset.tab==='people'&&state)profiles(state);requestFit()};
$('openStores61').onclick=()=>{
 document.querySelector('[data-tab="work"]').click();
 const stock=$('allStores61');stock.open=true;
 const summary=stock.querySelector('summary');summary.focus({preventScroll:true});
 requestAnimationFrame(()=>stock.scrollIntoView({block:'start'}));
};
$('birth_rate').onchange=()=>act('birth_rate',{speed:Number($('birth_rate').value)});$('agent').onchange=()=>{$('agentprofile').value=state.council_profiles[$('agent').value];$('agentlast').textContent=state.council_notes[$('agent').value]||'Решений пока нет'};$('agentsave').onclick=()=>act('agent',{agent:$('agent').value,profile:$('agentprofile').value});$('age_speed').onchange=()=>act('age_speed',{speed:Number($('age_speed').value)});$('filter').onchange=()=>{if(state)renderJournal61(state)};
$('archsave').onclick=()=>act('strategy',{profile:$('archprofile').value});
async function poll(){if(!document.hidden)await refresh();setTimeout(poll,connectionFailures?Math.min(5000,750*2**Math.min(connectionFailures,3)):state?.busy?(state.speed<=2?450:700):1000)}
// Original, entirely on-device sound synthesis. No audio downloads or model calls.
const audioCfg={on:pref('audio','yes')==='yes',voice:pref('voice','yes')==='yes',music:pref('music','no')==='yes',volume:Math.max(0,Math.min(1,Number(pref('volume','.55'))||0))};
let audioCtx=null,mainGain=null,windGain=null,waterGain=null,rainGain=null,ambienceTimer=null,audioState=null,audioTurn=null,seenLines=[],nextBird=0,nextMusic=0,activeSoundKey='',lastSpeechAt=0,voiceTimer=0,speechQueue=[];
function russianVoice(){
 if(!window.speechSynthesis)return null;
 return speechSynthesis.getVoices().find(v=>/^ru([-_]|$)/i.test(v.lang)&&v.localService)||null
}
function updateSoundUI(){
 $('soundquick').textContent=!audioCfg.on?'Звук выкл':audioCtx?.state==='running'?'Звук вкл':'🔊 Звук';
 $('soundquick').setAttribute('aria-pressed',String(audioCfg.on&&audioCtx?.state==='running'));
 $('soundenabled').checked=audioCfg.on;$('voiceenabled').checked=audioCfg.voice;$('musicenabled').checked=audioCfg.music;
 if(document.activeElement!==$('soundvolume'))$('soundvolume').value=Math.round(audioCfg.volume*100);
 const v=russianVoice();$('voicestatus').textContent=!audioCfg.voice?'Озвучка отключена':v?'Локальный русский голос: '+v.name:'Локальный русский голос не найден. Загрузите русский голос в настройках синтеза речи Android.';
}
function unlockAudio(){
 if(!audioCfg.on)return;
 const C=window.AudioContext||window.webkitAudioContext;if(!C){$('voicestatus').textContent='В браузере нет Web Audio';return}
 try{
  if(!audioCtx){
   audioCtx=new C();mainGain=audioCtx.createGain();mainGain.gain.value=audioCfg.volume*.42;mainGain.connect(audioCtx.destination);
   const n=audioCtx.sampleRate*3,buffer=audioCtx.createBuffer(1,n,audioCtx.sampleRate),data=buffer.getChannelData(0);let a=0;
   const r=rng(8539);
   for(let i=0;i<n;i++){a=a*.975+(r()*2-1)*.025;data[i]=a*.9+(r()*2-1)*.18}
   const makeBed=(frequency,type,amount)=>{
    const src=audioCtx.createBufferSource(),filter=audioCtx.createBiquadFilter(),gain=audioCtx.createGain();
    src.buffer=buffer;src.loop=true;filter.type=type;filter.frequency.value=frequency;gain.gain.value=amount;
    src.connect(filter);filter.connect(gain);gain.connect(mainGain);src.start();return gain
   };
   windGain=makeBed(430,'lowpass',.48);waterGain=makeBed(1050,'highpass',0);rainGain=makeBed(1800,'bandpass',0);
  }
  audioCtx.resume().then(()=>{updateSoundUI();if(audioState)updateAmbience(audioState)}).catch(()=>{});
  if(!ambienceTimer)ambienceTimer=setInterval(ambienceTick,550);
 }catch(e){$('voicestatus').textContent='Звук недоступен: '+e.message}
}
function setSound(on){
 audioCfg.on=on;putPref('audio',on?'yes':'no');
 if(on){unlockAudio();if(audioCtx&&mainGain)mainGain.gain.setTargetAtTime(audioCfg.volume*.42,audioCtx.currentTime,.06)}
 else{if(audioCtx){audioCtx.suspend().catch(()=>{})}if(window.speechSynthesis)speechSynthesis.cancel();speechQueue=[];clearTimeout(voiceTimer);voiceTimer=0}
 updateSoundUI()
}
function audioReady(){return audioCfg.on&&audioCtx?.state==='running'&&!document.hidden}
function tone(freq,end,dur,amp=.08,type='sine',delay=0){
 if(!audioReady())return;
 let t=audioCtx.currentTime+delay,osc=audioCtx.createOscillator(),a=audioCtx.createGain();
 osc.type=type;osc.frequency.setValueAtTime(freq,t);osc.frequency.exponentialRampToValueAtTime(Math.max(20,end),t+dur);
 a.gain.setValueAtTime(.0001,t);a.gain.exponentialRampToValueAtTime(Math.max(.0002,amp),t+Math.min(.025,dur*.3));a.gain.exponentialRampToValueAtTime(.0001,t+dur);
 osc.connect(a);a.connect(mainGain);osc.start(t);osc.stop(t+dur+.02)
}
function hit(freq,dur,amp=.1,delay=0,type='bandpass'){
 if(!audioReady())return;
 const t=audioCtx.currentTime+delay,buf=audioCtx.createBuffer(1,Math.ceil(dur*audioCtx.sampleRate),audioCtx.sampleRate),data=buf.getChannelData(0);
 for(let i=0;i<data.length;i++)data[i]=(Math.random()*2-1)*Math.pow(1-i/data.length,1.7);
 const src=audioCtx.createBufferSource(),filter=audioCtx.createBiquadFilter(),gain=audioCtx.createGain();
 src.buffer=buf;filter.type=type;filter.frequency.value=freq;filter.Q.value=1.1;gain.gain.value=amp;src.connect(filter);filter.connect(gain);gain.connect(mainGain);src.start(t)
}
function effect(kind){
 if(!audioReady())return;
 switch(kind){
  case 'cut':hit(660,.12,.28);tone(135,55,.12,.18,'triangle');hit(1100,.08,.12,.2);break;
  case 'saw':for(let j=0;j<3;j++)hit(1250+j*200,.19,.13,j*.24);break;
  case 'build':hit(1900,.08,.19);tone(220,115,.08,.13,'triangle');hit(1600,.085,.2,.24);tone(184,100,.07,.11,'triangle',.24);break;
  case 'farm':hit(2400,.15,.065);hit(1800,.18,.07,.16);break;
  case 'step':hit(220,.085,.07);hit(490,.035,.035,.12);break;
  case 'fire':hit(2200,.10,.09);tone(115,85,.2,.04,'sine');break;
  case 'birth':tone(392,392,.35,.09,'sine');tone(523,523,.4,.07,'sine',.14);tone(659,659,.5,.05,'sine',.28);break;
  case 'discovery':tone(440,440,.23,.06,'triangle');tone(587,587,.3,.07,'triangle',.16);tone(784,784,.45,.07,'sine',.32);break;
  case 'danger':tone(90,74,.5,.12,'triangle');tone(118,90,.3,.08,'sine',.3);break;
  case 'death':tone(196,164,.7,.06,'sine');break;
  case 'click':tone(650,440,.08,.035,'sine');break;
  default:break;
 }
}
function updateAmbience(s){
 if(!audioReady())return;
 let night=s.night,river=s.regions.river?.found;
 windGain?.gain.setTargetAtTime(night?.28:.48,audioCtx.currentTime,.6);
 waterGain?.gain.setTargetAtTime(river?.58:.0,audioCtx.currentTime,.6);
 rainGain?.gain.setTargetAtTime(isRain(s)?.34:0,audioCtx.currentTime,.6);
}
function ambienceTick(){
 if(!audioReady()||!audioState)return;
 let now=Date.now(),night=audioState.night;
 if(audioState.running&&now>=nextBird){nextBird=now+(night?2800:1700)+Math.random()*4200;
  if(night){tone(2500,2900,.07,.016,'sine');tone(2500,2840,.07,.012,'sine',.13)}
  else{let base=1400+Math.random()*700;tone(base,base*1.32,.11,.028,'sine');tone(base*1.3,base*.9,.13,.022,'sine',.16);if(Math.random()>.65)tone(base*.8,base*1.25,.08,.017,'sine',.35)}
 }
 if(audioState.running&&audioState.fire>audioState.clock_hours&&Math.random()<.3)hit(2300,.07,.035);
 if(audioCfg.music&&now>=nextMusic){nextMusic=now+4200+Math.random()*2300;const notes=night?[146.83,174.61,220,293.66]:[196,261.63,293.66,329.63];let root=notes[Math.floor(Math.random()*notes.length)];
  tone(root,root,1.8,.035,'sine');tone(root*1.5,root*1.5,1.35,.025,'sine',.28);tone(root*2,root*2,.7,.013,'triangle',.6)}
}
function flushSpeech(){
 voiceTimer=0;
 if(!audioCfg.on||!audioCfg.voice||document.hidden){speechQueue=[];return}
 const voice=russianVoice();if(!voice){speechQueue=[];return}
 if(!speechQueue.length)return;
 if(speechSynthesis.speaking||Date.now()-lastSpeechAt<2400){voiceTimer=setTimeout(flushSpeech,500);return}
 let line=speechQueue.shift();let u=new SpeechSynthesisUtterance(line);
 u.voice=voice;u.lang='ru-RU';u.rate=.91;u.pitch=1.0;u.volume=audioCfg.volume===0?0:Math.min(1,audioCfg.volume+.25);
 lastSpeechAt=Date.now();u.onend=()=>{if(!voiceTimer)voiceTimer=setTimeout(flushSpeech,400)};u.onerror=()=>{if(!voiceTimer)voiceTimer=setTimeout(flushSpeech,500)};
 speechSynthesis.speak(u);if(speechQueue.length&&!voiceTimer)voiceTimer=setTimeout(flushSpeech,3000)
}
function say(line,force=false){
 if(!audioCfg.on||(!audioCfg.voice&&!force)||!line||!russianVoice()||document.hidden)return;
 if(force){speechSynthesis.cancel();lastSpeechAt=0;speechQueue=[]}
 if(!speechQueue.includes(line)){speechQueue.push(line);speechQueue=speechQueue.slice(-4)}
 if(!voiceTimer)flushSpeech()
}
function classifyEvent(line){
 let t=String(line);
 if(/Родил(?:ся|ась) /i.test(t)){const match=t.match(/Родил(?:ся|ась) ([^·]+)/i);return ['birth','В поселении родился ребёнок. '+(match?match[1].trim():'')]}
 if(/Дом готов/i.test(t))return ['discovery','В поселении построен новый дом.'];
 if(/\bНет\b/.test(t))return null;
 if(/ умер(?:ла)?(?:[ .·]|$)/i.test(t))return ['death',t.replace(/^\d+ · [^·]+ · /,'')+'.'];
 if(/создали семью/i.test(t))return ['birth',t+'.'];
 if(/вырос(?:ла)? и выбрал(?:а)? профессию/i.test(t))return ['discovery',t+'.'];
 if(/^(Выборы|Переселенец|Улучшение) · /i.test(t))return ['discovery',t.slice(0,140)];
 if(/^Открытие · /i.test(t)){let name=t.split(' · ')[1];return ['discovery','Новое открытие. '+name+'.']}
 if(/Ночь: волков замечено [1-9]/i.test(t))return ['danger','У поселения замечены волки.'];
 if(/Волки проникли/i.test(t))return ['danger','Волки добрались до запасов еды.'];
 if(/Волки повредили/i.test(t))return ['danger','Повреждено ограждение.'];
 if(/Управляющий · Утверждено:/i.test(t))return ['discovery',('Совет утвердил план. '+t.split('Утверждено:')[1]).slice(0,140)];
 return null
}
function updateAudio(s){
 const initial=audioTurn===null;audioState=s;
 if(!initial&&s.turn<audioTurn){seenLines=[];speechQueue=[];activeSoundKey=''}
 if(!initial&&s.turn!==audioTurn){
  let lines=s.log||[],at=seenLines.length?lines.indexOf(seenLines[0]):-1;
  let news=at<0?lines.slice(0,Math.min(5,Math.max(1,s.turn-audioTurn))):lines.slice(0,at);
  const unique=new Set();
  for(const line of news.slice(0,18).reverse()){
   const evt=classifyEvent(line);if(evt&&!unique.has(evt[1])){unique.add(evt[1]);effect(evt[0]);say(evt[1]);continue}
   if(!audioReady()||s.speed>=5)continue;
   if(/рубить|сруб|рубка/i.test(line))effect('cut');else if(/пилен|распил|пилить/i.test(line))effect('saw');else if(/строить|строительств|ограждение|ремонт/i.test(line))effect('build');else if(/урожай|собирать еду|добыть еду/i.test(line))effect('farm');
  }
 }
 const key=s.active?s.turn+':'+s.active.i+':'+s.active.act:'';
 if(!initial&&s.speed<=2&&key&&key!==activeSoundKey){
  const a=s.active.act;if(['cut','saw','build','farm'].includes(a))effect(a);
  else if(a==='fire')effect('fire');else if(['deliver','supply','take','exp_search','exp_return'].includes(a))effect('step')
 }
 activeSoundKey=key;audioTurn=s.turn;seenLines=(s.log||[]).slice(0,30);updateAmbience(s);
}
$('soundquick').onclick=()=>{if(!audioCfg.on||audioCtx?.state!=='running')setSound(true);else setSound(false)};
$('soundenabled').onchange=e=>setSound(e.target.checked);
$('voiceenabled').onchange=e=>{audioCfg.voice=e.target.checked;putPref('voice',audioCfg.voice?'yes':'no');if(!audioCfg.voice&&window.speechSynthesis){speechSynthesis.cancel();speechQueue=[]}updateSoundUI()};
$('musicenabled').onchange=e=>{audioCfg.music=e.target.checked;putPref('music',audioCfg.music?'yes':'no');if(audioCfg.music&&audioCfg.on)unlockAudio()};
$('soundvolume').oninput=e=>{audioCfg.volume=Number(e.target.value)/100;putPref('volume',String(audioCfg.volume));if(audioCtx&&mainGain)mainGain.gain.setTargetAtTime(audioCfg.volume*.42,audioCtx.currentTime,.08)};
$('voicetest').onclick=()=>{setSound(true);audioCfg.voice=true;putPref('voice','yes');updateSoundUI();if(russianVoice())say('Нова. Живой мир. Поселение готово к работе.',true);else effect('discovery')};
$('quality').value=visualMode;$('quality').onchange=e=>{configureVisualMode(e.target.value);if(state)draw(state);requestFit()};
$('showlabels').checked=labelsEnabled;$('showlabels').onchange=e=>{labelsEnabled=e.target.checked;putPref('labels',labelsEnabled?'yes':'no');if(state)draw(state)};
if(window.speechSynthesis)speechSynthesis.addEventListener('voiceschanged',updateSoundUI);
document.addEventListener('visibilitychange',()=>{if(document.hidden){if(audioCtx)audioCtx.suspend().catch(()=>{});if(window.speechSynthesis)speechSynthesis.cancel();speechQueue=[];clearTimeout(voiceTimer);voiceTimer=0}else if(audioCfg.on&&audioCtx){audioCtx.resume().catch(()=>{});updateSoundUI()}});
updateSoundUI();

$('start').addEventListener('click',()=>{if(audioCfg.on)unlockAudio()});
let lastPaint=0;function animate(t){requestAnimationFrame(animate);if(t-lastPaint>(state?.running?Math.max(quality.ms,state.speed>=5?125:0):350)&&state&&!document.hidden&&!$('pane-world').hidden){animTime=t;try{draw(state)}catch(e){console.warn(e);if(visualMode!=="eco")recoverMap()}lastPaint=t}}requestAnimationFrame(animate);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});poll()
</script></body></html>
"""


state_cache=None
state_cache_at=0.0

class NovaHTTPServer(ThreadingHTTPServer):
    request_queue_size=32
    daemon_threads=True

lab54='Тест пока не запускался'
testing54=False

def require60(condition,message):
    if not condition: raise RuntimeError(message)

def inspect60():
    ids=[p['id'] for p in s['people']]
    require60(len(set(ids))==len(ids),'Повтор ID')
    for table in ({k:s[k] for k in BASE58.values()},s['stock58'],s['wild58']):
        for k,v in table.items(): require60(v>=0,'Минус на складе · '+str(k))
    require60(sum(qty58(k) for k in FOODS58)<=s['food'],'Двойной учёт еды')
    for p in s['people']:
        require60(p['carry']>=0 and 0<=p['energy']<=100 and 0<p['health']<=100,'Состояние · '+p['name'])
        require60(not p['carry'] or bool(pack58(p)['title']),'Груз без названия')
    require60(not error,error)

def suite60(long=False):
    global s,error,testing54
    testing54=True  # This isolated worker must never submit a live plan.
    saved=copy.deepcopy(s)
    def reset(seed=60):
        global s,error
        random.seed(seed);error=''
        s=load(reset=True);assign_homes()
    def run(hours):
        start=s['turn']
        for _ in range(hours):
            advance_clock(1,rate=1,work=True)
            inspect60()
        require60(s['turn']>start,'Нет ходов')
        return s['turn']-start
    print('NOVA 0.62 · проверка движка без модели',flush=True)
    reset()
    s=copy.deepcopy(saved)
    start=s['turn']
    if s['people']:
        moves=run(24)
        save()
        before=copy.deepcopy(s)
        s=load()
        for k in ('turn','day','clock_hours','food','wood','boards','births'):
            require60(before[k]==s[k],'После загрузки изменилось поле '+k)
        require60([(p['id'],p['carry'],p['age']) for p in before['people']]==[(p['id'],p['carry'],p['age']) for p in s['people']],'Состав поселения изменился')
        print('✓ Копия поселения · сутки ·',moves,'ходов · сохранение и загрузка')
    else: print('Пропуск · в копии нет жителей')
    reset()
    s.update(food=0,wood=0,boards=0,houses=0,done=False)
    run(72)
    require60(s['production']['delivered']>0 and s['food']>0,'Не вышли из голода')
    print('✓ Пустые склады · через 3 дня еды',s['food'])
    reset()
    p=s['people'][0]
    s.update(trees=10,wood=0,boards=0)
    apply(p,'cut','Рубка')
    cargo=pack58(p)
    require60(0<cargo['mass']<=cargo['limit'] and not s['wood'] and s['trees']==9,'Вес или рубка')
    apply(p,'deliver','Доставка')
    require60(s['wood']==cargo['units'] and not p['carry'],'Потеря груза')
    s['wood']=2
    apply(s['people'][1],'saw','Распил')
    require60(s['wood']==0 and s['boards']>=4,'Расход брёвен')
    print('✓ Рубка, вес, доставка, распил')
    reset()
    s.update(done=True,houses=1,house_levels=[1],food=80,birth_rate=0)
    mother=next(p for p in s['people'] if p['sex']=='f')
    father=next(p for p in s['people'] if p['sex']=='m')
    mother['pregnancy52']=dict(due=1,father=father['id'],name=father['name'])
    elder=s['people'][-1]
    elder.update(age=94,age_days=363)
    lifecycle()
    child=s['people'][-1]
    require60(s['births']==1 and child['parents']==[mother['id'],father['id']] and elder not in s['people'],'Смена поколений')
    require60(child['name'] in NAMES57[child['sex']],'Имя ребёнка')
    child.update(age=6,age_days=363)
    lifecycle()
    require60(child.get('dream') and child['age']==7,'Нет мечты')
    child.update(age=15,age_days=363)
    lifecycle()
    require60(child['role']==child['dream'],'Профессия не совпадает с мечтой')
    print('✓ Рождение, мечта, взросление, старость и смерть')
    reset()
    s.update(food=5000,birth_rate=0)
    for i in range(3640):
        for p in s['people']: p.update(health=100,hunger=0)
        lifecycle()
    require60(s['world_year']==10 and s['age_clock']==0,'Ошибка календаря')
    print('✓ 10 лет календаря · 3640 смен суток без рабочих ходов')
    reset()
    s.update(food=900,houses=4,house_levels=[2]*4,done=True,next_id=100)
    for i in range(4,100):
        q=copy.deepcopy(s['people'][i%4])
        q.update(id=i,name='Тест '+str(i),partner=None)
        s['people'].append(q)
    assign_homes()
    require60(run(3)==100,'Пропущены ходы при нагрузке')
    json.dumps(view(),ensure_ascii=False)
    print('✓ Нагрузка · 100 жителей · один цикл действий и сборка экрана')
    reset()
    reply=dict(finish_reason='length',message=dict(content='Жильё | ааааааа'))
    require60(validated_strategy591(reply,[['Жильё']]).startswith('Жильё |'),'Потерян план')
    try: validated_strategy591(reply,[['Защита']])
    except ValueError: pass
    else: raise RuntimeError('Принята невозможная цель')
    print('✓ Обрезанное пояснение и недопустимая цель')
    if long:
        reset(2)
        def mock(payload):
            fields=re.findall(r'\((".*?")\)',payload['grammar'])
            vals=[json.loads(f.split(' | ')[0]) for f in fields]
            return dict(choices=[dict(message=dict(content=' | '.join(vals+['Работай.'])))])
        for day in range(500):
            job,data=make_request()
            accept_plan(job,plan501(job,data,mock))
            run(24)
            if day%20==0: print('День',day+1,'· ход',s['turn'],flush=True)
            if s['turn']>=10000:break
        require60(s['turn']>=10000 and s['houses'] and s['people'],'Длинная симуляция')
        print('✓ Сценарные ответы ·',s['turn'],'ходов · домов',s['houses'],'· жителей',len(s['people']))
    print('Проверки пройдены. Основной мир не менялся.')


def sandbox54():
    global s,gemma_health
    random.seed(54)
    if '--copy60' not in sys.argv:s=load(reset=True)
    if not s['people']:print('В поселении нет жителей');return
    print('День',s['day']+1,'· ход',s['turn'])
    s['gemma_enabled']=True
    assign_homes()
    gemma_health=check_gemma()
    if gemma_health[0]!='ready':
        print('Сервер 8090 · '+gemma_health[1]);return
    print('Сервер 8090 отвечает. Жителей в копии ·',len(s['people']))
    job,data=make_request();transport=GemmaTransport(260);calls=[]
    def ask(payload):
        print('Запрос ·',job['stage'],flush=True)
        transport.started=time.monotonic()
        if transport.started>=transport.deadline: raise TimeoutError('Истекло время плана')
        parsed=transport.request(payload)
        calls.append(parsed.get('model','неизвестна').split('/')[-1])
        print(job['stage'],calls[-1],round(time.monotonic()-transport.started,1),'с')
        return parsed
    try:
        job['stage']='Короткий ответ без грамматики'
        transport.deadline=time.monotonic()+35
        ping=ask(dict(messages=[dict(role='user',content='Напиши одно слово: готова')],temperature=0,max_tokens=12,stream=False,chat_template_kwargs={'enable_thinking':False}))
        print('Получен ответ ·',ping['choices'][0]['message']['content'][:60])
        job['stage']='Выбор стратегии'
        transport.deadline=time.monotonic()+260
        base60=s['body57'],s['assigned56'],s['turn']
        raw=plan501(job,data,ask)
        accept_plan(job,raw)
        print('План принят ·',s['director']['focus'],s['director']['reason'])
        print('Исполнение ·',job.get('check51','Общий план'),display59())
        print('Наставление ·',s['director'].get('guide',job.get('miss57','—')))
        # One model round only, no further requests during simulated execution.
        gemma_health=('offline','Тест исполнения',0)
        s['next_plan']=s['clock_hours']+48
        for _ in range(24):
            advance_clock(1,rate=1,work=True)
            if error: raise RuntimeError(error)
        events=[json.loads(l) for l in AUDIT.read_text().splitlines()]
        decisions=[e for e in events if e['request'].get('event')=='executed' and e['response'].get('source') not in ('Правила',None)]
        print('Действий по плану',s['body57']-base60[0],'· лично Gemma',s['assigned56']-base60[1],'· всего ходов',s['turn']-base60[2])
        print('Временные замены',sum(e['response']['source']=='Подмена по плану' for e in decisions),'· простои',s['director']['idle'])
        for q in s['people']:
            print(q['name'],'·',q['role'],'·',q.get('order','—'),'· действий по плану',q.get('hits',0))
        for e in decisions[:12]: print(e['request']['name'],'·',e['response']['source'],'→',e['response']['result'])
        print('Тест завершён. Основное сохранение не менялось.')
    except Exception as exc:
        print('Сбой ·',job['stage'],type(exc).__name__,str(exc)[:250])

def launch_lab54(mode='lab54'):
    snapshot=json.dumps(s,ensure_ascii=False) if mode!='lab54' else None
    global testing54,lab54
    previous=brain_task if mode!='suite60' else None
    if previous and previous.is_alive() and brain_transport: brain_transport.cancel()
    testing54=True;lab54='Освобождаю канал Gemma…'
    def run():
        global testing54,lab54
        try:
            if previous and previous.is_alive():
                previous.join(6)
                if previous.is_alive():
                    lab54='Запрос ещё не завершился. Повтори тест через несколько секунд.';return
            lab54='Проверяю движок…' if mode=='suite60' else 'Проверяю сервер 8090…'
            with tempfile.TemporaryDirectory() as tmp:
                if snapshot: (Path(tmp)/P.name).write_text(snapshot,encoding='utf-8')
                args=['--suite60'] if mode=='suite60' else ['--sandbox']+(['--copy60'] if mode=='copy60' else [])
                trace=Path(tmp)/'trace'
                with trace.open('wb') as out:
                    with subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve()),*args],env=dict(os.environ,HOME=tmp),stdout=out,stderr=subprocess.STDOUT) as proc:
                        start=time.monotonic()
                        while proc.poll() is None:
                            elapsed=time.monotonic()-start
                            lab54=trace.read_text(errors='replace')+f'\nВыполняется · {int(elapsed)} с'
                            if elapsed>305:
                                proc.kill();proc.wait();lab54+='\nТест остановлен по лимиту времени.';return
                            time.sleep(.25)
                        lab54=trace.read_text(errors='replace').strip() or 'Нет ответа'
                if 'Тест завершён.' in lab54:
                    with lock: received56()
                audit_exchange(dict(event='sandbox56'),dict(report=lab54),time.monotonic()-start,None)
        except Exception as exc: lab54='Ошибка теста · '+str(exc)[:250]
        finally: testing54=False
    threading.Thread(target=run,daemon=True).start()

class H(BaseHTTPRequestHandler):
    timeout=5
    def log_message(self, *a):
        pass

    def send(self, b, t, status=200, cached=False):
        try:
            self.send_response(status)
            self.send_header("Content-Type", t)
            self.send_header("Cache-Control", "no-store")
            if cached: self.send_header("X-Nova-Cached", "1")
            if status != 204:
                self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            if b:
                self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError):
            # A browser can leave before reading a reply. That does not undo the turn.
            return

    def do_GET(self):
        global state_cache,state_cache_at
        path=self.path.partition('?')[0]
        if path=="/health":
            # Deliberately independent of the game lock and Gemma.
            b=json.dumps(dict(status='ok',version='0.62',clock_hours=s.get('clock_hours',0),turn=s.get('turn',0),running=running,busy=busy,
                since_turn=round(time.monotonic()-last_turn_at,1),busy_seconds=round(time.monotonic()-started,1) if busy else 0,
                error=error,gemma=gemma_info(),plans56=s.get('plans56'),assigned56=s.get('assigned56'),diagnostic=s.get('director_diag'),pid=os.getpid(),uptime=round(time.monotonic()-process_started,1)),ensure_ascii=False).encode()
            return self.send(b,"application/json; charset=utf-8")
        if path=='/test':
            return self.send(lab54.encode(),'text/plain; charset=utf-8')
        if path=='/mind':
            with lock: text='\n'.join(journal_lines51())
            return self.send(text.encode(),'text/plain; charset=utf-8')
        if path=='/report':
            with lock:
                plan=s.get('director')
                stats=s['counts49']
                lines=['NOVA 0.62 · День '+str(s['day']+1),s['director_diag'],status53(),'Исходный мир · '+s['origin53'],f"Прямые поручения за всё время {stats['assigned']} из {stats['work']} · Быт и ожидание {stats['life']}",'','Цели на неделю, месяц и год',*progress49(),'','Технологии',project_info(),'']
                lines+=['','План Нова',display59(),'Семьи и дети',*families59(),'Обратная связь',*[q['name']+' · '+q.get('feedback59','—') for q in s['people']]]
                lines+=['',brief58(),*db58()]
                lines+=['','Жители · состояние и последнее действие']
                for q in s['people']:
                    former=' (раньше '+q['previous57']+')' if q.get('previous57') else ''
                    lines.append(f"{q['name']}{former} · {q['sex'].translate(str.maketrans('mf','МЖ'))} · {q['age']} лет · {q['role']} · здоровье {q['health']} · силы {q['energy']} · голод {q['hunger']} · {q['action']} · {q.get('last_reason','—')}")
                lines.extend([sites_text50(),f"Запасы и цель · еда {s['food']}/{reserve50()['food']} · брёвна {s['wood']}/{reserve50()['wood']} · доски {s['boards']}/{reserve50()['boards']}", 'Нехватка специалистов · '+(', '.join(shortages50()) or 'нет'),'Простой · '+(', '.join(idle50()) or 'нет')])
                if plan:
                    lines.extend(['Наставление · '+plan.get('guide','—'),outcome(plan),'Первоначальная цель Gemma · '+plan['proposed'],plan['reason'],plan['project'],plan['arrival'],'Проверка правил',*plan['fixes'],'Поручения'])
                    lines.extend(q['name']+' · '+(order(q) or 'правила')+' · '+q.get('outcome','') for q in s['people'])
                lines.extend(['',*journal_lines51()[:7]])
                lines.extend(['','Дневник правителя',*s['diary49'],'','История планов',*s['reviews']])
            return self.send(('\n'.join(lines)).encode(),'text/plain; charset=utf-8')
        if path=="/ai-audit":
            with audit_lock:
                b=AUDIT.read_bytes() if AUDIT.exists() else b''
            return self.send(b,"text/plain; charset=utf-8")
        if path=="/state":
            if state_cache is not None and time.monotonic()-state_cache_at<.30:
                return self.send(state_cache,"application/json; charset=utf-8")
            if lock.acquire(timeout=.15):
                try:
                    state_cache=json.dumps(view(),ensure_ascii=False).encode()
                    state_cache_at=time.monotonic()
                    b=state_cache
                except Exception as exc:
                    return self.send(str(exc).encode(),"text/plain; charset=utf-8",500)
                finally:
                    lock.release()
                return self.send(b,"application/json; charset=utf-8")
            if state_cache is not None:
                return self.send(state_cache,"application/json; charset=utf-8",cached=True)
            return self.send('Состояние ещё загружается'.encode(),"text/plain; charset=utf-8",503)
        return self.send(HTML.encode(),"text/html; charset=utf-8")

    def do_POST(self):
        global running, error, busy, clock_ref, council_pending, brain_retry_at, state_cache_at, last_turn_at, migration_pending
        state_cache_at=0
        typ = "text/plain; charset=utf-8"
        if self.headers.get("Origin") not in (
            None,
            "http://127.0.0.1:8160",
            "http://localhost:8160",
        ):
            return self.send(b"Local only", typ, 403)
        try:
            if self.path in ('/lab54','/suite60','/copy60'):
                with lock:
                    if running: return self.send('Сначала нажми «Пауза»'.encode(),typ,409)
                    if testing54: return self.send('Тест уже идёт'.encode(),typ,409)
                    if self.path!='/suite60' and council_pending is not None:
                        if council_pending['result'].empty():
                            council_pending=None
                            s['director_diag']='Запрос прерван для теста. Новый план после запуска.'
                            s['next_plan']=0
                        else: director_tick()
                    launch_lab54(self.path[1:])
                return self.send(b'OK',typ)
            if self.path in ('/start','/gemma_probe','/step','/reset','/restore','/gemma') and testing54:
                return self.send('Тест модели ещё выполняется'.encode(),typ,409)
            if self.path == "/gemma_probe":
                with lock:
                    if not s.get('gemma_enabled',True): return self.send('Сначала включи Gemma'.encode(),typ,409)
                    if brain_task and brain_task.is_alive(): return self.send('Gemma уже выполняет запрос'.encode(),typ,409)
                    start_probe52()
                return self.send('Короткий запрос запущен; ответ появится в ИИ'.encode(),typ)
            if self.path == "/gemma":
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=1000: raise ValueError("Некорректный запрос")
                value=json.loads(self.rfile.read(n))['enabled']
                if type(value) is not bool: raise ValueError("Некорректный режим")
                with lock:
                    s['gemma_enabled']=value
                    if not value:
                        council_pending=None
                        migration_pending=None
                        if s['candidate']: s['candidate'].update(status='waiting',fallback=True)
                        clear_resident_jobs()
                        s.pop('director',None); s['next_plan']=0
                        if brain_transport: brain_transport.cancel()
                    else:
                        brain_retry_at=0
                    save()
                return self.send(("ИИ включён; проверяю сервер" if value else "Режим только правил").encode(),typ)
            if self.path == "/council_reset":
                with lock:
                    if council_pending is not None and brain_transport: brain_transport.cancel()
                    council_pending=None
                    s['council_cycle']=dict(stage=0,idea='',proposal=None,feedback='',attempts=0,diagnostic='Совет перезапущен')
                    s['council_notes']={}
                    brain_retry_at=0
                    s['next_plan']=0; s['director_diag']='Обновление на следующем ходу'
                    save()
                return self.send('Совет перезапущен; мир сохранён'.encode(),typ)
            if self.path in ("/strategy", "/speed", "/agent", "/age_speed", "/birth_rate"):
                n=int(self.headers.get("Content-Length", "0"))
                if not 0<n<=10000: raise ValueError("Некорректный запрос")
                d=json.loads(self.rfile.read(n))
                with lock:
                    if self.path=="/strategy":
                        v=d["profile"].strip()
                        if not 1<=len(v)<=500: raise ValueError("От 1 до 500 символов")
                        s["architect_profile"]=v; s["next_plan"]=0
                    elif self.path=="/agent":
                        if d['agent'] not in s['council_profiles'] or not 1<=len(d['profile'].strip())<=500: raise ValueError('Некорректный промт')
                        s['council_profiles'][d['agent']]=d['profile'].strip()
                    elif self.path=="/birth_rate":
                        if d['speed'] not in (0,2,5,10): raise ValueError('Неизвестная рождаемость')
                        s['birth_rate']=d['speed']
                    elif self.path=="/age_speed":
                        if d['speed'] !=1: raise ValueError('Неизвестный темп')
                        s['age_speed']=d['speed']
                    else:
                        if type(d['speed']) not in (int,float) or d['speed'] not in (0,.25,.5,1,2,4,5,10): raise ValueError('Неизвестный темп')
                        clock_tick()
                        s['auto51']=d['speed']==0
                        if not s['auto51']: s['speed']=d['speed']
                    save()
                return self.send("Сохранено".encode(),typ)
            if self.path == "/profile":
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 10000:
                    raise ValueError("Проверь длину промта")
                d = json.loads(self.rfile.read(n))
                v = d["profile"].strip()
                if not 1 <= len(v) <= 500:
                    raise ValueError("Нужно от 1 до 500 символов")
                with lock:
                    if "id" in d:
                        pid=d["id"]
                        if type(pid) is not int: raise ValueError("Некорректный ID жителя")
                        p=next((q for q in s["people"] if q["id"]==pid),None)
                    else:
                        i=int(d["i"])
                        p=s["people"][i] if 0<=i<len(s["people"]) else None
                    if p is None:
                        return self.send("Житель больше не в поселении; открой другую карточку".encode(),typ,409)
                    style = d.get("style", p["style"])
                    if style not in styles:
                        raise ValueError("Неизвестный характер")
                    old = dict(p)
                    p.update(profile=v, style=style)
                    try:
                        save()
                    except Exception:
                        p.update(old)
                        raise
                return self.send(
                    "Сохранено. Действует со следующего выбора.".encode(), typ
                )
            with lock:
                if self.path in ("/backup", "/restore", "/reset"):
                    if busy or running: return self.send("Поставь мир на паузу и дождись конца хода".encode(),typ,409)
                    backup=P.with_name(".nova_world_v62_mind_backup.json")
                    if self.path=="/backup":
                        save(); shutil.copy2(P,backup)
                    elif self.path=="/reset":
                        save(); shutil.copy2(P,backup); s.clear(); s.update(load(reset=True)); council_pending=None; migration_pending=None; clear_resident_jobs(); error=""; assign_homes(); save()
                    else:
                        if not backup.exists(): raise ValueError("Нет резервной копии")
                        restored=load(source=backup); save(); shutil.copy2(P,P.with_name(".nova_world_v62_mind_before_restore.json")); s.clear(); s.update(restored); council_pending=None; migration_pending=None; clear_resident_jobs(); error=""; save()
                    return self.send("Готово".encode(),typ)
                if self.path == "/ask":
                    prev = copy.deepcopy(s)
                    try:
                        ask()
                    except Exception:
                        s.clear()
                        s.update(prev)
                        raise
                elif self.path == "/start":
                    if not running: clock_ref=time.monotonic()
                    running = True
                    if not busy: director_tick()
                    error = ""
                elif self.path == "/stop":
                    clock_tick(); running = False; save()
                elif self.path == "/step":
                    if busy or running:
                        return self.send("Дождись паузы".encode(), typ, 409)
                    advance_clock(1,rate=1,work=True)
                    save()
                else:
                    return self.send(b"Unknown route", typ, 404)
            self.send(b"", "text/plain", 204)
        except Exception as e:
            self.send(str(e).encode(), typ, 400)


if __name__ == "__main__":
    if '--suite60' in sys.argv or '--long60' in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            P=Path(tmp)/'world.json';AUDIT=Path(tmp)/'audit.jsonl'
            suite60('--long60' in sys.argv)
        raise SystemExit
    if '--sandbox' in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            P=Path(tmp)/'world.json';AUDIT=Path(tmp)/'audit.jsonl'
            sandbox54()
        raise SystemExit
    try:
        nova_server = NovaHTTPServer(("127.0.0.1", 8160), H)
    except OSError:
        raise SystemExit(
            "Порт 8160 занят. Вторая копия не запущена, сохранения не изменены."
        )
    with nova_server:
        if loaded_save62 is None: assign_homes()
        if not P.exists():
            save()
        # Android: request a wake lock, but never block launch on the model.
        if shutil.which('termux-wake-lock'):
            try: subprocess.run(['termux-wake-lock'],timeout=3,check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except (OSError,subprocess.TimeoutExpired): pass

        threading.Thread(target=loop, daemon=True,name='World-loop').start()
        url = "http://127.0.0.1:8160"
        print("NOVA 0.62 • " + url, flush=True)
        if shutil.which("termux-open-url"):
            try:
                subprocess.Popen(["termux-open-url", url])
            except OSError:
                pass
        try:
            nova_server.serve_forever()
        except KeyboardInterrupt:
            with lock: save()
            print("Остановлено. Игровые часы сохранены.")
        finally:
            shutdown_requested.set()
            if brain_transport: brain_transport.cancel()
