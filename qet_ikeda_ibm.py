#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QET (Quantum Energy Teleportation) по схеме Икеды — arXiv:2301.02666
QET (Quantum Energy Teleportation) following K. Ikeda's scheme — arXiv:2301.02666
"Demonstration of Quantum Energy Teleportation on Superconducting Quantum Hardware"

Минимальная модель Хотты:
Minimal Hotta model:
    H_tot = H0 + H1 + V
    Hn    = h*Zn + h^2/sqrt(h^2+k^2)          (n = 0,1)
    V     = 2*k*X0*X1 + 2*k^2/sqrt(h^2+k^2)
Гамильтонианы локальны, константы подобраны так, что <g|H|g> = 0 (вакуум с нулевой энергией).
The Hamiltonians are local; the constants are chosen so that <g|H|g> = 0 (zero-energy vacuum).

Протокол:
Protocol:
 1. Готовим точное основное состояние |g> = CNOT(RY(2t)⊗I)|00>,
 1. Prepare the exact ground state |g> = CNOT(RY(2t)⊗I)|00>,
    t = -arccos( (1/sqrt(2)) * sqrt(1 - h/sqrt(h^2+k^2)) ).
 2. Алиса измеряет X0 (P0(mu) = (1+mu*X0)/2) и ВКЛАДЫВАЕТ энергию <E0> = h^2/sqrt(h^2+k^2) >= 0.
 2. Alice measures X0 (P0(mu) = (1+mu*X0)/2) and INJECTS energy <E0> = h^2/sqrt(h^2+k^2) >= 0.
 3. Классический бит mu уходит Бобу.
 3. The classical bit mu goes to Bob.
 4. Боб применяет U1(mu) = RY(2*mu*phi),
 4. Bob applies the conditional rotation U1(mu) = RY(2*mu*phi),
    cos(2phi) = (h^2+2k^2)/sqrt((h^2+2k^2)^2 + h^2 k^2), sin(2phi) = hk/sqrt(...).
 5. Локальная энергия Боба <E1> = <H1 + V> СТАНОВИТСЯ ОТРИЦАТЕЛЬНОЙ.
 5. Bob's local energy <E1> = <H1 + V> BECOMES NEGATIVE.
    Энергия EB = -<E1> > 0 извлекается из системы.
    Energy EB = -<E1> > 0 is extracted from the system.

РЕАЛИЗАЦИЯ: двух-веточная схема (как в реальном эксперименте: Алиса шлёт бит mu,
Боб запускает СВОЮ ветку). Каждая ветка: prep |g> -> X-измерение Алисы (mid-circuit
measure) -> RY(2*mu*phi) на q1 -> измерение q1. Пост-селекция по биту Алисы c0
(c0=0 <-> mu=+1). Оценщики:
IMPLEMENTATION: two-branch scheme (as in the real experiment: Alice sends the bit mu,
Bob starts HIS OWN branch). Each branch: prep |g> -> Alice's X-measurement (mid-circuit
measure) -> RY(2*mu*phi) on q1 -> measurement of q1. Post-selection by Alice's bit c0
(c0=0 <-> mu=+1). Estimators:
    <X1>_mu  : q1 в X-базисе (H перед измерением)  ->  <V>  = sum_mu P(mu)*(mu*2k*<X1>_mu + 2k^2/s)
    <Z1>_mu  : q1 в Z-базисе                        ->  <H1> = sum_mu P(mu)*(h*<Z1>_mu + h^2/s)
    <X1>_mu  : q1 in the X basis (H before the measurement)  ->  <V>  = sum_mu P(mu)*(mu*2k*<X1>_mu + 2k^2/s)
    <Z1>_mu  : q1 in the Z basis                            ->  <H1> = sum_mu P(mu)*(h*<Z1>_mu + h^2/s)
Важно: X0 после декогереции живёт в КЛАССИЧЕСКОМ бите mu — его eigenvalue (mu) входит
в оценщик аналитически, повторно мерить q0 не нужно (проверено: когерентная
"отложенная" версия даёт неверный <V>).
IMPORTANT: after decoherence X0 lives in the CLASSICAL bit mu — its eigenvalue (mu) enters
the estimator analytically; there is no need to measure q0 again (verified: the coherent
"delayed" version yields a wrong <V>).

Режимы работы:
Running modes:
  SIM (по умолчанию): локальный симулятор AerSimulator.
  SIM (default): local AerSimulator.
  IBM: export QISKIT_IBM_TOKEN="ваш_токен" ; python qet_ikeda_ibm.py --ibm
  IBM: export QISKIT_IBM_TOKEN="your_token" ; python qet_ikeda_ibm.py --ibm
       Токен бесплатно: https://quantum.ibm.com -> Create account -> API token.
       Get a token (free): https://quantum.ibm.com -> Create account -> API token.
       Открытый доступ: бесплатные 10 минут QPU в месяц, достаточно на эту задачу
       Open access: 10 free QPU minutes per month, enough for this task
       (Икеда использовал бесплатный ibmq lima).
       (Ikeda used the free ibmq lima).

Зависимости: pip install qiskit qiskit-aer qiskit-ibm-runtime
Dependencies: pip install qiskit qiskit-aer qiskit-ibm-runtime
"""

import argparse
import math
import os
import sys

import numpy as np
from qiskit import QuantumCircuit, transpile

# ------------------------- параметры -------------------------
SHOTS = 200_000  # точный Монте-Карло оценщика (вкл. пост-селекцию): худшая точка (1,0.1)
                 # при 20k даёт 2.5sigma, P(ложный знак) ~0.6% прогонов; 200k -> 7.9sigma,
                 # ложный знак практически исключён
PARAMS = [(1.0, 1.0), (1.5, 1.0), (1.0, 0.5), (1.0, 0.2), (1.0, 0.1)]
# значения Table I статьи Икеды, округлены до 4 знаков: (E0, H1, V, E1).
# Точные аналитические значения даёт exact_reference — именно они идут в вывод main().
IKEDA_TABLE = {
    (1.0, 1.0): (0.7071, 0.2598, -0.3746, -0.1147),
    (1.5, 1.0): (1.2481, 0.3480, -0.4905, -0.1425),
    (1.0, 0.5): (0.8944, 0.1873, -0.2598, -0.0726),
    (1.0, 0.2): (0.9806, 0.0521, -0.0701, -0.0180),
    (1.0, 0.1): (0.9950, 0.0144, -0.0193, -0.0049),
}


def exact_reference(h, k):
    """Аналитические значения протокола (совпадают с Table I Икеды)."""
    s = math.sqrt(h * h + k * k)
    E0 = h * h / s
    V = H1 = 0.0
    for mu in (+1.0, -1.0):
        beta = np.array([math.sqrt(0.5 * (1 - h / s)), math.sqrt(0.5 * (1 + h / s)) * (-1 if mu > 0 else 1)])
        U = np.array([[math.cos(mu * phi_of(h, k)), -math.sin(mu * phi_of(h, k))],
                      [math.sin(mu * phi_of(h, k)), math.cos(mu * phi_of(h, k))]])
        st = U @ beta
        X1 = np.real(st.conj() @ np.array([[0, 1], [1, 0]]) @ st)
        Z1 = np.real(st.conj() @ np.diag([1.0, -1.0]) @ st)
        V += 0.5 * (mu * 2 * k * X1 + 2 * k * k / s)
        H1 += 0.5 * (h * Z1 + h * h / s)
    return E0, V, H1, V + H1


def phi_of(h, k):
    d = math.sqrt((h * h + 2 * k * k) ** 2 + h * h * k * k)
    return 0.5 * math.atan2(h * k / d, (h * h + 2 * k * k) / d)


def branch_circuit(h, k, mu, kind):
    """Ветка mu. kind='X1' (X-базис q1 -> <X1>) или 'Z1' (Z-базис q1 -> <Z1>).
    Бит c0 Алисы (c0=0 <-> mu=+1) служит меткой ветки для пост-селекции."""
    s = math.sqrt(h * h + k * k)
    theta = -math.acos(1 / math.sqrt(2) * math.sqrt(1 - h / s))
    qc = QuantumCircuit(2, 2)
    qc.ry(2 * theta, 0)      # prep |g>
    qc.cx(0, 1)              # CNOT(RY(2t)⊗I)|00>
    qc.h(0)                  # X-базис Алисы
    qc.measure(0, 0)         # mu = 1 - 2*c0 (реальная декогереция)
    qc.ry(2 * mu * phi_of(h, k), 1)   # операция Боба для ветки mu
    if kind == "X1":
        qc.h(1)              # X-базис q1
    qc.measure(1, 1)
    return qc


def collect(counts, csel):
    """Пост-селекция по биту Алисы c0; возвращает (сумма 1-2*b1, число шотов)."""
    acc = ntot = 0
    for bits, n in counts.items():
        b0 = int(bits[-1])   # c0 (правый символ строки)
        b1 = int(bits[-2])   # c1
        if b0 == csel:
            acc += (1 - 2 * b1) * n
            ntot += n
    return acc, ntot


def run_backend(circuits, shots, backend, use_ibm):
    """Возвращает список get_counts()."""
    if use_ibm:
        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
        service = QiskitRuntimeService()  # токен берётся из сохранённого аккаунта/окружения
        sampler = SamplerV2(mode=backend)
        tc = [transpile(c, backend, optimization_level=1) for c in circuits]
        job = sampler.run(tc, shots=shots)
        result = job.result()
        out = []
        for i in range(len(tc)):
            try:
                out.append(result[i].data.c.get_counts())
            except Exception:
                out.append(result[i].data["c"].get_counts())
        return out
    else:
        return [backend.run(c, shots=shots).result().get_counts() for c in circuits]


def measure_qet(h, k, backend, use_ibm, shots):
    """Запускает 4 схемы (2 ветки x 2 базиса), возвращает (V, H1, E1)."""
    circuits, meta = [], []
    for mu in (+1, -1):
        for kind in ("X1", "Z1"):
            circuits.append(branch_circuit(h, k, mu, kind))
            meta.append((mu, kind))
    results = run_backend(circuits, shots, backend, use_ibm)
    s = math.sqrt(h * h + k * k)
    V = H1 = 0.0
    for (mu, kind), counts in zip(meta, results):
        csel = 0 if mu > 0 else 1
        acc, ntot = collect(counts, csel)
        e1 = acc / ntot
        if kind == "X1":
            V += 0.5 * (mu * 2 * k * e1 + 2 * k * k / s)
        else:
            H1 += 0.5 * (h * e1 + h * h / s)
    return V, H1, V + H1


def main():
    ap = argparse.ArgumentParser(description="QET по Икеде (arXiv:2301.02666)")
    ap.add_argument("--ibm", action="store_true", help="запуск на реальном QPU IBM")
    ap.add_argument("--backend", default=None, help="имя бэкенда IBM (напр. ibm_brisbane)")
    ap.add_argument("--shots", type=int, default=SHOTS)
    args = ap.parse_args()

    use_ibm = args.ibm
    backend = None
    if use_ibm:
        from qiskit_ibm_runtime import QiskitRuntimeService
        try:
            service = QiskitRuntimeService()  # сохранённый аккаунт
        except Exception:
            token = os.environ.get("QISKIT_IBM_TOKEN", "")
            if not token:
                sys.exit('Токен не найден / Token not found. '
                         'Выполните / Run: export QISKIT_IBM_TOKEN="ваш_токен" '
                         '(взять / get it: quantum.ibm.com -> Create account -> API token), '
                         'или сохраните аккаунт / or save the account: '
                         'QiskitRuntimeService.save_account(token=...)')
            QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token=token, overwrite=True)
            service = QiskitRuntimeService()
        if args.backend:
            backend = service.backend(args.backend)
        else:
            # самый свободный/быстрый 2-кубитный бэкенд
            backend = service.least_busy(operational=True, simulator=False)
        print(f"IBM backend: {backend.name}")

    from qiskit_aer import AerSimulator
    sim = backend if use_ibm else AerSimulator()

    print(f"{'(h,k)':>10s} {'<E0> ан':>9s} {'<V> изм':>10s} {'<V> ан':>9s} "
          f"{'<H1> изм':>10s} {'<H1> ан':>9s} {'<E1> изм':>10s} {'<E1> ан':>9s}")
    all_neg = True
    for (h, k) in PARAMS:
        E0, Vx, H1x, E1x = exact_reference(h, k)
        V, H1, E1 = measure_qet(h, k, sim, use_ibm, args.shots)
        all_neg &= (E1 < 0)
        print(f"({h:g},{k:g})   {E0:9.4f} {V:+10.4f} {Vx:+9.4f} "
              f"{H1:+10.4f} {H1x:+9.4f} {E1:+10.4f} {E1x:+9.4f}")
    print()
    print("QET ПОДТВЕРЖДЁН: <E1> < 0 во всех параметрах" if all_neg
          else "ВНИМАНИЕ: есть параметры с <E1> >= 0 — увеличьте число шотов или проверьте калибровку")


if __name__ == "__main__":
    main()
