# Крыло экраноплана над водой в OpenFOAM 12

Расчёт крыла конечного размаха у свободной поверхности. Базовый кейс считает неподвижное крыло, воду и воздух. Продольное движение и винт включаются отдельно.

## Система координат

- `X` — хорда, поток слева направо
- `Y` — размах, боковые плоскости `sideMin`/`sideMax`
- `Z` — вертикаль вверх
- свободная поверхность: `z = 0`
- высота `h` — зазор от воды до нижней точки профиля

Хорда `c = 1 м`. Размах `b = 1.20 м`, концы крыла на `y = 0.10` и `y = 1.30`. Область по `Y` идёт от `0` до `1.40 м`. Скорость набегающего потока `5 м/с`. Расчёт идёт в системе крыла: воздух и вода на входе движутся со скоростью `5 м/с`.

Почему сечение `0.10 м` заменено этим размахом: `docs/brief-parametrov.md`.

## Запуск

Нужен OpenFOAM 12. На этой машине его можно вызвать через Docker:

```bash
./scripts/mesh_case.sh 0.10
NP=4 ./scripts/of12 ./Allrun
```

`Allrun` заново строит сетку. Если сетка уже собрана, достаточно:

```bash
./scripts/of12 "setFields && foamRun"
```

Если OpenFOAM 12 уже есть в `PATH`:

```bash
python3 scripts/prepare_case.py --height 0.10
./Allmesh
setFields
foamRun
```

Продольное движение включается так:

```bash
./scripts/use_motion.sh
./scripts/of12 "setFields && foamRun"
./scripts/use_fixed.sh
```

Свип по высоте:

```bash
for h in 0.05 0.10 0.15 1.00; do
  ./scripts/mesh_case.sh "$h"
  NP=4 ./scripts/of12 "setFields && decomposePar -force && mpirun -np 4 foamRun -parallel && reconstructPar -latestTime"
  mkdir -p "results/h_$h"
  cp -r postProcessing "results/h_$h/"
  cp constant/caseHeight "results/h_$h/"
done
python3 scripts/plot_forces.py results/h_0.05 results/h_0.10 results/h_0.15 results/h_1.00
```

`h = 1.00` — контрольная точка со слабым экранным эффектом.

## Что считается результатом

Силы пишутся в `postProcessing/forces` и `postProcessing/forceCoeffs`.
Подъёмная сила — компонента `Fz`. Коэффициент `Cl` нормируется на
`0.5 * 1.225 * 5^2 * (c * span)`, где `span = 1.20 м` — размах крыла.

Сравнивать высоты можно только после установления сил. `endTime = 2 с` покрывает несколько проходов домена длиной 6 м.

## Сетка

`Allmesh` строит фон `blockMesh`, врезает крыло через `snappyHexMesh` и вызывает `checkMesh`. STL крыла генерируется из `constant/geometry/wing_coords.txt`.

На сетке `h = 0.10` около 682 тысяч ячеек. `checkMesh` отмечает skewness, плохие face tets и вогнутые ячейки после `snappyHexMesh`.

## Ограничения

- Это крыло конечного размаха `1.20 м`, не полная компоновка экраноплана.
- Продольное движение: вертикаль и тангаж, см. `cases/motion`. Масса и центр масс в этом режиме отладочные.
- Винт проверяется диском `propellerDisk` и кривой из документации OpenFOAM 12, см. `cases/propeller`. Диаметр диска `0.203 м` меньше размаха `1.20 м`.
- Связка крыла, диска, вертикали и тангажа лежит в `cases/coupled`.
- Обрушение столба сверяется с Martin–Moyce в `validation/martinMoyce`. Опытных данных крыла в репозитории нет.
- Перед выводом об экранном эффекте нужны сошедшиеся силы на нескольких `h/c` и контрольная точка вне экрана.
