# Жители B03 · проверка силуэтов

[Поручение](https://github.com/Hexa4yxa/Nova-Android/issues/42#issuecomment-7924070296) · [Ассеты и макет](https://github.com/Hexa4yxa/Nova-Android/commit/4a1aa203d260e52d9dcb737d2951ea1f2261e20f) · [Chromium](https://github.com/Hexa4yxa/Nova-Android/actions/runs/50882880300)

| Лесоруб | Фермер | Строитель | Ребёнок |
|---|---|---|---|
| [![Лесоруб](lumberjack.webp)](src/lumberjack.png) | [![Фермер](farmer.webp)](src/farmer.png) | [![Строитель](builder.webp)](src/builder.png) | [![Ребёнок](child.webp)](src/child.png) |

По нажатию открывается PNG с прозрачностью 627 × 627. Четыре WebP для макета вместе занимают 35 930 байт. Лесоруба отличают широкие плечи и топор, фермера — поля шляпы и корзина, строителя — фартук и молоток. У ребёнка короткие ноги и вытянутый кончик капюшона.

## Одинаковая камера, без подписей и увеличения

| Исходная B03, 360 × 720 | Макет, 360 × 720 |
|---|---|
| ![У школы до замены](../street-360.png) | ![У школы после замены](street-360.png) |
| ![Во дворе до замены](../by-house-360.png) | ![Во дворе после замены](by-house-360.png) |

Также доступны кадры 412 × 915 [у школы](street-412.png) и [во дворе](by-house-412.png).

## Повторить на тестовой копии

Из корня репозитория с Node.js, Python, Git и Playwright 1.54 с Chromium.

```sh
case_dir=GENESIS/prototypes/village-062/B04
tmp=$(mktemp -d)
python "$case_dir/compose.py" "$tmp/B03.py"
node "$case_dir/residents/preview.mjs" "$tmp/B03.py" "$tmp/preview.py"
python "$case_dir/test_residents.py" "$tmp/preview.py" "$tmp/frames"
```

Макет подставляет костюмы для трёх профессий и ребёнка из тестовой сцены. Торговка остаётся из A03. Варианты для всех возрастов и профессий в эту задачу не входят. Ребёнок на втором кадре играет во дворе. [Положение внутри дома](../LOCATION_RU.md) не моделируется. Проверка на Redmi и выпуск в задачу не входят.
