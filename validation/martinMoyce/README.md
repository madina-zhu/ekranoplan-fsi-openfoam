# Обрушение столба Martin–Moyce

Плоский столб `a = 0.1461 м`, высота `2a`, как в опыте Martin и Moyce (1952) для `n^2 = 2`.
Турбулентность взята из учебного damBreak OpenFOAM 12: `kEpsilon`.
Вертикаль кейса — `Y`, как в учебном damBreak OpenFOAM.

Оцифрованные точки `T(Z)` взяты из примера Lethe, который ссылается на Martin и Moyce.
`T = t * sqrt(2 g / a)`, `Z = x / a`.

```bash
CASE_DIR=validation/martinMoyce ./scripts/of12 ./Allrun
python3 scripts/compare_dam_break.py
```

Сравнение идёт без сдвига времени на открытие заслонки. Расхождение на малых `T` поэтому ожидаемо: в опыте столб отпускали не мгновенно.
