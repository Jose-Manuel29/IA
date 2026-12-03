"""Modulo de rutas: validacion, calculo de L(pi), decodificacion y grafica."""
from __future__ import annotations

import itertools
from typing import Sequence

import numpy as np

from .datos import Instancia


def validar_ruta(ruta: Sequence[int], inst: Instancia) -> None:
    """Una ruta valida es una permutacion de los centros 1..n (sin el almacen)."""
    esperado = list(range(1, inst.n_centros + 1))
    if sorted(ruta) != esperado:
        raise ValueError(
            f"Ruta invalida {list(ruta)}: debe ser permutacion de {esperado} (cada centro una vez)"
        )


def longitud_ruta(ruta: Sequence[int], inst: Instancia) -> float:
    """L(pi) = d(0,p1) + sum d(pk,pk+1) + d(pn,0)."""
    validar_ruta(ruta, inst)
    d = inst.dist
    total = d[0][ruta[0]]
    for a, b in zip(ruta, ruta[1:]):
        total += d[a][b]
    return total + d[ruta[-1]][0]


def decodificar(claves: np.ndarray) -> list[int]:
    """Claves aleatorias -> permutacion de centros 1..n.

    Se ordenan los indices de menor a mayor clave; los empates se resuelven por
    indice (argsort estable). El indice i (0-based) corresponde al centro i+1.
    """
    return [int(i) + 1 for i in np.argsort(claves, kind="stable")]


def fuerza_bruta(inst: Instancia) -> tuple[float, tuple[int, ...]]:
    """Verificacion independiente: revisa las n! permutaciones (solo n pequeno)."""
    if inst.n_centros > 10:
        raise ValueError("La fuerza bruta solo se usa para n <= 10")
    mejor, mejor_p = float("inf"), ()
    for p in itertools.permutations(range(1, inst.n_centros + 1)):
        v = longitud_ruta(p, inst)
        if v < mejor:
            mejor, mejor_p = v, p
    return mejor, mejor_p


def graficar_ruta(ax, ruta: Sequence[int], inst: Instancia, titulo: str = "", color="tab:blue") -> None:
    """Dibuja la ruta cerrada 0 -> pi -> 0 sobre un eje de matplotlib."""
    camino = [0, *ruta, 0]
    xs = [inst.coords[i][0] for i in camino]
    ys = [inst.coords[i][1] for i in camino]
    ax.plot(xs, ys, "-", color=color, lw=1.6, zorder=1)
    for a, b in zip(camino, camino[1:]):
        ax.annotate(
            "", xy=(inst.coords[b][0], inst.coords[b][1]), xytext=(inst.coords[a][0], inst.coords[a][1]),
            arrowprops=dict(arrowstyle="->", color=color, lw=1.4), zorder=1,
        )
    for i, (x, y) in enumerate(inst.coords):
        if i == 0:
            ax.scatter(x, y, marker="s", s=110, color="crimson", zorder=3)
            ax.annotate("Almacén", (x, y), textcoords="offset points", xytext=(7, 7), fontsize=8, weight="bold")
        else:
            ax.scatter(x, y, s=60, color="black", zorder=3)
            ax.annotate(str(i), (x, y), textcoords="offset points", xytext=(6, 6), fontsize=9)
    ax.set_title(titulo, fontsize=10)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
