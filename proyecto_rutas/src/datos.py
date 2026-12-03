"""Modulo de datos: lectura del CSV y matriz de distancias."""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Instancia:
    """Conjunto de puntos (nodo 0 = almacen) y su matriz de distancias."""

    nombres: tuple[str, ...]
    coords: tuple[tuple[float, float], ...]
    dist: tuple[tuple[float, ...], ...]

    @property
    def n_centros(self) -> int:
        """Numero de centros comunitarios (sin contar el almacen)."""
        return len(self.coords) - 1


def distancia_euclidiana(a: tuple[float, float], b: tuple[float, float]) -> float:
    """d(i,j) = sqrt((xi-xj)^2 + (yi-yj)^2)."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def construir_matriz(coords) -> tuple[tuple[float, ...], ...]:
    """Matriz simetrica (n+1)x(n+1) de distancias euclidianas."""
    n = len(coords)
    return tuple(
        tuple(distancia_euclidiana(coords[i], coords[j]) for j in range(n))
        for i in range(n)
    )


def leer_csv(ruta: str | Path) -> Instancia:
    """Lee el CSV (lugar,nodo,x,y) y valida que los nodos sean 0..n consecutivos."""
    filas = []
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            filas.append((int(fila["nodo"]), fila["lugar"], float(fila["x"]), float(fila["y"])))
    filas.sort(key=lambda t: t[0])
    nodos = [t[0] for t in filas]
    if nodos != list(range(len(filas))):
        raise ValueError(f"Los nodos deben ser 0..{len(filas) - 1} sin huecos; se leyo {nodos}")
    if len(filas) < 3:
        raise ValueError("Se necesitan al menos el almacen y 2 centros")
    nombres = tuple(t[1] for t in filas)
    coords = tuple((t[2], t[3]) for t in filas)
    return Instancia(nombres, coords, construir_matriz(coords))
