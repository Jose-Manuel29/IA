"""Modulo metaheuristico: GWO, PSO, TLBO y GA con claves aleatorias.

Representacion: x = (x1..xn) en [0,1]^n. La ruta se obtiene ordenando los indices por
clave (menor a mayor, empates por indice). Las cuatro metaheuristicas evaluan exactamente
la misma L(pi) a traves de `Evaluador`, que CUENTA las evaluaciones y corta la ejecucion
al llegar al presupuesto (3000 por defecto, incluyendo la inicializacion).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

from .datos import Instancia
from .rutas import decodificar, longitud_ruta


class PresupuestoAgotado(Exception):
    """Se alcanzo el maximo de evaluaciones de L."""


class Evaluador:
    """Evalua L(pi), cuenta evaluaciones y guarda la mejor distancia tras cada una."""

    def __init__(self, inst: Instancia, max_evals: int):
        self.inst = inst
        self.max = max_evals
        self.n = 0
        self.mejor = float("inf")
        self.mejor_ruta: list[int] = []
        self.historial = np.empty(max_evals)  # mejor-hasta-ahora tras la evaluacion k+1

    def __call__(self, claves: np.ndarray) -> float:
        if self.n >= self.max:
            raise PresupuestoAgotado
        ruta = decodificar(claves)
        valor = longitud_ruta(ruta, self.inst)
        if valor < self.mejor:
            self.mejor, self.mejor_ruta = valor, ruta
        self.historial[self.n] = self.mejor
        self.n += 1
        return valor


# --------------------------------------------------------------------------- parametros
PARAMS = {
    "GWO": dict(descripcion="a = 2(1 - iter/max) de 2 a 0; A = 2a*r1 - a; C = 2*r2; "
                            "X = (X1+X2+X3)/3 con alfa, beta, delta; limites [0,1]"),
    "PSO": dict(w_max=0.9, w_min=0.4, c1=1.5, c2=1.5, v_max=0.2,
                descripcion="inercia lineal 0.9 -> 0.4; c1=c2=1.5; |v| <= 0.2; limites [0,1]"),
    "TLBO": dict(descripcion="fase del profesor generacional (TF en {1,2}) seguida de fase del "
                             "estudiante (companero aleatorio) por generacion; aceptacion voraz"),
    "GA": dict(k_torneo=3, p_cruce=0.9, p_mut=0.15, sigma=0.1, n_elite=1,
               descripcion="torneo k=3; cruce aritmetico (pc=0.9, alfa~U(0,1)); mutacion gaussiana "
                           "(pm=0.15 por gen, sigma=0.1); elitismo=1"),
}


# --------------------------------------------------------------------------- GWO
def gwo(ev: Evaluador, rng: np.random.Generator, N: int, dim: int) -> None:
    X = rng.random((N, dim))
    f = np.array([ev(x) for x in X])
    max_iters = max(1, math.ceil((ev.max - N) / N))
    it = 0
    while True:  # termina por PresupuestoAgotado
        a = max(0.0, 2.0 - 2.0 * (it + 1) / max_iters)  # 2 -> 0
        orden = np.argsort(f, kind="stable")[:3]
        lideres = X[orden].copy()  # alfa, beta, delta (fijos durante la iteracion)
        for i in range(N):
            suma = np.zeros(dim)
            for L in lideres:
                A = 2 * a * rng.random(dim) - a
                C = 2 * rng.random(dim)
                D = np.abs(C * L - X[i])
                suma += L - A * D
            X[i] = np.clip(suma / 3.0, 0.0, 1.0)
            f[i] = ev(X[i])
        it += 1


# --------------------------------------------------------------------------- PSO
def pso(ev: Evaluador, rng: np.random.Generator, N: int, dim: int,
        w_max=0.9, w_min=0.4, c1=1.5, c2=1.5, v_max=0.2) -> None:
    X = rng.random((N, dim))
    V = rng.uniform(-v_max, v_max, (N, dim))
    f = np.array([ev(x) for x in X])
    pbest, pf = X.copy(), f.copy()
    g = int(np.argmin(pf))
    gbest, gf = pbest[g].copy(), pf[g]
    max_iters = max(1, math.ceil((ev.max - N) / N))
    it = 0
    while True:  # termina por PresupuestoAgotado
        w = w_min + (w_max - w_min) * max(0.0, 1.0 - it / max(max_iters - 1, 1))
        for i in range(N):
            r1, r2 = rng.random(dim), rng.random(dim)
            V[i] = w * V[i] + c1 * r1 * (pbest[i] - X[i]) + c2 * r2 * (gbest - X[i])
            V[i] = np.clip(V[i], -v_max, v_max)
            cand = X[i] + V[i]
            V[i][(cand < 0.0) | (cand > 1.0)] = 0.0  # evita velocidad residual contra el borde
            X[i] = np.clip(cand, 0.0, 1.0)
            fi = ev(X[i])
            if fi < pf[i]:  # actualiza pbest
                pbest[i], pf[i] = X[i].copy(), fi
        g = int(np.argmin(pf))  # actualiza gbest al terminar la iteracion
        if pf[g] < gf:
            gbest, gf = pbest[g].copy(), pf[g]
        it += 1


# --------------------------------------------------------------------------- TLBO
def tlbo(ev: Evaluador, rng: np.random.Generator, N: int, dim: int) -> None:
    X = rng.random((N, dim))
    f = np.array([ev(x) for x in X])
    while True:  # termina por PresupuestoAgotado
        # Fase del profesor (generacional): Xnew = X + r (Xbest - TF * Xmedia), TF en {1,2}
        profesor = X[int(np.argmin(f))].copy()
        media = X.mean(axis=0)
        for i in range(N):
            TF = int(rng.integers(1, 3))
            nuevo = np.clip(X[i] + rng.random(dim) * (profesor - TF * media), 0.0, 1.0)
            fn = ev(nuevo)
            if fn < f[i]:
                X[i], f[i] = nuevo, fn
        # Fase del estudiante: interaccion con companero aleatorio j != i
        for i in range(N):
            j = int(rng.integers(0, N - 1))
            j += j >= i
            r = rng.random(dim)
            if f[i] < f[j]:  # minimizacion: X es mejor -> se aleja del companero
                nuevo = X[i] + r * (X[i] - X[j])
            else:  # el companero es mejor -> se acerca
                nuevo = X[i] + r * (X[j] - X[i])
            nuevo = np.clip(nuevo, 0.0, 1.0)
            fn = ev(nuevo)
            if fn < f[i]:
                X[i], f[i] = nuevo, fn


# --------------------------------------------------------------------------- GA
def ga(ev: Evaluador, rng: np.random.Generator, N: int, dim: int,
       k_torneo=3, p_cruce=0.9, p_mut=0.15, sigma=0.1, n_elite=1) -> None:
    X = rng.random((N, dim))
    f = np.array([ev(x) for x in X])

    def torneo() -> np.ndarray:
        cand = rng.integers(0, N, k_torneo)
        return X[cand[np.argmin(f[cand])]]

    while True:  # termina por PresupuestoAgotado
        orden = np.argsort(f, kind="stable")
        elite, f_elite = X[orden[:n_elite]].copy(), f[orden[:n_elite]].copy()  # elitismo
        hijos, f_hijos = [], []
        while len(hijos) < N - n_elite:
            p1, p2 = torneo(), torneo()
            if rng.random() < p_cruce:  # cruzamiento aritmetico completo
                alfa = rng.random()
                c1 = alfa * p1 + (1 - alfa) * p2
                c2 = alfa * p2 + (1 - alfa) * p1
            else:
                c1, c2 = p1.copy(), p2.copy()
            for c in (c1, c2):
                if len(hijos) >= N - n_elite:
                    break
                mut = rng.random(dim) < p_mut  # mutacion gaussiana por gen
                c = c.copy()
                c[mut] += rng.normal(0.0, sigma, int(mut.sum()))
                c = np.clip(c, 0.0, 1.0)
                f_hijos.append(ev(c))  # puede lanzar PresupuestoAgotado
                hijos.append(c)
        X = np.vstack([elite, np.array(hijos)])
        f = np.concatenate([f_elite, np.array(f_hijos)])


ALGORITMOS = {"GWO": gwo, "PSO": pso, "TLBO": tlbo, "GA": ga}


@dataclass
class ResultadoMeta:
    algoritmo: str
    semilla: int
    mejor_distancia: float
    mejor_ruta: list[int]
    evaluaciones: int
    tiempo: float
    historial: np.ndarray  # mejor distancia vs numero de evaluaciones


def ejecutar(nombre: str, inst: Instancia, semilla: int, n_pop: int = 30,
             max_evals: int = 3000) -> ResultadoMeta:
    """Una ejecucion independiente con semilla fija (reproducible)."""
    rng = np.random.default_rng(semilla)
    ev = Evaluador(inst, max_evals)
    kwargs = {k: v for k, v in PARAMS[nombre].items() if k != "descripcion"}
    t0 = time.perf_counter()
    try:
        ALGORITMOS[nombre](ev, rng, n_pop, inst.n_centros, **kwargs)
    except PresupuestoAgotado:
        pass
    dt = time.perf_counter() - t0
    return ResultadoMeta(nombre, semilla, ev.mejor, ev.mejor_ruta, ev.n, dt, ev.historial[: ev.n].copy())
