"""Modulo de busqueda: UCS y A* (con heuristica MST) sobre estados (actual, mascara).

Un estado es (actual, visitados): `visitados` es una mascara de bits (n bits, uno por
centro; el bit k-1 corresponde al centro k). Estado inicial: (0, 0).
Desde (v, m) se generan sucesores a cada centro no visitado u con costo d(v,u). Cuando
la mascara esta completa el unico sucesor es el retorno al almacen (0, mascara_completa).
La meta es (0, mascara_completa), alcanzada SOLO despues de regresar al almacen.
"""
from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field

from .datos import Instancia


@dataclass
class ResultadoBusqueda:
    algoritmo: str
    estado: str  # "optimo" | "inconcluso"
    f_star: float | None = None
    ruta: list[int] = field(default_factory=list)
    expandidos: int = 0
    generados: int = 0
    tiempo: float = 0.0
    motivo: str = ""


def _sucesores(v: int, mascara: int, n: int, completa: int):
    """Genera (u, nueva_mascara) para cada transicion posible desde (v, mascara)."""
    if mascara == completa:
        yield 0, completa  # retorno al almacen
        return
    for u in range(1, n + 1):
        bit = 1 << (u - 1)
        if not mascara & bit:
            yield u, mascara | bit


def mst_prim(nodos: list[int], dist) -> float:
    """Peso total del arbol de expansion minima (Prim, O(k^2)) sobre `nodos`."""
    k = len(nodos)
    if k <= 1:
        return 0.0
    en_arbol = [False] * k
    mejor = [float("inf")] * k
    mejor[0] = 0.0
    total = 0.0
    for _ in range(k):
        i = min((j for j in range(k) if not en_arbol[j]), key=lambda j: mejor[j])
        en_arbol[i] = True
        total += mejor[i]
        for j in range(k):
            if not en_arbol[j]:
                d = dist[nodos[i]][nodos[j]]
                if d < mejor[j]:
                    mejor[j] = d
    return total


def heuristica_mst(v: int, mascara: int, n: int, dist) -> float:
    """h(s): cota inferior del costo pendiente.

    U = centros no visitados.  Si U != vacio:
        h = min_{u in U} d(v,u) + MST(U) + min_{u in U} d(u,0);   si U = vacio: h = d(v,0).
    """
    pendientes = [u for u in range(1, n + 1) if not mascara & (1 << (u - 1))]
    if not pendientes:
        return dist[v][0]
    return (
        min(dist[v][u] for u in pendientes)
        + mst_prim(pendientes, dist)
        + min(dist[u][0] for u in pendientes)
    )


def _buscar(inst: Instancia, usar_heuristica: bool, limite_tiempo: float | None,
            limite_estados: int | None) -> ResultadoBusqueda:
    """Nucleo comun de UCS (h=0) y A* (h=MST). Desempate determinista por contador."""
    nombre = "A*" if usar_heuristica else "UCS"
    n = inst.n_centros
    dist = inst.dist
    completa = (1 << n) - 1
    inicio = (0, 0)
    meta = (0, completa)

    mejor_g = {inicio: 0.0}  # mejor costo conocido por estado
    padre: dict[tuple[int, int], tuple[int, int]] = {}  # predecesores
    contador = 0  # desempate determinista: primero en entrar, primero en salir
    h0 = heuristica_mst(0, 0, n, dist) if usar_heuristica else 0.0
    # entrada = (F, h, contador, g, estado). En UCS h = 0 siempre -> orden por g.
    cola = [(h0, h0, contador, 0.0, inicio)]
    expandidos = generados = 0
    t0 = time.perf_counter()

    while cola:
        F, h, _, g, estado = heapq.heappop(cola)
        if g > mejor_g[estado]:  # entrada obsoleta: ya hay un camino mejor a este estado
            continue
        if estado == meta:
            ruta, e = [], estado
            while e != inicio:
                ruta.append(e[0])
                e = padre[e]
            ruta = ruta[::-1][:-1]  # quitamos el ultimo 0 (retorno)
            return ResultadoBusqueda(nombre, "optimo", g, ruta, expandidos, generados,
                                     time.perf_counter() - t0)
        expandidos += 1
        if limite_tiempo is not None and time.perf_counter() - t0 > limite_tiempo:
            return ResultadoBusqueda(nombre, "inconcluso", None, [], expandidos, generados,
                                     time.perf_counter() - t0, "limite de tiempo")
        if limite_estados is not None and expandidos > limite_estados:
            return ResultadoBusqueda(nombre, "inconcluso", None, [], expandidos, generados,
                                     time.perf_counter() - t0, "limite de estados (memoria)")
        v, mascara = estado
        for u, nueva in _sucesores(v, mascara, n, completa):
            g2 = g + dist[v][u]
            sig = (u, nueva)
            if g2 < mejor_g.get(sig, float("inf")) - 1e-12 * max(1.0, abs(g2)):
                mejor_g[sig] = g2
                padre[sig] = estado
                h2 = heuristica_mst(u, nueva, n, dist) if usar_heuristica else 0.0
                contador += 1
                generados += 1
                heapq.heappush(cola, (g2 + h2, h2, contador, g2, sig))
    return ResultadoBusqueda(nombre, "inconcluso", None, [], expandidos, generados,
                             time.perf_counter() - t0, "cola vacia (sin solucion)")


def ucs(inst: Instancia, limite_tiempo: float | None = None,
        limite_estados: int | None = None) -> ResultadoBusqueda:
    """Busqueda de Costo Uniforme: prioriza por g(s)."""
    return _buscar(inst, False, limite_tiempo, limite_estados)


def a_estrella(inst: Instancia, limite_tiempo: float | None = None,
               limite_estados: int | None = None) -> ResultadoBusqueda:
    """A*: prioriza por F(s) = g(s) + h(s) con h basada en MST."""
    return _buscar(inst, True, limite_tiempo, limite_estados)
