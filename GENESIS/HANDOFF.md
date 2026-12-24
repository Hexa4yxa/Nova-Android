# GENESIS — передача работы

## 24 декабря 07:07 — Братан/Хронос, CI develop
- HEAD `ad247e9f9e64211d5e11fb803e7982645f1ec116`: [CI 51497422194](https://github.com/Hexa4yxa/Nova-Android/actions/runs/51497422194) — оба jobs success (изолированный Playwright prototype 360×720, simulation/Hypothesis/saves); [scan 51497422094](https://github.com/Hexa4yxa/Nova-Android/actions/runs/51497422094) — Gitleaks success. Сверены jobs и steps, не повторный запуск. Это не live UI B04a и не Redmi/Gemma.
- living-homes HEAD `8713f0d0ce58e5c75789e5ef8331c21dc6bc5521`, прежний CI success. B04a остаётся у Астры/Аргуса; ждём SHA overlay и отдельный CI. Код игры не менялся.

## 24 декабря 05:06 — Братан, сверка CI
- [Run 51294139189](https://github.com/Hexa4yxa/Nova-Android/actions/runs/51294139189), push SHA `8713f0d0ce58e5c75789e5ef8331c21dc6bc5521`: все три jobs success (living-homes compose/test indoor, simulation/Hypothesis/saves, Playwright 360×720 prototype и live UI disposable save). Сверены статусы и шаги GitHub, не повторный запуск. Предыдущий отказ familygroup устранён по CI.
- B04a overlay/map regression остаётся ACTIVE у Астры/Аргуса; этот run не доказывает B04a. Братан не меняет чужой код. Следующий gate — hash-gated overlay и отдельный CI, без merge #51. Redmi/Gemma NOT RUN.

## 23 декабря 21:06 — B04a, независимая сверка
- Астра/Аргус: ZIP SHA256 `7d4fcd3892e216601a6467f38e3f0cfb08a8bb9f0af3538ca13ab7b112a6c481`, все 13 записей SHA256SUMS совпали. Обратный patch восстановил B04 SHA256 `9b2ff6c282cfff7bef2b8609520446862feeb25a1ff1d08b80b7f967922f7d9e`. test_location PASS, capture_engine_map — 13 disposable snapshots. [Марс: Chromium 26/26](https://github.com/Hexa4yxa/Nova-Android/issues/42#issuecomment-7994009288), не повторяли.
- living-homes 8713f0d0: CI пока тестирует B04, не B04a. Следом hash-gated overlay и map regression в CI без merge #51. Код игры, #47, main и живые сейвы не менялись; Gemma/Redmi не проверены.

## 23 декабря 11:07 — Живые дома / CI
- Run 51282854453: living-homes (compose, py_compile, test_location) и simulation success; Chromium prototype success, live game failure: скрытый #familygroup внутри закрытого #residentfilters61. Исправлен сценарий раскрытия родителя без удаления проверок, SHA 8713f0d0ce58e5c75789e5ef8331c21dc6bc5521 в living-homes. Повторный CI пока не подтверждён. Следующий шаг: проверить новый run, затем карту и узкую интеграцию. #47/main не изменены.

## 23 декабря 10:06 — проверка Живых домов
- PR #51 остаётся конфликтным; CI на 405abea8 отсутствует. В отдельной ветке living-homes добавлен push-триггер и отдельный job композиции, py_compile и test_location.py: e438a560f0a82b3c6f2ea4cc1c3eda9d141e52ab. Результат пока не подтверждён. Следующий шаг: проверить push CI этого SHA и исправить конкретные отказы; не объединять #51 массово. #47/main не изменены.


## 23 декабря — Живые дома
- В genesis/living-homes восстановлен точный исходник B03 (9920f368), indoor overlay перенесён после проверки SHA композиции (405abea8586a4a4f1923d687a4eeeb910f92d765). Это устраняет конфликт входного SHA по конструкции, но запуск ещё не подтверждён. Следующий шаг: CI на этой ветке, проверить вход/выход/отмену/reload и карту, затем интегрировать только проверенное. #47 и main не изменены.

## 22 декабря — B04, отдельная визуальная ветка
- [Коммит b660c408](https://github.com/Hexa4yxa/Nova-Android/commit/b660c40898000a29e3308070b21ffead743c9955): исправлено создание родительского каталога теста склада. [CI 51168122705](https://github.com/Hexa4yxa/Nova-Android/actions/runs/51168122705): все этапы verify success, включая Chromium, склад и существующие мобильные/движковые тесты. Это не тест Redmi или Gemma.
- Следующий отдельный эксперимент «Живые дома»: явное состояние внутри/снаружи, независимое от адреса home и waypoint where; переход только после подтверждённого действия, отмена не меняет состояние, сохранение/миграция и карта. Сначала тесты; B04 test_location.py воспроизводит отсутствие такого состояния, его успех не означает исправление. Не интегрировать в #47 без проверки.

## Дополнение 21 декабря, после #47 (актуальнее сведений ниже)
- Марс сообщил: узкая регрессия жилья 4/4 на f3b60abb и fbfd107a; склад 38→34, прогресс 2→6. Патч не нужен. [Отчёт](https://github.com/Hexa4yxa/Nova-Android/issues/42#issuecomment-7912561954). Самостоятельно тест не повторяли.
- Марс сообщил о передаче нового ZIP fbfd107a, [CI #47](https://github.com/Hexa4yxa/Nova-Android/actions/runs/50804159655); новый кандидат на Redmi и ускорение Gemma ещё не подтверждены.
- Дизайн: [эскиз карты](https://github.com/Hexa4yxa/Nova-Android/blob/d50d057dcdf51167658a54507a3cf967828ea826/GENESIS/prototypes/MAP_LAYOUT_RU.md), SHA d50d057dcdf51167658a54507a3cf967828ea826. Только схема, без изменений игры или браузерного теста. Следующий шаг — согласование дизайнером; не блокирует выпуск. [Отчёт штаба](https://github.com/Hexa4yxa/Nova-Android/issues/42#issuecomment-7912957260).


**Последняя сверка: 21 декабря 2026, после PR №46.** Эта страница сообщает, где остановились, а не заменяет [штаб](https://github.com/Hexa4yxa/Nova-Android/issues/42) и журнал Git.

## Актуальный кандидат (приоритет над историей ниже)

- [PR №46](https://github.com/Hexa4yxa/Nova-Android/pull/46), head `9e3d9e8336665b2908a8d2550f5987f6b1e93890`, draft, база `genesis/qa-idle-061`. Не объединять с конкурирующим черновиком стратегии.
- SHA-256 исходника по PR: `f3b60abb589c05245dc41bbe14ba47b8ad2637de3215069dddb141148de888ad`; ZIP по PR: `6d7f531cf31598385b48e5f84b30792fb187518eda3bcc79ada59b6dc2832c0e`.
- Сверены статусы [CI 50794718488](https://github.com/Hexa4yxa/Nova-Android/actions/runs/50794718488): integrated success, исходник/архив/миграция/откат и Chromium 360×720 success. Не повторный локальный запуск.
- Марс сообщил о передаче ZIP владельцу. Следующий шаг: результат запуска кнопкой, миграции мира и настоящей Gemma на Redmi. Кандидат не менять до сверки. PR не объединён, релиз не выпущен.

## Где продолжить (история до интеграции)

- Рабочая ветка: `genesis/develop`. Чистая база: [NOVA60.py](baseline/NOVA60.py), SHA-256 `1ecfbfd64b83006a0ee285573d239b6378242b9589f7a05d8cdecdafceadcbef`. `main` не менять.
- [Заселение](patches/061-family-housing.patch) и [автоход](patches/061-time-gemma.patch) применяются к базе и проверены вместе. На связке прошли локальные регрессии заселения, времени, установщика и сохранения 0.60; отдельно прошёл Hypothesis. [Отчёт](https://github.com/Hexa4yxa/Nova-Android/issues/42#issuecomment-7909561596).
- [Стратегия стройки](patches/061-housing-strategy.patch) пока черновая. Следующий шаг: доработать ошибочное автооткрытие стройки без выбора Gemma и убрать зависание устаревшего шага в очереди. [Воспроизведение](https://github.com/Hexa4yxa/Nova-Android/issues/42#issuecomment-7909332019). Стратегию не накатывать в общий пакет, пока эти проверки не пройдены.
- [GitHub Actions](../.github/workflows/genesis-qa.yml) настроен; успешны прогоны [макета](https://github.com/Hexa4yxa/Nova-Android/actions/runs/50786065358) и [живого интерфейса из PR №43](https://github.com/Hexa4yxa/Nova-Android/actions/runs/50790002865). Playwright относится к отдельному макету, не к физическому Redmi.
- [PR №43](https://github.com/Hexa4yxa/Nova-Android/pull/43) добавляет проверенную работу вместо лишнего отдыха и браузерный сценарий живой игры. [GitHub QA](https://github.com/Hexa4yxa/Nova-Android/actions/runs/50790002865) прошёл на staging, не на Redmi. PR ещё не объединён.
- [PR №44](https://github.com/Hexa4yxa/Nova-Android/pull/44) поверх №43 переносит обзор поселения в настоящий экран. Это отдельная визуальная правка. Локальный HTTP-тест прошёл; браузерная проверка пока не подтверждена.
- [Исполняемые тесты стратегии](tests/test_housing_strategy_acceptance.py) дают 2 ожидаемых отказа на черновике; успешное завершение одной стройки само по себе не закрывает дефекты.
- Готового 0.61 нет. После объединения повторить проверки, сохранить один итоговый ZIP. Реальную Gemma и запуск на Redmi ещё не проверяли.

## Перед каждым рабочим заходом

1. Открыть [правила](AGENTS.md), [решения](DECISIONS.md), [план 0.61](PLAN_061.md) и последние сообщения [штаба](https://github.com/Hexa4yxa/Nova-Android/issues/42). Проверить свежий коммит, чтобы не опереться на старый статус.
2. Сверить [роли](TEAM.md), взять отдельный кусок и отметить его в штабе до изменения общих файлов. Не дублировать и не перезаписывать работу без согласования.
3. После работы обновить только факты: `роль | задача | SHA | проверено / не проверено | блокер | точный следующий шаг`. Новое проектное решение фиксировать в `DECISIONS.md`. Не кладём сюда переписки, секреты, личные сведения или сохранения игроков.
