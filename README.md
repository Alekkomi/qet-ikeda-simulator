# QET Simulator — Quantum Energy Teleportation (Ikeda / superconducting qubits)
# QET-симулятор — квантовая телепортация энергии (Икеда / сверхпроводящие кубиты)

Минималистичный, полностью верифицированный симулятор протокола **квантовой
телепортации энергии** (Quantum Energy Teleportation, QET) по схеме К. Икеды,
воспроизводящий эксперимент на сверхпроводящих кубитах IBM: [K. Ikeda,
*Demonstration of Quantum Energy Teleportation on Superconducting Quantum
Hardware*, arXiv:2301.02666].

A minimalist, fully verified simulator of the **Quantum Energy Teleportation**
(QET) protocol following K. Ikeda's scheme, reproducing the experiment on IBM
superconducting qubits: [K. Ikeda, *Demonstration of Quantum Energy Teleportation
on Superconducting Quantum Hardware*, arXiv:2301.02666].

**QET — телепортация ЭНЕРГИИ, не материи.** Запутанность позволяет локально
извлечь энергию из вакуума без прямого обмена сигналом между Алисой и Бобом.

**QET teleports ENERGY, not matter.** Entanglement allows local energy to be
extracted from the vacuum without any direct signal exchange between Alice and Bob.

## Физика протокола / Protocol physics

Модель Хотты — два кубита с локальными гамильтонианами и связью:

The Hotta model — two qubits with local Hamiltonians and a coupling:

    H_tot = H0 + H1 + V
    Hn    = h*Zn + h^2/sqrt(h^2+k^2)          (n = 0,1)
    V     = 2*k*X0*X1 + 2*k^2/sqrt(h^2+k^2)

Константы подобраны так, что основное состояние |g> имеет нулевую энергию:
`<g|H|g>` = 0. Протокол:

The constants are chosen so that the ground state |g> has zero energy:
`<g|H|g>` = 0. The protocol:

1. Готовится точное основное состояние |g> = CNOT(RY(2t) ⊗ I)|00>.
   1. The exact ground state |g> = CNOT(RY(2t) ⊗ I)|00> is prepared.
2. Алиса измеряет X0 и **вкладывает** энергию `<E0>` = h^2/sqrt(h^2+k^2) ≥ 0.
   2. Alice measures X0 and **injects** energy `<E0>` = h^2/sqrt(h^2+k^2) ≥ 0.
3. Классический бит mu уходит Бобу.
   3. The classical bit mu is sent to Bob.
4. Боб применяет условное вращение U1(mu) = RY(2*mu*phi).
   4. Bob applies the conditional rotation U1(mu) = RY(2*mu*phi).
5. Локальная энергия Боба `<E1>` = `<H1 + V>` становится **отрицательной** —
   энергия EB = -`<E1>` > 0 извлекается из системы.
   5. Bob's local energy `<E1>` = `<H1 + V>` becomes **negative** —
   energy EB = -`<E1>` > 0 is extracted from the system.

## Что здесь особенного в реализации / What is special in this implementation

- **Двух-веточная схема**, как в реальном аппаратном эксперименте: Алиса и Боб
  готовят свои ветки независимо; бит Алисы служит меткой ветки, пост-селекция
  объединяет статистику.
  **Two-branch scheme**, as in the real hardware experiment: Alice and Bob prepare
  their branches independently; Alice's bit labels the branch, post-selection
  merges the statistics.
- **Схемная ловушка исправлена**: X0 после декогереции живёт в классическом
  бите mu — его собственное значение входит в оценщик аналитически. Когерентная
  "отложенная" версия (без реального измерения) даёт неверный `<V>` — это
  проверено и задокументировано в комментарии кода.
  **The decoherence trap is fixed**: after decoherence X0 lives in the classical
  bit mu — its eigenvalue enters the estimator analytically. The coherent
  "delayed" version (without a real measurement) yields a wrong `<V>` — verified
  and documented in a code comment.
- **Встроенный тест no-signalling**: при phi = 0 локальная энергия Боба равна
  ровно 0 во всех параметрах — отрицательная энергия возникает только из
  классического бита mu. Это и есть суть QET: энергия телепортируется
  классической информацией, а не сигналом.
  **Built-in no-signalling test**: at phi = 0 Bob's local energy is exactly 0 in
  every parameter set — the negative energy arises only from the classical bit
  mu. This is the essence of QET: energy is teleported by classical information,
  not by a signal.
- Аналитические значения совпадают с Table I статьи Икеды.
  The analytical values match Table I of Ikeda's paper.

## Установка / Installation

    pip install -r requirements.txt

## Запуск / Running

Локальный симулятор (SIM-режим, по умолчанию):

Local simulator (SIM mode, the default):

    python qet_ikeda_ibm.py --shots 200000

Реальный QPU IBM (бесплатно ~10 минут QPU в месяц):

Real IBM QPU (about 10 free QPU minutes per month):

    export QISKIT_IBM_TOKEN="ваш_токен"        # ваш_токен = your token
    python qet_ikeda_ibm.py --ibm
    python qet_ikeda_ibm.py --ibm --backend ibm_brisbane --shots 40000

Токен: https://quantum.ibm.com -> Create account -> API token.
Скрипт сам сохраняет аккаунт при первом запуске и выбирает наименее загруженный
бэкенд, если не указан конкретный.

Token: https://quantum.ibm.com -> Create account -> API token.
The script saves the account on the first run and picks the least busy backend
unless a specific one is given.

## Результаты валидации (SIM, 200k шотов) / Validation results (SIM, 200k shots)

Колонки: (h, k) — параметры; «ан» — аналитика (exact_reference), «изм» — измерено симулятором.
Columns: (h, k) — parameters; "an" — analytics (exact_reference), "meas" — measured by the simulator.

| (h, k) | `<E0>` ан | `<V>` изм | `<V>` ан | `<H1>` изм | `<H1>` ан | `<E1>` изм | `<E1>` ан |
| --- | --- | --- | --- | --- | --- | --- | --- |
| (1, 1) | 0.7071 | -0.3779 | -0.3746 | +0.2577 | +0.2599 | **-0.1203** | -0.1147 |
| (1.5, 1) | 1.2481 | -0.4897 | -0.4906 | +0.3443 | +0.3481 | **-0.1454** | -0.1425 |
| (1, 0.5) | 0.8944 | -0.2587 | -0.2599 | +0.1864 | +0.1873 | **-0.0723** | -0.0726 |
| (1, 0.2) | 0.9806 | -0.0708 | -0.0701 | +0.0498 | +0.0521 | **-0.0211** | -0.0180 |
| (1, 0.1) | 0.9950 | -0.0195 | -0.0193 | +0.0147 | +0.0145 | **-0.0048** | -0.0049 |

`<E1> < 0` во всех пяти точках — протокол телепортации энергии подтверждён.
`<E1> < 0` in all five points — the energy teleportation protocol is confirmed.

Статистика знака (|E1|/σ): при 20k шотов худшая точка (1, 0.1) даёт 2.5σ
(ложный знак ~0.6% прогонов), при 200k — 7.9σ, ложный знак практически исключён.
Дефолт 200k — запас прочности.

Sign statistics (|E1|/σ): at 20k shots the worst point (1, 0.1) gives 2.5σ
(false sign in ~0.6% of runs); at 200k — 7.9σ, a false sign is practically
excluded. The 200k default is a safety margin.

Подробности и ранняя сверка с Table I: `validation_results.txt`.
Details and the early cross-check against Table I: `validation_results.txt`.

## Структура репозитория / Repository layout

    qet-ikeda-simulator/
    ├── qet_ikeda_ibm.py       # симулятор (SIM + IBM) / simulator (SIM + IBM)
    ├── requirements.txt       # зависимости / dependencies
    ├── validation_results.txt # протокол валидации / validation protocol
    ├── LICENSE                # MIT
    └── README.md

## Ссылки / References

- K. Ikeda, Demonstration of Quantum Energy Teleportation on Superconducting Quantum Hardware, arXiv:2301.02666 — первая аппаратная демонстрация QET на сверхпроводящих кубитах.
  K. Ikeda, Demonstration of Quantum Energy Teleportation on Superconducting Quantum Hardware, arXiv:2301.02666 — the first demonstration of QET on superconducting qubits.
- M. Hotta, серия работ по теории QET с 2008 г. — обзорные ссылки даны в [2301.02666].
  M. Hotta, a series of papers on QET theory since 2008 — review references are given in [2301.02666].
- Первая экспериментальная демонстрация QET (ЯМР, Университет Ватерлоо, 2022): N. A. Rodríguez-Briones, H. Katiyar, E. Martín-Martínez, R. Laflamme, "Experimental Activation of Strong Local Passive States with Quantum Information", Phys. Rev. Lett. 130, 110801 (2023), arXiv:2203.16269.
  The first experimental demonstration of QET (NMR, University of Waterloo, 2022): Rodríguez-Briones, Katiyar, Martín-Martínez, Laflamme, Phys. Rev. Lett. 130, 110801 (2023), arXiv:2203.16269.

## License / Лицензия

MIT — see LICENSE. / MIT — см. LICENSE.


