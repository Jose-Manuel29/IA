"""Punto de entrada: ejecuta todo el proyecto (UCS, A*, GWO, PSO, TLBO, GA) y guarda resultados.

Uso:  python main.py                (valores del proyecto: 20 semillas 0-19, 3000 evals, pob 30)
      python main.py --csv otro.csv --limite-tiempo 60      (extension con mas centros)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.busqueda import a_estrella, ucs
from src.datos import leer_csv
from src.experimentos import (a_markdown, comparacion_final, correr_metaheuristicas, grafica_cajas,
                              grafica_convergencia, grafica_convergencia_comparada, grafica_mejores_rutas,
                              grafica_ruta_optima, resumen_metaheuristicas, tabla_corridas, validacion_rutas)
from src.metaheuristicas import PARAMS
from src.rutas import fuerza_bruta, longitud_ruta

TOL = 1e-9


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default="data/puntos.csv", help="CSV con lugar,nodo,x,y (nodo 0 = almacen)")
    ap.add_argument("--salida", default="resultados", help="carpeta de salida")
    ap.add_argument("--semillas", type=int, default=20, help="numero de ejecuciones (semillas 0..n-1)")
    ap.add_argument("--max-evals", type=int, default=3000, help="maximo de evaluaciones de L por ejecucion")
    ap.add_argument("--pob", type=int, default=30, help="tamano de poblacion")
    ap.add_argument("--limite-tiempo", type=float, default=None, help="segundos maximos para UCS/A*")
    ap.add_argument("--limite-estados", type=int, default=None, help="estados expandidos maximos para UCS/A*")
    ap.add_argument("--sin-fuerza-bruta", action="store_true", help="omite la verificacion con n! permutaciones")
    args = ap.parse_args()

    out = Path(args.salida)
    out.mkdir(parents=True, exist_ok=True)
    inst = leer_csv(args.csv)
    print(f"Instancia: {inst.n_centros} centros + almacen  (matriz {len(inst.dist)}x{len(inst.dist)})")

    # ---------------- Fases I y II: busqueda exacta
    print("\n[Fase I] UCS ...")
    r_ucs = ucs(inst, args.limite_tiempo, args.limite_estados)
    print("[Fase II] A* con heuristica MST ...")
    r_astar = a_estrella(inst, args.limite_tiempo, args.limite_estados)
    for r in (r_ucs, r_astar):
        if r.estado == "optimo":
            print(f"  {r.algoritmo:<4} f*={r.f_star:.6f} km  ruta=0 {' '.join(map(str, r.ruta))} 0  "
                  f"expandidos={r.expandidos}  tiempo={r.tiempo:.4f}s")
        else:
            print(f"  {r.algoritmo:<4} EJECUCION INCONCLUSA ({r.motivo}) tras {r.expandidos} estados; "
                  f"no se atribuye solucion optima")
    if r_ucs.estado != "optimo":
        print("\nUCS no concluyo: no hay f* verificable, se omiten las metaheuristicas con brecha.")
        return

    f_star = r_ucs.f_star
    # Verificaciones de f*
    if r_astar.estado == "optimo":
        assert abs(r_astar.f_star - f_star) <= TOL, "UCS y A* NO coinciden"
        print(f"  Verificacion: UCS y A* coinciden (|dif| = {abs(r_astar.f_star - f_star):.2e})")
    assert abs(longitud_ruta(r_ucs.ruta, inst) - f_star) <= TOL
    fb = None
    if not args.sin_fuerza_bruta and inst.n_centros <= 9:
        fb, fb_ruta = fuerza_bruta(inst)
        assert abs(fb - f_star) <= TOL, "La fuerza bruta no coincide con UCS"
        print(f"  Verificacion extra: fuerza bruta sobre {__import__('math').factorial(inst.n_centros)} "
              f"permutaciones da {fb:.6f} km (coincide)")

    # ---------------- Fase III: metaheuristicas
    print(f"\n[Fase III] {args.semillas} ejecuciones x 4 metaheuristicas "
          f"(pob={args.pob}, max {args.max_evals} evaluaciones)")
    corridas = correr_metaheuristicas(inst, range(args.semillas), args.pob, args.max_evals)

    # ---------------- Fase IV: comparacion
    df = tabla_corridas(corridas, f_star)
    resumen = resumen_metaheuristicas(df, f_star)
    comp = comparacion_final(r_ucs, r_astar, resumen, f_star)
    valid = validacion_rutas(inst, [r for r in (r_ucs, r_astar) if r.estado == "optimo"], corridas)
    assert valid.valida.all() and valid.coincide.all(), "Hay rutas invalidas o con L distinta"

    df.to_csv(out / "corridas_metaheuristicas.csv", index=False)
    resumen.to_csv(out / "resumen_metaheuristicas.csv", index=False)
    comp.to_csv(out / "comparacion_final.csv", index=False)
    valid.to_csv(out / "validacion_rutas.csv", index=False)
    with open(out / "busqueda.json", "w", encoding="utf-8") as f:
        json.dump({"f_star": f_star, "ucs": r_ucs.__dict__, "a_estrella": r_astar.__dict__,
                   "parametros_metaheuristicas": PARAMS, "semillas": list(range(args.semillas)),
                   "poblacion": args.pob, "max_evaluaciones": args.max_evals}, f, indent=2, ensure_ascii=False)

    grafica_ruta_optima(inst, r_ucs, out / "mapa_ruta_optima.png")
    grafica_mejores_rutas(inst, corridas, f_star, out / "mapa_mejores_rutas_metaheuristicas.png")
    grafica_convergencia(corridas, f_star, out / "convergencia_por_metodo.png")
    grafica_convergencia_comparada(corridas, f_star, out / "convergencia_comparada.png")
    grafica_cajas(df, f_star, out / "distribucion_distancias.png")

    reporte = [
        f"# Resultados\n\n**f\\* = {f_star:.6f} km**  — ruta óptima: 0 → {' → '.join(map(str, r_ucs.ruta))} → 0\n",
        "## Comparación (sección 8)\n\nNota: *estados expandidos* y *evaluaciones de aptitud* NO son la misma medida.\n",
        a_markdown(comp), "\n## Detalle de las metaheurísticas (20 ejecuciones)\n", a_markdown(resumen),
    ]
    (out / "resultados.md").write_text("\n".join(reporte), encoding="utf-8")

    print("\n=== COMPARACION ===")
    print(comp.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print("\n=== METAHEURISTICAS ===")
    print(resumen.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print(f"\nArchivos guardados en: {out.resolve()}")


if __name__ == "__main__":
    main()
