# v3.02o: глубокая оптимизация запуска на сетке ~824 тыс. ячеек (v2)

Два прогона на исправленной сетке `v2` (`824 277` ячеек, `h = 0.10 м`, 3 пограничных слоя с покрытием `91.8%`, `checkMesh: Mesh OK`):
- `disk` — крыло с диском винта (`(-0.12 0.70 0.16)`, `d = 0.203 м`, `n = 44` об/с, 46 ячеек в зоне диска)
- `nodisk` — то же крыло без винта

Включённые оптимизации запуска:
- `renumberMesh -overwrite` перед разметкой полей (сжатие ширины ленты матрицы Cuthill–McKee)
- декомпозиция `method scotch`, локально `6` рангов
- решатель давления `GAMG` (`DICGaussSeidel`, `cacheAgglomeration true`, промежуточный `relTol 0.1`, финальный `tolerance 1e-7, relTol 0.01`)
- режим PISO/PIMPLE: `momentumPredictor yes`, `nOuterCorrectors 1`, `nCorrectors 2`, `nNonOrthogonalCorrectors 0` (`maxNonOrtho = 58.9° < 60°`, среднее `7.7°`), `correctPhi no`
- VoF: `nAlphaCorr 1`, `nLimiterIter 3`, `maxAlphaCo 0.5`, `maxCo 1.5`, `maxDeltaT 0.002`
- ввод-вывод: `fileHandler collated`, `writeFormat binary`, `writeInterval 0.5`, `runTimeModifiable false`, запись сил раз в 10 шагов без вывода в stdout

Локальный запуск, сначала вариант с винтом, затем без винта:

```bash
nohup ./scripts/run_local_v302o.sh > cases/v3.02o/runner.log 2>&1 &
./scripts/watch_local_v302o.sh
```

Сетка `constant/polyMesh` хранится локально и в git не входит. Числа прогона до `2 с` и план следующих расчётов: `docs/v3.02o-rezultat-i-plan.md`.
