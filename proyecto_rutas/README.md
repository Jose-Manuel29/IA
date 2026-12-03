# Optimización inteligente de rutas de distribución

UCS, A* (heurística MST) y cuatro metaheurísticas (GWO, PSO, TLBO, GA) para una ruta de
distribución con 1 almacén + 8 centros (problema del agente viajero con coordenadas sintéticas).

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
Requiere Python 3.10+ (probado en 3.13).

## Ejecución

```bash
python main.py                                   # proyecto completo (≈5 s)
python -m unittest discover -s tests -v          # pruebas
python main.py --csv otro.csv --limite-tiempo 60 # extensión: más centros (CSV con lugar,nodo,x,y)
```
Opciones: `--semillas 20`, `--max-evals 3000`, `--pob 30`, `--salida resultados`,
`--limite-tiempo`, `--limite-estados`, `--sin-fuerza-bruta`.

## Estructura

| Archivo | Contenido |
|---|---|
| `data/puntos.csv` | Los 9 puntos (almacén = nodo 0) |
| `src/datos.py` | Lectura del CSV y matriz de distancias 9×9 |
| `src/rutas.py` | Validación de rutas, L(π), decodificación de claves aleatorias, fuerza bruta (verificación), mapa |
| `src/busqueda.py` | UCS y A* sobre estados `(actual, máscara)`; MST con Prim |
| `src/metaheuristicas.py` | GWO, PSO, TLBO, GA y el evaluador que cuenta evaluaciones de L |
| `src/experimentos.py` | 20 ejecuciones, estadísticas, brechas, tablas y gráficas |
| `main.py` | Orquesta todo y guarda en `resultados/` |
| `tests/test_proyecto.py` | Pruebas unitarias |

## Salidas (`resultados/`)

`resultados.md` (tablas), `comparacion_final.csv` (tabla de la sección 8), `resumen_metaheuristicas.csv`,
`corridas_metaheuristicas.csv` (las 80 ejecuciones), `validacion_rutas.csv` (revalidación de cada ruta),
`busqueda.json` (f*, parámetros), y las gráficas `mapa_ruta_optima.png`,
`mapa_mejores_rutas_metaheuristicas.png`, `convergencia_por_metodo.png`,
`convergencia_comparada.png`, `distribucion_distancias.png`.

## Decisiones de diseño

* **f\*** lo obtiene UCS; A\* lo confirma y, además, se verifica por fuerza bruta (8! = 40 320 rutas).
* **Estados:** `(actual, máscara de 8 bits)`; meta = `(0, máscara completa)` solo tras regresar al almacén.
  Desempate determinista: orden de generación (contador). A\* desempata por menor h.
* **A\*** permite reabrir estados si encuentra un mejor g, así que sigue siendo óptimo aunque h no fuera consistente.
* **Metaheurísticas:** claves en [0,1]^8; `argsort` estable (empates por índice). Misma `L(π)` para las cuatro.
  Presupuesto exacto de 3000 evaluaciones (incluye las 30 de la inicialización); se verifica con `assert`.
* **Semillas 0–19** con `numpy.random.default_rng(semilla)`: resultados reproducibles.

## Parámetros propios

| Método | Parámetros |
|---|---|
| GWO | a = 2(1 − iter/max) de 2 a 0; A = 2a·r₁ − a; C = 2r₂; X = (X₁+X₂+X₃)/3; límites [0,1] |
| PSO | w de 0.9 a 0.4 (lineal); c₁ = c₂ = 1.5; \|v\| ≤ 0.2 (cero al recortar); límites [0,1] |
| TLBO | TF ∈ {1,2}; fase del profesor generacional seguida de fase del estudiante; aceptación voraz |
| GA | torneo k = 3; cruce aritmético (pc = 0.9, α ~ U(0,1)); mutación gaussiana (pm = 0.15 por gen, σ = 0.1); elitismo = 1 |
