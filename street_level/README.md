# Street-level visual analysis — Apple Look Around (Heidelberg)

Часть проекта **Scenic Route Planner**. По уличным панорамам Apple Look Around считаем, насколько «красиво» выглядит место:
доли зелени, неба, воды и машин на кадре → `visual_score` **V ∈ [0, 1]**.

```
V = 0.45·G + 0.20·S + 0.20·W + 0.15·(1 − C)
G = зелень (Green View Index)   S = min(sky, 0.4)/0.4
W = min(water, 0.3)/0.3         C = машины/автобусы/грузовики/мотоциклы
```
Доли пикселей — среднее по 4 боковым граням панорамы (back, left, front, right), сегментация SegFormer-B2 (ADE20K) на CPU.

## Что здесь лежит

| путь | что это | в git? |
|---|---|---|
| `lookaround_demo.ipynb` | один самодостаточный демо-ноутбук (с выводами) | да |
| `outputs/figures/*.png` | картинки для слайдов (небольшие превью кадров) | да |
| `outputs/pano_scores.csv`, `outputs/summary.json` | цифры: G/S/W/C/V по панорамам, сводка | да |
| `compare_lookaround_mapillary.ipynb` | сравнение Apple Look Around и Mapillary: покрытие, время съёмки, качество, V в трёх местах | да |
| `common.py` | общие функции для сравнительного ноутбука (кэш, сегментация, формула) | да |
| `outputs/figures/cmp_*.png`, `outputs/compare_summary.json` | картинки и цифры сравнения | да |
| `mapillary_token.txt` | личный токен Mapillary | **нет** |
| `cache/` | кадры Apple и Mapillary, маски, тайлы покрытия, HTML-карты с превью | **нет** |
| `.venv/` | виртуальное окружение | **нет** |

## Как запустить (Windows, PowerShell, из папки `street_level`)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
.venv\Scripts\python -m pip install --no-deps streetlevel==0.13.0
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ipykernel install --sys-prefix --name street-level --display-name "Python 3.12 (street_level .venv)"
```
Дальше открыть `lookaround_demo.ipynb` в VS Code, выбрать ядро `.venv` и нажать **Run All**.
Или без VS Code:
```powershell
$env:JUPYTER_PATH = "$PWD\.venv\share\jupyter"
.venv\Scripts\jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 --ExecutePreprocessor.kernel_name=street-level lookaround_demo.ipynb
```
Первый прогон — несколько минут: тайлы, грани и маски кэшируются в `cache/`, повторный прогон ничего у Apple не качает.

`streetlevel` ставится с `--no-deps`: иначе pip пытается собрать `pyfrpc`. Это зависимость для Mapy.cz, и под Windows ей нужен C++ компилятор. Для Look Around она не нужна.

## Сравнение с Mapillary
1. Получить токен: mapillary.com/dashboard/developers → Register application (scope READ) → **Client Token** (`MLY|…`).
2. Вставить его одной строкой в `street_level/mapillary_token.txt` (файл в `.gitignore`) или задать переменную окружения `MAPILLARY_TOKEN`.
3. Сначала прогнать `lookaround_demo.ipynb` (нужен его кэш), потом `compare_lookaround_mapillary.ipynb` (около 2 минут при прогретом кэше).

## Важно / ограничения
- `streetlevel` — **неофициальный** доступ к Apple Look Around (реверс-инжиниринг). Только для учебной демонстрации: маленькая область, паузы между запросами, кэш, без повторных скачиваний. Сырые кадры и HEIC в git не коммитим.
- На картинках с кадрами: *Imagery © Apple (Look Around), accessed via streetlevel*. На картах: *© OpenStreetMap contributors*.
- V — это **один** индикатор «живописности», а не весь scenic score: больше зелени ≠ красивее.

---

## English summary

Demo notebook for the street-level part of the *Scenic Route Planner* (Heidelberg). It samples ~36 Apple Look Around panoramas
in the old town (via the unofficial `streetlevel` library), segments their 4 side faces with SegFormer-B2 (ADE20K) on CPU,
and computes a visual score `V = 0.45·G + 0.20·S + 0.20·W + 0.15·(1 − C)` from green, sky, water and vehicle pixel shares.
Outputs: slide figures in `outputs/figures/`, per-panorama scores in `outputs/pano_scores.csv`.
Apple imagery stays in the git-ignored `cache/`. Run: create the venv as above, then *Run All* in VS Code.
