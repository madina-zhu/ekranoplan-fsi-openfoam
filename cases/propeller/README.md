# Винт

Проверка винта сделана моделью `propellerDisk` и готовой кривой `J-Kt-Kq`.

Кривая взята из документации OpenFOAM 12, файл `src/fvModels/propellerDisk/propellerDisk.H`. Таблица лежит в `cases/propeller/adh/of12-example.dat`. Это документированный пример характеристики, не измеренная кривая STL из `constant/geometry`. У этих STL нет `Kt` и `Kq`, поэтому они в проверку не входят.

Открытый проверочный кейс: `cases/propeller/verify`.

```bash
CASE_DIR=cases/propeller/verify ./scripts/of12 ./Allrun
python3 scripts/check_propeller_adh.py cases/propeller/verify/postProcessing/disk/0/propellerDisk.dat --speed 3.963
```

Рабочая точка проверки: `n = 26.03 об/с`, `D = 0.203 м`, скорость на входе `3.963 м/с`, входная поступь `J = 0.75`. На этой поступи поправка импульсной теории остаётся внутри таблицы.

В OpenFOAM 12 диск добавляет источник в `eqn.source()`. Для потока `+X` нормаль диска задана как `(-1 0 0)`: при нормали `(1 0 0)` средняя скорость в диске падает и поправка `Jcorr` уходит из таблицы.

На прогоне до `0.2 с` диск вышел на `J = 0.791`, `Jcorr = 0.742`, `Kt = 0.06544`. Эти `Kt`, `Kq` и `T/rho` совпали с линейной интерполяцией таблицы.

Связка с крылом размаха `1.20 м` ставится в `cases/coupled`. Диаметр диска `0.203 м`.
