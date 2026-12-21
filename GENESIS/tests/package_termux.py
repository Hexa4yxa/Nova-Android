"""Prepare a reproducible candidate ZIP only when explicitly invoked."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

def main():
    source,target=map(Path,sys.argv[1:]); data=source.read_bytes()
    code=data.decode('utf-8'); compile(code,str(source),'exec')
    assert 'P = Path.home() / ".nova_world_v61_mind.json"' in code
    assert 'def install61(' in code
    entry=r'''"""Offline archive entry point: no process start or stop."""
import hashlib
from pathlib import Path
import runpy
import sys
import tempfile
import zipfile

args=sys.argv[1:]
if args in ([],['--help'],['-h']):
    print("NOVA 0.61 · python <архив.zip> --install | --rollback")
    raise SystemExit(0)
if args not in (['--install'],['--rollback']):
    raise SystemExit("Разрешён ровно один параметр: --install или --rollback. Игра не запускалась.")
with zipfile.ZipFile(sys.argv[0]) as z:
    data=z.read("NOVA61.py")
if hashlib.sha256(data).hexdigest() != "GAME_SHA256":
    raise SystemExit("Ошибка проверки содержимого NOVA61.py. Установка отменена.")
with tempfile.TemporaryDirectory(prefix="nova61-") as tmp:
    program=Path(tmp)/"NOVA61.py"
    program.write_bytes(data)
    sys.argv[:]=[str(program),*args]
    runpy.run_path(str(program),run_name="__main__")
'''.replace("GAME_SHA256",sha256(data).hexdigest()).encode()
    compile(entry,'__main__.py','exec')
    readme="""NOVA «Живой мир» 0.61 · Termux

Установка без распаковки из папки с загрузкой:
    python "ИМЯ_АРХИВА.zip" --install
Подставь реальное имя скачанного файла. Или распакуй в отдельную папку и выполни:
    python NOVA61.py --install
Потом используй прежнюю кнопку NOVA-FARM. Установка сама не запускает и не останавливает процессы.
Если игра 0.60 уже запущена, закончи её в прежнем окне обычным Ctrl+C до запуска 0.61.
Адрес остаётся http://127.0.0.1:8160. Ручной запуск без кнопки:
    python -u ~/.termux/nova-farm-v61/NOVA61.py

0.60 остаётся на месте. При первом успешном запуске 0.61 читает сохранение 0.60,
создаёт своё отдельное сохранение и далее использует его. Переустановка его не заменяет.
Для возврата старой кнопки (если она не редактировалась после установки):
    python "ИМЯ_АРХИВА.zip" --rollback
Или из распакованной папки: python NOVA61.py --rollback
Откат не объединяет прогресс двух версий и не удаляет ни одной записи.
""".encode()
    with ZipFile(target,'x',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,body in [('__main__.py',entry),('NOVA61.py',data),('README_RU.txt',readme)]:
            item=ZipInfo(name)
            item.create_system=3
            item.external_attr=0o100644<<16
            z.writestr(item,body,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        assert z.testzip() is None and z.read('NOVA61.py')==data and z.read('__main__.py')==entry

if __name__=='__main__':
    main()
