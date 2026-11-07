"""
Fundamentos de computação quântica — formulação QUBO para alocar equipes a ocorrências.

PROVA DE CONCEITO EXPLORATÓRIA (não usada na decisão real do sistema):
- Problema: atribuir E equipes a O ocorrências minimizando (distância - peso*prioridade),
  com cada ocorrência recebendo exatamente 1 equipe e cada equipe no máx. 1 ocorrência.
- Variável binária x[e,o] = 1 se a equipe e atende a ocorrência o.
- Restrições viram penalidades quadráticas -> matriz Q (forma QUBO / Ising), que é o formato
  aceito por annealers quânticos (D-Wave) e por QAOA em computadores baseados em portas.
- Aqui resolvemos de forma CLÁSSICA por força bruta (2^(E*O) estados; 3x3 = 512) para provar
  que a formulação está correta. Limite: força bruta não escala; hardware quântico atual
  (NISQ) também não oferece vantagem comprovada para instâncias desse tamanho.
"""
from __future__ import annotations

import itertools

import numpy as np


def montar_qubo(dist: np.ndarray, prioridade: np.ndarray, peso_prio: float = 2.0, penalidade: float = 20.0) -> np.ndarray:
    E, O = dist.shape
    n = E * O
    idx = lambda e, o: e * O + o
    Q = np.zeros((n, n))
    for e in range(E):
        for o in range(O):
            Q[idx(e, o), idx(e, o)] += dist[e, o] - peso_prio * prioridade[o]
    # cada ocorrência exatamente 1 equipe: P*(sum_e x - 1)^2
    for o in range(O):
        for e in range(E):
            Q[idx(e, o), idx(e, o)] += -penalidade
            for e2 in range(e + 1, E):
                Q[idx(e, o), idx(e2, o)] += 2 * penalidade
    # cada equipe no máximo 1 ocorrência: P * sum_{o<o2} x x
    for e in range(E):
        for o in range(O):
            for o2 in range(o + 1, O):
                Q[idx(e, o), idx(e, o2)] += 2 * penalidade
    return Q


def resolver_forca_bruta(Q: np.ndarray) -> tuple[np.ndarray, float]:
    n = Q.shape[0]
    melhor, melhor_e = None, float("inf")
    for bits in itertools.product([0, 1], repeat=n):
        x = np.array(bits)
        energia = float(x @ Q @ x)
        if energia < melhor_e:
            melhor, melhor_e = x, energia
    return melhor, melhor_e


if __name__ == "__main__":
    dist = np.array([[2.0, 5.0, 9.0], [6.0, 1.5, 4.0], [8.0, 7.0, 2.5]])   # km equipe->ocorrência
    prio = np.array([0.9, 0.4, 0.7])                                         # escore/100
    x, e = resolver_forca_bruta(montar_qubo(dist, prio))
    print("Atribuição (linhas=equipes, colunas=ocorrências):\n", x.reshape(3, 3), "\nenergia:", round(e, 2))
