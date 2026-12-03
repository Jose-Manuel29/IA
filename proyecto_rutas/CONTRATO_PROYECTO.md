# Contrato Técnico y Guía de Explicación del Proyecto

**Proyecto:** Optimización Inteligente de Rutas de Distribución (Búsqueda Exacta y Metaheurísticas)  
**Instancia base:** `data/puntos.csv` (1 almacén + 8 centros comunitarios, 9 nodos en $\mathbb{R}^2$)  
**Óptimo global verificado ($f^*$):** `39.589315 km` — ruta `0 → 5 → 4 → 3 → 8 → 2 → 7 → 1 → 6 → 0` (y su inversa equivalente `0 → 6 → 1 → 7 → 2 → 8 → 3 → 4 → 5 → 0`)

---

## 1. Qué es en sí el proyecto (Definición y Contrato Matemático)

El proyecto resuelve un **Problema del Agente Viajero Simétrico con retorno al origen (TSP)** aplicado a logística de distribución: un vehículo parte del **Almacén (nodo 0)**, debe visitar exactamente una vez cada uno de los **8 centros comunitarios (nodos 1 a 8)** y regresar al almacén al finalizar el recorrido, minimizando la distancia total euclidiana.

### 1.1 Datos y modelo matemático
- **Entrada (`data/puntos.csv`):**
  - Nodo `0` (Almacén): `(5, 5)`
  - Nodos `1..8` (Centros 1 a 8): `(2, 8)`, `(8, 9)`, `(12, 6)`, `(10, 2)`, `(6, 1)`, `(1, 3)`, `(4, 11)`, `(13, 10)`
- **Métrica:** distancia euclidiana precalculada en una matriz simétrica $9 \times 9$:
  $$d(i, j) = \sqrt{(x_i - x_j)^2 + (y_i - y_j)^2}$$
- **Espacio de soluciones válidas:** toda permutación $\Pi = (\Pi_1, \dots, \Pi_8)$ de $\{1, 2, 3, 4, 5, 6, 7, 8\}$ (existen $8! = 40\,320$ rutas válidas).
- **Función objetivo ($L$):**
  $$L(\Pi) = d(0, \Pi_1) + \sum_{k=1}^{7} d(\Pi_k, \Pi_{k+1}) + d(\Pi_8, 0)$$

### 1.2 Invariantes garantizados (el "contrato" del software)
1. **Unicidad de la métrica:** todos los algoritmos (UCS, $A^*$, fuerza bruta y las 4 metaheurísticas) operan sobre la misma matriz de distancias y la misma función `longitud_ruta`.
2. **Validación estricta de rutas:** `validar_ruta` rechaza cualquier ruta que no sea una permutación exacta de `1..n` (sin repetir nodos, sin omitir nodos y sin incluir el `0` en la permutación interna).
3. **Consistencia del óptimo global ($f^*$):** UCS y $A^*$ deben entregar exactamente el mismo $f^*$ (dentro de `TOL = 1e-9`), verificado además contra fuerza bruta en `main.py` y en `tests/test_proyecto.py`.
4. **Presupuesto exacto y justo en metaheurísticas:** las 4 metaheurísticas comparten exactamente la misma población (`N = 30`), dimensión (`dim = 8`), semillas (`0..19` con `numpy.random.default_rng`) y límite estricto de `3000` llamadas reales a $L(\Pi)$ (incluyendo las `30` de inicialización).
5. **Revalidación independiente:** cada ruta reportada al final (UCS, $A^*$ y las $4 \times 20 = 80$ corridas metaheurísticas) se revalida y recalcula de forma independiente en `resultados/validacion_rutas.csv`.

---

## 2. Cómo se hizo (Arquitectura e Implementación)

El sistema está dividido en 5 módulos especializados en `src/`, un orquestador (`main.py`) y una suite de pruebas (`tests/test_proyecto.py`):

### 2.1 Módulo de datos (`src/datos.py`)
- `leer_csv`: lee el CSV (`lugar,nodo,x,y`), ordena por índice de nodo y valida que los nodos sean `0..n` consecutivos sin huecos.
- `construir_matriz` / `distancia_euclidiana`: construye la matriz simétrica $9 \times 9$ usando `math.hypot` y la encapsula en el `@dataclass(frozen=True) Instancia` (inmutable).

### 2.2 Módulo de rutas (`src/rutas.py`)
- `validar_ruta` y `longitud_ruta`: validan la permutación de centros y calculan $L(\Pi)$.
- `decodificar(claves)`: implementa **Random-Keys**. Dado un vector continuo $X \in [0, 1]^8$, aplica `np.argsort(claves, kind="stable") + 1`. Los empates en claves se resuelven deterministamente por índice menor.
- `fuerza_bruta`: recorre las $n!$ permutaciones ($40\,320$ para $n=8$) como oráculo independiente de verificación.
- `graficar_ruta`: dibuja el tour cerrado `0 -> ... -> 0` con flechas dirigidas y el almacén diferenciado.

### 2.3 Módulo de búsqueda exacta (`src/busqueda.py`)
Tanto UCS como $A^*$ comparten el núcleo `_buscar` sobre un grafo de estados:
- **Estado:** tupla `(v, mascara)`, donde `v` es el nodo actual y `mascara` es un entero de 8 bits (`1 << (u - 1)` indica que el centro `u` ya fue visitado).
- **Inicio y meta:** inicia en `(0, 0)`. Solo cuando `mascara == (1 << n) - 1` (`255`, todos visitados) `_sucesores` genera la transición final `(0, 255)` de retorno al almacén. La meta es `(0, 255)`.
- **Cola de prioridad (`heapq`) y reapertura:** almacena `(F, h, contador, g, estado)` donde `contador` desempata de manera determinista (FIFO). Se mantiene `mejor_g` y `padre` para descartar entradas obsoletas (`if g > mejor_g[estado]: continue`) y reconstruir la ruta óptima. Permitir reapertura cuando se halla un `g2` menor asegura optimalidad en $A^*$ incluso si la heurística no fuera consistente.
- **UCS (`h = 0`):** expande `1025` estados (`1516` generados) en ~`0.0080 s`.
- **$A^*$ con Heurística MST (`heuristica_mst` + `mst_prim`):**
  - Si el conjunto de centros no visitados $U = \emptyset$, devuelve `d[v][0]`.
  - Si $U \neq \emptyset$, calcula la cota inferior admisible:
    $$h(s) = \min_{u \in U} d(v, u) + \text{MST}(U) + \min_{u \in U} d(u, 0)$$
    donde $\text{MST}(U)$ se calcula con el algoritmo de Prim en $O(|U|^2)$ (`0.0` si $|U| \le 1$).
  - Expande únicamente **`16` estados** (`77` generados) en ~`0.0029 s` (una reducción de **98.4 %** en estados expandidos frente a UCS).

### 2.4 Módulo metaheurístico (`src/metaheuristicas.py`)
- **Control estricto de presupuesto (`Evaluador`):** cada evaluación de aptitud pasa obligatoriamente por `Evaluador.__call__`. El objeto cuenta cada llamada a `L`, registra la mejor distancia acumulada en `historial[0..max_evals-1]` y lanza `PresupuestoAgotado` al llegar al límite (`3000`). Ninguna metaheurística puede pasarse del presupuesto ni contar generaciones como si fueran evaluaciones.
- **Los 4 algoritmos (en $[0, 1]^8$):**
  1. **GWO (`gwo`):** jerarquía de los 3 mejores lobos ($\alpha, \beta, \delta$), parámetro de exploración $a$ decayendo linealmente de `2` a `0`, actualización de posición promedio respecto a los 3 líderes y recorte a `[0, 1]`.
  2. **PSO (`pso`):** peso de inercia lineal `w` de `0.9` a `0.4`, coeficientes `c1 = c2 = 1.5`, velocidad acotada en `[-0.2, 0.2]`, memoria individual `pbest` y global `gbest`, recorte de posición a `[0, 1]` con anulación de la componente de velocidad al chocar con el borde.
  3. **TLBO (`tlbo`):** esquema generacional de 2 fases por iteración y aceptación voraz:
     - *Fase del profesor:* usa el mejor individuo (`profesor`) y la `media` poblacional fija de la generación con factor $T_F \in \{1, 2\}$.
     - *Fase del estudiante:* cada individuo `i` interactúa con un compañero aleatorio $j \ne i$ (se acerca si `j` es mejor, se aleja en dirección `X[i] - X[j]` si `i` es mejor).
  4. **GA (`ga`):** selección por torneo (`k = 3`), cruzamiento aritmético completo (`p_cruce = 0.9`, $\alpha \sim U(0, 1)$), mutación gaussiana por gen (`p_mut = 0.15`, $\sigma = 0.1$), recorte a `[0, 1]` y elitismo (`n_elite = 1`, conservando la aptitud de la élite sin reevaluarla).

### 2.5 Módulo de experimentos y visualización (`src/experimentos.py` y `main.py`)
- Ejecuta las 20 semillas (`0..19`) por algoritmo, verifica `assert r.evaluaciones == max_evals` y calcula: mejor, peor, promedio, desviación estándar, tiempo promedio, `%` de corridas que alcanzan $f^*$ (tolerancia `1e-9`), brecha mejor/promedio `((L - f*) / f*) * 100`, evaluaciones promedio hasta $f^*$ (sobre corridas exitosas) y brecha a las `500` evaluaciones.
- Genera CSVs (`comparacion_final.csv`, `resumen_metaheuristicas.csv`, `corridas_metaheuristicas.csv`, `validacion_rutas.csv`), `busqueda.json`, `resultados.md` y 5 gráficas en `resultados/`.

---

## 3. Cómo se explica (Guía para exposición y defensa técnica)

### 3.1 Mensaje central (en 30 segundos)
> *"Resolvimos un TSP simétrico de 1 almacén y 8 centros ($40\,320$ rutas posibles). Primero garantizamos el óptimo global exacto $f^* = 39.5893\text{ km}$ con UCS y demostramos que $A^*$ con heurística MST encuentra exactamente la misma solución reduciendo los estados expandidos de $1025$ a $16$. Después evaluamos cuatro metaheurísticas continuas (GWO, PSO, TLBO, GA) acopladas al problema discreto mediante Random-Keys bajo un presupuesto idéntico de $3000$ evaluaciones de $L(\Pi)$ y $20$ semillas fijas."*

### 3.2 Puntos clave para responder preguntas difíciles
1. **¿Por qué UCS expande 1025 estados y $A^*$ solo 16?**
   - UCS explora por costo acumulado $g(s)$ a ciegas, expandiendo prácticamente todas las combinaciones parciales cercanas al almacén.
   - $A^*$ suma $h(s)$: el mínimo enlace para entrar a los nodos pendientes $U$, el peso del $\text{MST}(U)$ (cota inferior de recorrer todos los puntos de $U$) y el mínimo enlace para volver a `0`. Como $h(s)$ nunca sobreestima el costo restante (es **admisible**), $A^*$ descarta ramas prometedoras solo en apariencia y va directo hacia el ciclo óptimo.
2. **¿Por qué $A^*$ permite reabrir estados (`mejor_g`)?**
   - Porque la heurística $\min d(v, U) + \text{MST}(U) + \min d(U, 0)$ es admisible pero no necesariamente consistente en todo grafo euclidiano. Al actualizar `mejor_g` y reencolar cuando aparece un camino más corto a `(v, mascara)`, $A^*$ mantiene garantía matemática de optimalidad.
3. **¿Por qué NO es comparable "1025 estados expandidos" con "3000 evaluaciones"?**
   - Un estado expandido en UCS/$A^*$ representa un prefijo parcial `(v, mascara)` dentro de una búsqueda sistemática con memoria exponencial en $n$; en cambio, cada evaluación en una metaheurística evalúa un tour completo $L(\Pi)$ sobre un esquema estocástico de memoria constante $O(N \cdot n)$. Por eso en `resultados.md` la columna *Esfuerzo* explicita la unidad de cada paradigma.
4. **¿Cómo funciona Random-Keys y por qué sirve para las 4 metaheurísticas?**
   - Los operadores de GWO, PSO, TLBO y GA viven en $\mathbb{R}^8$ (`[0, 1]^8`). Si representáramos permutaciones directamente, cada promedio o suma vectorial produciría nodos repetidos o inválidos. Con Random-Keys, los algoritmos operan libremente en `[0, 1]^8` y `argsort` traduce cualquier vector real a una permutación válida de `1..8`, garantizando 100 % de factibilidad sin operadores de reparación.
5. **¿Cómo explicar los resultados experimentales (`resultados/resultados.md`)?**

| Algoritmo | Mejor (km) | Peor (km) | Promedio (km) | % alcanza $f^*$ | Brecha prom. (%) |
|---|---:|---:|---:|---:|---:|
| **TLBO** | 39.5893 | 43.0991 | **40.3498** | **60 %** | **1.9210 %** |
| **GWO** | 39.5893 | 46.1921 | 41.1258 | 40 % | 3.8811 % |
| **GA** | 39.5893 | 48.0474 | 41.1978 | 35 % | 4.0629 % |
| **PSO** | 39.5893 | 51.1900 | 42.9081 | 15 % | 8.3831 % |

   - **Los 4 métodos lograron encontrar $f^*$ al menos una vez** (brecha mejor = `0.00 %`).
   - **TLBO** obtuvo el mejor desempeño global (`60 %` de éxito y `1.92 %` de brecha promedio) gracias al equilibrio entre atracción hacia el profesor y aprendizaje entre pares sin parámetros externos que sintonizar; además converge de forma sostenida (ver `convergencia_comparada.png`) aunque tarda más evaluaciones promedio en alcanzar $f^*$ (`870.75` en corridas exitosas).
   - **GWO** y **GA** convergen más rápido al inicio (brecha a 500 evaluaciones de `4.53 %` y `5.40 %`), pero quedan atrapados con mayor frecuencia en óptimos locales cercanos (como la ruta `39.9950 km`, brecha `1.02 %`).
   - **PSO** presenta la mayor dispersión (`std = 2.84 km`, peor `51.19 km`) porque las velocidades en un hipercubo continuo `[0, 1]^8` tienden a saturar coordenadas en los límites `0` o `1` y a converger prematuramente hacia el primer `gbest` en un paisaje discreto multimodal inducido por `argsort`.

---

## 4. Qué se corrigió y verificó en la auditoría

Durante la auditoría técnica previa a la entrega del proyecto se detectaron y corrigieron los siguientes puntos:

1. **Corrección del control de presupuesto en `GWO` y `PSO` (`src/metaheuristicas.py` → `gwo`, `pso`):**
   - *Antes:* usaban `iteraciones = (ev.max - N) // N`. Con `N=30` y `max_evals=3000` cuadraba (`99` iteraciones), pero ante cualquier presupuesto no múltiplo de `N` por línea de comandos (`--max-evals`), consumían menos evaluaciones y disparaban `AssertionError` en `correr_metaheuristicas`.
   - *Después:* ambos usan `while True:` terminando exactamente por `PresupuestoAgotado` (igual que `TLBO` y `GA`), calculando `max_iters = max(1, math.ceil((ev.max - N) / N))` exclusivamente para el decaimiento lineal de `a` y `w`.
2. **Alineación canónica de `GWO` y `TLBO` (`src/metaheuristicas.py` → `gwo`, `tlbo`, `PARAMS`, `README.md`):**
   - En `gwo`, se alineó la actualización de posiciones al esquema canónico de Mirjalili (`X[i], f[i] = nuevo, fn`) manteniendo la misma tasa de éxito (`40 %`).
   - En `tlbo`, se separó explícitamente la fase del profesor (calculando `profesor` y `media` una vez por generación) de la fase del estudiante posterior (esquema generacional de Rao et al.), mejorando la tasa de éxito a $f^*$ de `50 %` a `60 %`.
   - En `pso`, al recortar posiciones fuera de `[0, 1]` se anula la componente de velocidad en esa dimensión para evitar acumulación contra los bordes del hipercubo.
3. **Tolerancia numérica relativa en `_buscar` (`src/busqueda.py`):**
   - Se reemplazó el umbral absoluto `- 1e-12` por `- 1e-12 * max(1.0, abs(g2))` al comparar `g2 < mejor_g[sig]` para mayor robustez si se prueban instancias con otras escalas de coordenadas.
4. **Ampliación de pruebas unitarias (`tests/test_proyecto.py`):**
   - Se pasaron de 9 a **12 pruebas unitarias** (todas `OK` en `1.956s`), incorporando:
     - `test_heuristica_admisible_estados_intermedios`: valida $h(s) \le h^*(s)$ contra enumeración exacta del resto del tour en estados intermedios.
     - `test_presupuesto_no_multiplo_de_poblacion`: verifica consumo exacto de `100` evaluaciones con `n_pop=30` en los 4 algoritmos.
     - `test_metricas_y_validacion`: prueba `brecha`, `tabla_corridas`, `resumen_metaheuristicas` y `validacion_rutas` de `src/experimentos.py`.
5. **Regeneración completa de artefactos (`python main.py`):**
   - Se re-ejecutó todo el pipeline generando las tablas, `busqueda.json`, `resultados.md` y las 5 gráficas actualizadas en `resultados/`, con `assert valid.valida.all() and valid.coincide.all()` en verde para las 82 rutas evaluadas.
