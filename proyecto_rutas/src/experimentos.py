"""Modulo de experimentos: corridas, estadisticas, tablas y graficas."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .busqueda import ResultadoBusqueda
from .datos import Instancia
from .metaheuristicas import ALGORITMOS, ResultadoMeta, ejecutar
from .rutas import graficar_ruta, longitud_ruta, validar_ruta

TOL = 1e-9  # tolerancia numerica para "alcanzo f*"
COLORES = {"UCS": "tab:blue", "A*": "tab:cyan", "GWO": "tab:green", "PSO": "tab:orange",
           "TLBO": "tab:purple", "GA": "tab:red"}
CHECKPOINT = 500  # evaluaciones para medir "que tan rapido se acerca"


def correr_metaheuristicas(inst: Instancia, semillas, n_pop: int, max_evals: int,
                           verbose: bool = True) -> list[ResultadoMeta]:
    """20 ejecuciones (una por semilla) de cada metaheuristica con el mismo presupuesto."""
    corridas = []
    for nombre in ALGORITMOS:
        for s in semillas:
            r = ejecutar(nombre, inst, s, n_pop, max_evals)
            assert r.evaluaciones == max_evals, f"{nombre} uso {r.evaluaciones} evaluaciones"
            corridas.append(r)
        if verbose:
            d = [r.mejor_distancia for r in corridas if r.algoritmo == nombre]
            print(f"  {nombre:<5} listo: mejor={min(d):.4f}  promedio={np.mean(d):.4f}")
    return corridas


def brecha(valor: float, f_star: float) -> float:
    """Brecha de optimalidad (%) = (L - f*) / f* * 100."""
    return (valor - f_star) / f_star * 100.0


def tabla_corridas(corridas: list[ResultadoMeta], f_star: float) -> pd.DataFrame:
    return pd.DataFrame([
        dict(algoritmo=r.algoritmo, semilla=r.semilla, distancia=r.mejor_distancia,
             brecha_pct=brecha(r.mejor_distancia, f_star), alcanza_f_star=abs(r.mejor_distancia - f_star) <= TOL,
             evaluaciones=r.evaluaciones, tiempo_s=r.tiempo, ruta=" ".join(map(str, r.mejor_ruta)),
             evals_hasta_f_star=(int(np.argmax(r.historial <= f_star + TOL)) + 1
                                 if r.historial.min() <= f_star + TOL else np.nan),
             dist_a_500_evals=r.historial[min(CHECKPOINT, len(r.historial)) - 1])
        for r in corridas
    ])


def resumen_metaheuristicas(df: pd.DataFrame, f_star: float) -> pd.DataFrame:
    filas = []
    for nombre, g in df.groupby("algoritmo", sort=False):
        filas.append({
            "Algoritmo": nombre,
            "Mejor distancia (km)": g.distancia.min(),
            "Peor distancia (km)": g.distancia.max(),
            "Promedio (km)": g.distancia.mean(),
            "Desv. est. (km)": g.distancia.std(ddof=1),
            "Tiempo prom. (s)": g.tiempo_s.mean(),
            "% ejecuciones que alcanzan f*": 100.0 * g.alcanza_f_star.mean(),
            "Brecha mejor (%)": brecha(g.distancia.min(), f_star),
            "Brecha promedio (%)": brecha(g.distancia.mean(), f_star),
            "Evals prom. hasta f*": g.evals_hasta_f_star.mean(),
            f"Brecha prom. a {CHECKPOINT} evals (%)": brecha(g.dist_a_500_evals.mean(), f_star),
            "Esfuerzo (evaluaciones/ejec.)": int(g.evaluaciones.iloc[0]),
        })
    return pd.DataFrame(filas)


def comparacion_final(ucs: ResultadoBusqueda, astar: ResultadoBusqueda, resumen: pd.DataFrame,
                      f_star: float) -> pd.DataFrame:
    """Tabla de la seccion 8. El esfuerzo NO es comparable entre busqueda y metaheuristicas."""
    filas = []
    for r in (ucs, astar):
        filas.append({"Algoritmo": r.algoritmo, "Mejor distancia (km)": r.f_star, "Promedio (km)": "—",
                      "Brecha mejor (%)": brecha(r.f_star, f_star), "Tiempo (s)": r.tiempo,
                      "Esfuerzo": f"{r.expandidos} estados expandidos"})
    for _, m in resumen.iterrows():
        filas.append({"Algoritmo": m["Algoritmo"], "Mejor distancia (km)": m["Mejor distancia (km)"],
                      "Promedio (km)": round(m["Promedio (km)"], 4), "Brecha mejor (%)": m["Brecha mejor (%)"],
                      "Tiempo (s)": m["Tiempo prom. (s)"],
                      "Esfuerzo": f"{m['Esfuerzo (evaluaciones/ejec.)']} evaluaciones"})
    return pd.DataFrame(filas)


def validacion_rutas(inst: Instancia, busquedas: list[ResultadoBusqueda],
                     corridas: list[ResultadoMeta]) -> pd.DataFrame:
    """Revalida cada ruta reportada y recalcula L(pi) de forma independiente."""
    filas = []
    items = [(r.algoritmo, "", r.ruta, r.f_star) for r in busquedas] + \
            [(r.algoritmo, r.semilla, r.mejor_ruta, r.mejor_distancia) for r in corridas]
    for alg, semilla, ruta, reportada in items:
        try:
            validar_ruta(ruta, inst)
            valida, recalculada = True, longitud_ruta(ruta, inst)
        except ValueError:
            valida, recalculada = False, np.nan
        filas.append(dict(algoritmo=alg, semilla=semilla, ruta="0 " + " ".join(map(str, ruta)) + " 0",
                          valida=valida, L_recalculada=recalculada, L_reportada=reportada,
                          coincide=bool(valida and abs(recalculada - reportada) <= TOL)))
    return pd.DataFrame(filas)


def a_markdown(df: pd.DataFrame, decimales: int = 4) -> str:
    """Tabla en markdown sin depender de 'tabulate'."""
    def fmt(v):
        if isinstance(v, (float, np.floating)):
            return "—" if np.isnan(v) else f"{v:.{decimales}f}"
        return str(v)
    cab = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    cuerpo = ["| " + " | ".join(fmt(v) for v in fila) + " |" for fila in df.itertuples(index=False)]
    return "\n".join([cab, sep, *cuerpo])


# ------------------------------------------------------------------------------ graficas
def grafica_ruta_optima(inst: Instancia, ucs: ResultadoBusqueda, ruta_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 6))
    graficar_ruta(ax, ucs.ruta, inst, f"Ruta óptima (UCS = A*): f* = {ucs.f_star:.4f} km\n"
                  f"0 → {' → '.join(map(str, ucs.ruta))} → 0", COLORES["UCS"])
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=160)
    plt.close(fig)


def grafica_mejores_rutas(inst: Instancia, corridas: list[ResultadoMeta], f_star: float,
                          ruta_png: Path) -> None:
    fig, axs = plt.subplots(2, 2, figsize=(11, 10))
    for ax, nombre in zip(axs.ravel(), ALGORITMOS):
        mejor = min((r for r in corridas if r.algoritmo == nombre), key=lambda r: (r.mejor_distancia, r.semilla))
        graficar_ruta(ax, mejor.mejor_ruta, inst,
                      f"{nombre} – mejor ejecución (semilla {mejor.semilla}): {mejor.mejor_distancia:.4f} km "
                      f"(brecha {brecha(mejor.mejor_distancia, f_star):.2f} %)", COLORES[nombre])
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=140)
    plt.close(fig)


def _matriz_historiales(corridas: list[ResultadoMeta], nombre: str) -> np.ndarray:
    return np.vstack([r.historial for r in corridas if r.algoritmo == nombre])


def grafica_convergencia(corridas: list[ResultadoMeta], f_star: float, ruta_png: Path) -> None:
    """Un panel por metaheuristica: 20 corridas (tenue), promedio (grueso) y linea en f*."""
    fig, axs = plt.subplots(2, 2, figsize=(11, 8), sharex=True, sharey=True)
    for ax, nombre in zip(axs.ravel(), ALGORITMOS):
        H = _matriz_historiales(corridas, nombre)
        x = np.arange(1, H.shape[1] + 1)
        for h in H:
            ax.plot(x, h, color=COLORES[nombre], alpha=0.18, lw=0.8)
        ax.plot(x, H.mean(axis=0), color=COLORES[nombre], lw=2.2, label="promedio de 20 ejecuciones")
        ax.axhline(f_star, color="black", ls="--", lw=1.2, label=f"f* = {f_star:.4f}")
        ax.set_title(nombre)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    for ax in axs[1]:
        ax.set_xlabel("Número de evaluaciones de L")
    for ax in axs[:, 0]:
        ax.set_ylabel("Mejor distancia (km)")
    fig.suptitle("Convergencia: mejor distancia vs. evaluaciones")
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=140)
    plt.close(fig)


def grafica_convergencia_comparada(corridas: list[ResultadoMeta], f_star: float, ruta_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5.2))
    for nombre in ALGORITMOS:
        H = _matriz_historiales(corridas, nombre)
        ax.plot(np.arange(1, H.shape[1] + 1), H.mean(axis=0), color=COLORES[nombre], lw=2, label=nombre)
    ax.axhline(f_star, color="black", ls="--", lw=1.2, label=f"f* = {f_star:.4f}")
    ax.set_xlabel("Número de evaluaciones de L")
    ax.set_ylabel("Mejor distancia promedio (km)")
    ax.set_title("Comparación de convergencia (promedio de 20 ejecuciones)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=140)
    plt.close(fig)


def grafica_cajas(df: pd.DataFrame, f_star: float, ruta_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 5))
    datos = [df[df.algoritmo == a].distancia.values for a in ALGORITMOS]
    bp = ax.boxplot(datos, tick_labels=list(ALGORITMOS), patch_artist=True)
    for caja, a in zip(bp["boxes"], ALGORITMOS):
        caja.set_facecolor(COLORES[a])
        caja.set_alpha(0.55)
    ax.axhline(f_star, color="black", ls="--", lw=1.2, label=f"f* = {f_star:.4f}")
    ax.set_ylabel("Distancia final (km)")
    ax.set_title("Distribución de la distancia final (20 ejecuciones)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=140)
    plt.close(fig)
