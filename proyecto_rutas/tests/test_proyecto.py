"""Pruebas basicas: python -m unittest discover -s tests -v   (ejecutar desde la raiz del proyecto)"""
import itertools
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.busqueda import a_estrella, heuristica_mst, mst_prim, ucs  # noqa: E402
from src.datos import leer_csv  # noqa: E402
from src.experimentos import brecha, resumen_metaheuristicas, tabla_corridas, validacion_rutas  # noqa: E402
from src.metaheuristicas import ALGORITMOS, ejecutar  # noqa: E402
from src.rutas import decodificar, fuerza_bruta, longitud_ruta, validar_ruta  # noqa: E402

INST = leer_csv(Path(__file__).resolve().parents[1] / "data" / "puntos.csv")


class TestDatos(unittest.TestCase):
    def test_matriz(self):
        self.assertEqual(len(INST.dist), 9)
        self.assertAlmostEqual(INST.dist[0][1], math.hypot(3, 3))
        for i in range(9):
            self.assertEqual(INST.dist[i][i], 0)
            for j in range(9):
                self.assertAlmostEqual(INST.dist[i][j], INST.dist[j][i])


class TestRutas(unittest.TestCase):
    def test_validacion(self):
        validar_ruta([1, 2, 3, 4, 5, 6, 7, 8], INST)
        for mala in ([1, 2, 3], [1, 1, 2, 3, 4, 5, 6, 7], [0, 1, 2, 3, 4, 5, 6, 7], [1, 2, 3, 4, 5, 6, 7, 9]):
            with self.assertRaises(ValueError):
                validar_ruta(mala, INST)

    def test_longitud_manual(self):
        r = [1, 2, 3, 4, 5, 6, 7, 8]
        esperado = INST.dist[0][1] + sum(INST.dist[a][b] for a, b in zip(r, r[1:])) + INST.dist[8][0]
        self.assertAlmostEqual(longitud_ruta(r, INST), esperado)

    def test_decodificacion_y_empates(self):
        self.assertEqual(decodificar(np.array([.9, .1, .5, .3, .7, .2, .8, .4])), [2, 6, 4, 8, 3, 5, 7, 1])
        self.assertEqual(decodificar(np.array([.5] * 8)), [1, 2, 3, 4, 5, 6, 7, 8])  # empates por indice


class TestBusqueda(unittest.TestCase):
    def test_ucs_astar_fuerza_bruta(self):
        u, a = ucs(INST), a_estrella(INST)
        fb, _ = fuerza_bruta(INST)
        self.assertAlmostEqual(u.f_star, fb, places=9)
        self.assertAlmostEqual(a.f_star, fb, places=9)
        self.assertAlmostEqual(longitud_ruta(u.ruta, INST), u.f_star, places=9)
        self.assertAlmostEqual(longitud_ruta(a.ruta, INST), a.f_star, places=9)
        self.assertLess(a.expandidos, u.expandidos)  # la heuristica reduce el esfuerzo

    def test_mst(self):
        self.assertEqual(mst_prim([], INST.dist), 0.0)
        self.assertEqual(mst_prim([3], INST.dist), 0.0)
        self.assertAlmostEqual(mst_prim([1, 2], INST.dist), INST.dist[1][2])

    def test_heuristica_admisible_en_inicio(self):
        self.assertLessEqual(heuristica_mst(0, 0, 8, INST.dist), ucs(INST).f_star + 1e-9)

    def test_heuristica_admisible_estados_intermedios(self):
        d = INST.dist
        casos = [
            (1, 1 << 0),
            (3, (1 << 0) | (1 << 2) | (1 << 4)),
            (6, (1 << 1) | (1 << 3) | (1 << 5) | (1 << 6) | (1 << 7)),
            (8, (1 << 8) - 1),
        ]
        for v, mascara in casos:
            pendientes = [u for u in range(1, 9) if not mascara & (1 << (u - 1))]
            if not pendientes:
                opt_restante = d[v][0]
            else:
                opt_restante = min(
                    d[v][p[0]] + sum(d[a][b] for a, b in zip(p, p[1:])) + d[p[-1]][0]
                    for p in itertools.permutations(pendientes)
                )
            self.assertLessEqual(heuristica_mst(v, mascara, 8, d), opt_restante + 1e-9)

    def test_inconcluso(self):
        self.assertEqual(ucs(INST, limite_estados=5).estado, "inconcluso")


class TestMetaheuristicas(unittest.TestCase):
    def test_presupuesto_exacto_y_reproducible(self):
        for nombre in ALGORITMOS:
            r1, r2 = ejecutar(nombre, INST, 3), ejecutar(nombre, INST, 3)
            self.assertEqual(r1.evaluaciones, 3000, nombre)
            self.assertEqual(r1.mejor_distancia, r2.mejor_distancia, nombre)
            self.assertAlmostEqual(longitud_ruta(r1.mejor_ruta, INST), r1.mejor_distancia, places=9)
            self.assertTrue(np.all(np.diff(r1.historial) <= 0))  # mejor-hasta-ahora no empeora

    def test_presupuesto_no_multiplo_de_poblacion(self):
        for nombre in ALGORITMOS:
            r = ejecutar(nombre, INST, 0, n_pop=30, max_evals=100)
            self.assertEqual(r.evaluaciones, 100, nombre)
            self.assertEqual(len(r.historial), 100, nombre)


class TestExperimentos(unittest.TestCase):
    def test_metricas_y_validacion(self):
        r_ucs = ucs(INST)
        corridas = [ejecutar(nombre, INST, s, n_pop=10, max_evals=50) for nombre in ALGORITMOS for s in range(2)]
        df = tabla_corridas(corridas, r_ucs.f_star)
        self.assertEqual(len(df), 8)
        self.assertAlmostEqual(brecha(r_ucs.f_star * 1.1, r_ucs.f_star), 10.0)
        res = resumen_metaheuristicas(df, r_ucs.f_star)
        self.assertEqual(list(res["Algoritmo"]), list(ALGORITMOS))
        val = validacion_rutas(INST, [r_ucs], corridas)
        self.assertTrue(val.valida.all())
        self.assertTrue(val.coincide.all())


if __name__ == "__main__":
    unittest.main()
