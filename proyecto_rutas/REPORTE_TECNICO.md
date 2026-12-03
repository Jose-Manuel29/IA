# Reporte Técnico del Proyecto Final: Optimización Inteligente de Rutas de Distribución

**Documento maestro:** Contiene (1) la auditoría formal de cumplimiento de los **Entregables (Sección 9)** del proyecto, y (2) el **Reporte Técnico completo** redactado conforme a las secciones exigidas por la rúbrica (*problema, modelo, diseño, implementación, experimentos, resultados y conclusiones*), listo para imprimirse o exportarse a PDF/Word (extensión estimada de 9 a 11 páginas al renderizar con gráficas).

---

## PARTE I. Verificación de Cumplimiento de Entregables (Sección 9)

| Entregable requerido (Sección 9) | Estado | Evidencia exacta en el repositorio |
|---|---|---|
| **1. Código Python organizado y ejecutable, con instrucciones de instalación y ejecución** | **Cumple 100 %** | Módulos en `src/` (`datos.py`, `rutas.py`, `busqueda.py`, `metaheuristicas.py`, `experimentos.py`), punto de entrada `main.py`, dependencias en `requirements.txt`, instrucciones en `README.md` y contrato técnico en `CONTRATO_PROYECTO.md`. Suite de 12 pruebas en `tests/test_proyecto.py` pasando (`OK`). |
| **2. Archivo CSV con los nueve puntos y validación de rutas** | **Cumple 100 %** | `data/puntos.csv` (9 nodos: Almacén `0` + Centros `1..8`). Validación estricta en `src/rutas.py` (`validar_ruta`) y revalidación independiente de las 82 rutas generadas (UCS, $A^*$ y 80 corridas metaheurísticas) en `resultados/validacion_rutas.csv` (`valida=True`, `coincide=True` en el 100 % de los casos). |
| **3. Reporte técnico de 8 a 12 páginas (problema, modelo, diseño, implementación, experimentos, resultados y conclusiones)** | **Cumple (Parte II de este documento)** | Incluido íntegro en la **Parte II** de este archivo (`REPORTE_TECNICO.md`), con ecuaciones, tablas exactas y referencias a las 5 gráficas PNG en `resultados/` listas para exportar a PDF/Word. |
| **4. Tablas y gráficas comparativas, valor numérico $f^*$, ruta óptima y brechas de optimalidad** | **Cumple 100 %** | `resultados/resultados.md`, `resultados/busqueda.json`, `resultados/comparacion_final.csv`, `resultados/resumen_metaheuristicas.csv`, `resultados/corridas_metaheuristicas.csv` y las 5 gráficas: `mapa_ruta_optima.png`, `mapa_mejores_rutas_metaheuristicas.png`, `convergencia_por_metodo.png`, `convergencia_comparada.png` y `distribucion_distancias.png`. |
| **5. Presentación oral de 12 minutos y demostración funcional de 5 minutos** | **Insumos listos / Guion incluido** | La demo en vivo está lista (`python main.py` + `python -m unittest discover -s tests -v`). En el **Anexo B** se incluye la estructura de diapositivas (12 min) y el guion de la demo (5 min). |

---

## PARTE II. Reporte Técnico Formal

### Resumen Ejecutivo

Este trabajo aborda el diseño, implementación y evaluación experimental de algoritmos exactos de búsqueda en espacio de estados (**UCS** y **$A^*$ con heurística de Árbol de Expansión Mínima**) y cuatro metaheurísticas poblacionales (**GWO, PSO, TLBO y GA**) acopladas mediante codificación **Random-Keys** para resolver un problema de ruteo logístico modelado como **Problema del Agente Viajero Simétrico (TSP)** con retorno al origen.

Sobre la instancia sintética de 9 nodos (1 almacén central y 8 centros comunitarios), tanto UCS como $A^*$ encontraron el mismo óptimo global verificado por enumeración exhaustiva ($8! = 40\,320$ permutaciones): **$f^* = 39.589315\text{ km}$**, correspondiente a la ruta `0 → 5 → 4 → 3 → 8 → 2 → 7 → 1 → 6 → 0` (y su recorrido inverso simétrico). Gracias a la heurística admisible basada en el algoritmo de Prim, $A^*$ redujo los estados expandidos de **1,025 (UCS)** a **16 ($A^*$)**, logrando una reducción del **98.44 %** en esfuerzo de expansión.

En la fase metaheurística, bajo un presupuesto estricto de **3,000 evaluaciones de la función objetivo $L(\Pi)$** por corrida, población $N = 30$ y **20 ejecuciones independientes** (semillas `0` a `19`), los cuatro algoritmos alcanzaron $f^*$ al menos una vez (brecha del mejor caso = `0.00 %`). **TLBO** obtuvo el mejor desempeño global promedio (**40.3498 km**, brecha promedio de **1.9210 %** y **60 %** de corridas exitosas), seguido por **GWO** (**41.1258 km**, **40 %**), **GA** (**41.1978 km**, **35 %**) y **PSO** (**42.9081 km**, **15 %**).

---

### 1. Planteamiento del Problema

En operaciones de distribución urbana y logística humanitaria, un vehículo parte desde un almacén central, debe abastecer una lista fija de centros comunitarios visitando cada uno exactamente una vez y regresar al almacén al concluir la jornada. Minimizar la distancia total recorrida reduce consumo de combustible, tiempo de traslado y costos operativos.

La instancia del problema está compuesta por **9 ubicaciones** en el plano euclidiano bidimensional (en kilómetros), almacenadas en `data/puntos.csv`:

| Nodo | Lugar | Coordenada $x$ (km) | Coordenada $y$ (km) | Rol |
|---:|---|---:|---:|---|
| `0` | Almacén | 5 | 5 | Origen y retorno obligatorio |
| `1` | Centro 1 | 2 | 8 | Punto de entrega |
| `2` | Centro 2 | 8 | 9 | Punto de entrega |
| `3` | Centro 3 | 12 | 6 | Punto de entrega |
| `4` | Centro 4 | 10 | 2 | Punto de entrega |
| `5` | Centro 5 | 6 | 1 | Punto de entrega |
| `6` | Centro 6 | 1 | 3 | Punto de entrega |
| `7` | Centro 7 | 4 | 11 | Punto de entrega |
| `8` | Centro 8 | 13 | 10 | Punto de entrega |

Aunque para $n = 8$ centros el número total de permutaciones es $8! = 40\,320$ (lo cual permite verificar el óptimo global de forma exacta), el problema es **NP-duro** en el caso general ($n!$ crece superexponencialmente). Por ello, resulta fundamental comparar métodos exactos (garantía de optimalidad con costo exponencial en memoria/tiempo) frente a metaheurísticas estocásticas (costo polinomial por iteración con soluciones aproximadas de alta calidad).

---

### 2. Modelo Matemático

Sea $G = (V, E)$ un grafo completo, no dirigido y ponderado, donde el conjunto de vértices es $V = \{0, 1, \dots, n\}$ con $n = 8$. El vértice $0$ representa el almacén y el conjunto de centros a visitar es $C = \{1, 2, \dots, 8\}$.

#### 2.1 Métrica de distancia
Para cualquier par de nodos $i, j \in V$ con coordenadas $(x_i, y_i)$ y $(x_j, y_j)$, la distancia euclidiana se define como:

$$d(i, j) = \sqrt{(x_i - x_j)^2 + (y_i - y_j)^2}$$

Esta métrica es simétrica ($d(i, j) = d(j, i)$), no negativa ($d(i, i) = 0$) y satisface la desigualdad triangular. Todas las distancias se precalculan en una matriz simétrica $D \in \mathbb{R}^{9 \times 9}$.

#### 2.2 Espacio de decisiones y función objetivo
Una solución válida se representa como una permutación $\Pi = (\Pi_1, \Pi_2, \dots, \Pi_8)$ de los centros $\{1, \dots, 8\}$, sujeta a las restricciones de unicidad y cobertura:

$$\Pi_k \in \{1, \dots, 8\} \quad \forall k \in \{1, \dots, 8\}, \qquad \Pi_a \neq \Pi_b \quad \forall a \neq b$$

El costo total o longitud del ciclo hamiltoniano cerrado que inicia en $0$, visita $\Pi_1, \dots, \Pi_8$ en orden y regresa a $0$ es:

$$L(\Pi) = d(0, \Pi_1) + \sum_{k=1}^{7} d(\Pi_k, \Pi_{k+1}) + d(\Pi_8, 0)$$

El problema de optimización consiste en hallar la permutación $\Pi^*$ que minimiza $L(\Pi)$:

$$f^* = \min_{\Pi \in \mathcal{S}_8} L(\Pi)$$

#### 2.3 Métrica de calidad relativa (Brecha de optimalidad)
Para evaluar las soluciones obtenidas por las metaheurísticas respecto al óptimo global exacto $f^*$, se emplea la **brecha porcentual de optimalidad**:

$$\text{Brecha}(\%) = \frac{L(\Pi_{\text{obtenida}}) - f^*}{f^*} \times 100$$

---

### 3. Diseño del Sistema y Algoritmos

#### 3.1 Arquitectura modular
El sistema sigue una separación estricta de responsabilidades en cinco módulos independientes dentro de `src/`:

```
data/puntos.csv ──► datos.py (Instancia, matriz 9x9)
                       │
                       ├──► rutas.py (validar_ruta, L(Π), Random-Keys, fuerza_bruta, mapa)
                       │       ▲
                       ├───────┼──► busqueda.py (UCS, A* con Prim-MST)
                       │       │
                       └───────┼──► metaheuristicas.py (Evaluador, GWO, PSO, TLBO, GA)
                               │
                               └──► experimentos.py (20 semillas, métricas, CSV, PNG)
                                       ▲
                                    main.py (Orquestación y verificación cruzada)
```

#### 3.2 Diseño de la Búsqueda Exacta: UCS y $A^*$
El TSP se formula como búsqueda de camino mínimo en un **grafo acíclico dirigido de estados**:
- **Representación de estado:** $s = (v, m)$, donde $v \in \{0, \dots, 8\}$ es el nodo actual y $m \in [0, 255]$ es una **máscara de bits de 8 bits** (`bit k-1` encendido indica que el centro `k` ya fue visitado).
- **Estado inicial:** $s_0 = (0, 0)$.
- **Función de transición:**
  - Si $m \neq 255$: para todo centro $u \in \{1, \dots, 8\}$ tal que $(m \ \& \ 2^{u-1}) = 0$, se genera $(u, m \mid 2^{u-1})$ con costo de paso $d(v, u)$.
  - Si $m = 255$ (los 8 centros han sido visitados): el único sucesor permitido es el retorno obligatorio al almacén $(0, 255)$ con costo $d(v, 0)$.
- **Estado meta:** $s_{\text{meta}} = (0, 255)$.
- **Estrategia de cola de prioridad y reapertura:** se utiliza `heapq` con tuplas `(F, h, contador, g, estado)`. El contador entero garantiza desempate determinista FIFO; en $A^*$, desempatar primero por menor `h` prioriza nodos más cercanos a la meta ante igual $F$. Al mantener `mejor_g[estado]` y descartar entradas obsoletas (`g > mejor_g[estado]`), el algoritmo permite **reabrir estados** si se descubre un camino de menor costo acumulado $g$. Esto garantiza la optimalidad de $A^*$ incluso ante posibles inconsistencias locales de $h$.

#### 3.3 Heurística Admisible basada en MST
Para todo estado $s = (v, m)$, sea $U = \{u \in \{1, \dots, 8\} \mid \text{bit}(m, u-1) = 0\}$ el conjunto de centros pendientes de visitar:

$$h(s) = \begin{cases} d(v, 0) & \text{si } U = \emptyset \\ \min_{u \in U} d(v, u) + \text{MST}(U) + \min_{u \in U} d(u, 0) & \text{si } U \neq \emptyset \end{cases}$$

donde $\text{MST}(U)$ es el peso del Árbol de Expansión Mínima sobre el subgrafo inducido por $U$ (y $\text{MST}(U) = 0$ si $|U| \le 1$).

**Demostración de admisibilidad:** cualquier terminación válida desde $(v, m)$ cuando $U \neq \emptyset$ consiste en una secuencia $(u_1, u_2, \dots, u_{|U|})$ que cubre $U$ y regresa a $0$. Su costo real es $d(v, u_1) + \sum_{k=1}^{|U|-1} d(u_k, u_{k+1}) + d(u_{|U|}, 0)$. El primer término es $\ge \min_{u \in U} d(v, u)$; el camino $(u_1, \dots, u_{|U|})$ es un árbol generador particular de $U$, por lo que su suma de aristas es $\ge \text{MST}(U)$; y el último término es $\ge \min_{u \in U} d(u, 0)$. Por tanto, $h(s) \le h^*(s)$ para todo estado $s$.

#### 3.4 Codificación Random-Keys para Metaheurísticas
Las cuatro metaheurísticas operan naturalmente sobre vectores continuos $X = (x_1, \dots, x_8) \in [0, 1]^8$. Para mapear un vector continuo al espacio discreto de permutaciones $\mathcal{S}_8$ sin generar soluciones infactibles ni requerir operadores de reparación, se emplea **Random-Keys**:
- Se ordenan los índices $i \in \{0, \dots, 7\}$ de menor a mayor valor $x_{i+1}$ usando ordenamiento estable (`argsort` estable), resolviendo eventuales empates por índice menor.
- El centro asignado en la posición $k$ es `indice + 1`.
- Ejemplo: $X = [0.9, 0.1, 0.5, 0.3, 0.7, 0.2, 0.8, 0.4] \implies \Pi = [2, 6, 4, 8, 3, 5, 7, 1]$.

#### 3.5 Control estricto del presupuesto de evaluaciones
Para garantizar equidad absoluta entre algoritmos con distinta cantidad de evaluaciones por iteración (GWO y PSO evalúan $N$ por ciclo, GA evalúa $N - n_{\text{élite}}$, TLBO evalúa $2N$), toda evaluación de $L(\Pi)$ se canaliza a través de la clase `Evaluador`. Esta incrementa un contador interno `self.n`, almacena la curva de convergencia `mejor-hasta-ahora` y lanza la excepción `PresupuestoAgotado` en cuanto `self.n == 3000`.

---

### 4. Implementación en Python

- **`src/datos.py`:** `leer_csv` carga y ordena por `nodo`, verificando integridad (`0..n` sin huecos). `construir_matriz` precalcula las distancias con `math.hypot`.
- **`src/rutas.py`:** `validar_ruta` comprueba `sorted(ruta) == [1..n]`; `longitud_ruta` suma las aristas del ciclo; `decodificar` ejecuta `np.argsort(claves, kind="stable") + 1`; `fuerza_bruta` permite verificación independiente hasta $n \le 10$; `graficar_ruta` traza rutas dirigidas con `matplotlib`.
- **`src/busqueda.py`:** `mst_prim` implementa Prim sin montículo en $O(|U|^2)$ (óptimo para $|U| \le 8$ por bajo sobrecosto constante). `_buscar` unifica UCS (`usar_heuristica=False`) y $A^*$ (`usar_heuristica=True`) con límites opcionales de tiempo o estados para instancias mayores.
- **`src/metaheuristicas.py`:** Implementa los cuatro métodos sobre `[0, 1]^8` con recorte `np.clip(..., 0.0, 1.0)`:
  - **GWO (`gwo`):** identifica los 3 mejores lobos ($\alpha, \beta, \delta$), decae $a = 2 - 2\frac{t+1}{T_{\max}}$ linealmente de `2` a `0` ($T_{\max} = \lceil (\text{max\_evals} - N)/N \rceil = 99$), calcula $A = 2a r_1 - a$, $C = 2r_2$, $D = |C \cdot X_L - X_i|$ y actualiza $X_i = (X_1 + X_2 + X_3)/3$.
  - **PSO (`pso`):** inercia decreciente lineal $w: 0.9 \to 0.4$, $c_1 = c_2 = 1.5$, $|v_{i,d}| \le 0.2$, actualización de `pbest` por partícula y `gbest` al cierre de iteración. Cuando una coordenada excede `[0, 1]`, se recorta y se anula su velocidad residual en ese eje.
  - **TLBO (`tlbo`):** esquema generacional de dos fases con aceptación voraz: primero la *fase del profesor* usando el mejor individuo y la media de la generación con $T_F \in \{1, 2\}$; después la *fase del estudiante* interactuando con un compañero aleatorio $j \neq i$.
  - **GA (`ga`):** selección por torneo (`k = 3`), cruzamiento aritmético completo (`p_cruce = 0.9`, $\alpha \sim U(0,1)$), mutación gaussiana por gen (`p_mut = 0.15`, $\sigma = 0.1$) y elitismo (`n_elite = 1`, conservando la evaluación de la élite).
- **`src/experimentos.py` y `main.py`:** ejecutan el flujo completo, revalidan rutas (`validacion_rutas`), exportan CSVs/JSON/Markdown y generan las 5 figuras.
- **Pruebas unitarias (`tests/test_proyecto.py`):** 12 pruebas automatizadas verifican simetría de matriz, validación de permutaciones, `decodificar` con empates, Prim-MST, admisibilidad de $h(s)$ en el inicio y en estados intermedios, coincidencia UCS/$A^*$/fuerza bruta, corte inconcluso, reproducibilidad por semilla, presupuesto exacto (múltiplo y no múltiplo de `N`) y consistencia de métricas.

---

### 5. Protocolo Experimental

- **Entorno:** Python 3.12 en Windows, dependencias `numpy>=1.24`, `matplotlib>=3.7`, `pandas>=2.0`.
- **Búsqueda exacta:** ejecución determinista única de UCS y $A^*$ sobre `data/puntos.csv`, contrastada con fuerza bruta (`40,320` permutaciones).
- **Metaheurísticas:**
  - Tamaño de población: $N = 30$.
  - Dimensión del vector Random-Keys: $D = 8$.
  - Presupuesto estricto por ejecución: $3\,000$ evaluaciones de $L(\Pi)$ (incluyendo las 30 iniciales).
  - Corridas independientes: $20$ por algoritmo, usando semillas fijas `0, 1, ..., 19` con `numpy.random.default_rng(semilla)`.
  - Tolerancia numérica para contabilizar alcance de $f^*$: `TOL = 1e-9`.
- **Verificación:** al término de cada corrida experimental, `validacion_rutas` verifica las 82 rutas generadas (`2` exactas + `80` metaheurísticas), confirmando `100 %` de permutaciones válidas y coincidencia exacta de $L(\Pi)$.

---

### 6. Resultados y Análisis Comparativo

#### 6.1 Resultados de Búsqueda Exacta (Fases I y II)

| Algoritmo | $f^*$ encontrado (km) | Ruta óptima | Estados expandidos | Estados generados | Tiempo (s) |
|---|---:|---|---:|---:|---:|
| **UCS** | `39.589315` | `0 → 5 → 4 → 3 → 8 → 2 → 7 → 1 → 6 → 0` | `1,025` | `1,516` | `0.0080` |
| **$A^*$ (MST)** | `39.589315` | `0 → 5 → 4 → 3 → 8 → 2 → 7 → 1 → 6 → 0` | `16` | `77` | `0.0029` |
| **Fuerza bruta** | `39.589315` | `0 → 5 → 4 → 3 → 8 → 2 → 7 → 1 → 6 → 0` | — (`40,320` rutas) | — | — |

La ruta óptima forma un recorrido perimetral limpio sin cruces de aristas (propiedad geométrica esperada en el TSP euclidiano plano), visible en `resultados/mapa_ruta_optima.png`. La heurística MST demostró ser altamente informativa: con solo **16 expansiones** (apenas el **1.56 %** de las requeridas por UCS), $A^*$ certificó el óptimo global en un tiempo 2.7× menor.

#### 6.2 Comparación General (Tabla de Sección 8)

> **Nota metodológica:** *estados expandidos* (búsqueda sistemática sobre prefijos) y *evaluaciones de aptitud* (evaluación completa de tours $L(\Pi)$) miden unidades de trabajo algorítmico distintas y no son directamente comparables entre sí.

| Algoritmo | Mejor distancia (km) | Promedio (km) | Brecha mejor (%) | Tiempo (s) | Esfuerzo |
|---|---:|---:|---:|---:|---|
| **UCS** | `39.5893` | — | `0.0000` | `0.0080` | `1,025` estados expandidos |
| **$A^*$** | `39.5893` | — | `0.0000` | `0.0029` | `16` estados expandidos |
| **GWO** | `39.5893` | `41.1258` | `0.0000` | `0.2898` | `3,000` evaluaciones |
| **PSO** | `39.5893` | `42.9081` | `0.0000` | `0.2038` | `3,000` evaluaciones |
| **TLBO** | `39.5893` | `40.3498` | `0.0000` | `0.1061` | `3,000` evaluaciones |
| **GA** | `39.5893` | `41.1978` | `0.0000` | `0.2109` | `3,000` evaluaciones |

#### 6.3 Desempeño de Metaheurísticas en 20 Ejecuciones Independientes

| Algoritmo | Mejor (km) | Peor (km) | Promedio (km) | Desv. est. (km) | Tiempo prom. (s) | % alcanza $f^*$ | Brecha mejor (%) | Brecha prom. (%) | Evals prom. hasta $f^*$ * | Brecha a 500 evals (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **TLBO** | `39.5893` | `43.0991` | **`40.3498`** | **`1.2295`** | **`0.1061`** | **`60.0 %`** (`12/20`) | `0.0000` | **`1.9210`** | `870.75` | `10.7403` |
| **GWO** | `39.5893` | `46.1921` | `41.1258` | `1.9853` | `0.2898` | `40.0 %` (`8/20`) | `0.0000` | `3.8811` | `361.75` | **`4.5335`** |
| **GA** | `39.5893` | `48.0474` | `41.1978` | `2.1642` | `0.2109` | `35.0 %` (`7/20`) | `0.0000` | `4.0629` | `327.86` | `5.4005` |
| **PSO** | `39.5893` | `51.1900` | `42.9081` | `2.8391` | `0.2038` | `15.0 %` (`3/20`) | `0.0000` | `8.3831` | `271.67` | `9.4859` |

*\*Nota: "Evals prom. hasta $f^*$" promedia únicamente las corridas que efectivamente alcanzaron $f^*$ (`12` en TLBO, `8` en GWO, `7` en GA y `3` en PSO).*

#### 6.4 Análisis de convergencia, distribución y rutas
Apoyándose en las gráficas generadas en `resultados/`:
1. **Rutas óptimas (`mapa_ruta_optima.png` y `mapa_mejores_rutas_metaheuristicas.png`):** las cuatro metaheurísticas lograron reconstruir la topología exacta del ciclo óptimo global sin cruces. Además, como el problema es simétrico, varias semillas convergieron al recorrido inverso `0 → 6 → 1 → 7 → 2 → 8 → 3 → 4 → 5 → 0` con longitud idéntica (`39.589315 km`, diferencia numérica de ~`7.1e-15`).
2. **Dinámica de convergencia (`convergencia_por_metodo.png` y `convergencia_comparada.png`):**
   - **GWO y GA** muestran la caída más agresiva en las primeras `500` evaluaciones (brechas de `4.53 %` y `5.40 %`), pero sus curvas promedio se estancan antes de la evaluación `1,400`, quedando atrapadas en óptimos locales frecuentes como `39.9950 km` (brecha `1.02 %`) o `42.2102 km` (brecha `6.62 %`).
   - **TLBO** arranca más lento (brecha a 500 evaluaciones de `10.74 %`), pero la combinación de atracción hacia la media/profesor y la fase de aprendizaje entre pares mantiene la diversidad poblacional hasta más allá de las `2,000` evaluaciones, superando a todos los competidores en distancia promedio (`40.3498 km`) y tiempo de cómputo (`0.1061 s` por corrida al requerir menos operaciones vectoriales por evaluación).
   - **PSO** converge muy rápido cuando la población inicial cae cerca de una buena cuenca (`271.67` evals en sus 3 aciertos), pero sufre estancamiento prematuro en el 85 % restante de las semillas debido a que las velocidades en el hipercubo continuo `[0, 1]^8` empujan coordenadas hacia las fronteras y colapsan el ordenamiento relativo de las claves aleatorias.
3. **Dispersión estadística (`distribucion_distancias.png`):** el diagrama de cajas evidencia la superioridad de TLBO: su mediana coincide directamente con la línea de referencia $f^* = 39.5893\text{ km}$ y su rango intercuartílico es el más estrecho (`std = 1.2295 km`), mientras PSO presenta la caja más amplia y valores atípicos hasta `51.1900 km` (brecha `29.30 %`).

---

### 7. Conclusiones

1. **Valor de la heurística informada en búsqueda exacta:** el diseño de $A^*$ con la cota inferior `min_entrada + MST(U) + min_retorno` mantiene la garantía de optimalidad de UCS reduciendo los estados expandidos en casi dos órdenes de magnitud (`1,025` a `16`). Para instancias pequeñas ($n \le 12$), $A^*$ es indiscutiblemente superior a cualquier metaheurística en tiempo y garantía exacta.
2. **Eficacia de Random-Keys:** el mapeo continuo-discreto mediante ordenamiento estable permitió reutilizar cuatro metaheurísticas continuas sobre el TSP sin reparar rutas ni producir soluciones inválidas, validado en el 100 % de las 80 ejecuciones.
3. **Superioridad de TLBO en esta instancia:** bajo el presupuesto acotado de 3,000 evaluaciones, TLBO alcanzó la mayor tasa de éxito (`60 %`), menor brecha promedio (`1.92 %`), menor dispersión y menor tiempo promedio (`0.1061 s`), sin requerir ajuste de hiperparámetros específicos como pesos de inercia o tasas de mutación.
4. **Escalabilidad y trabajo futuro:** mientras UCS y $A^*$ crecen exponencialmente ($O(n^2 2^n)$ en estados), las metaheurísticas escalan linealmente por iteración. Como extensión natural (ya soportada vía `--csv` y `--limite-tiempo` en `main.py`), para instancias de 15 o más centros se recomienda incorporar operadores híbridos de búsqueda local discreta (como **2-opt** sobre la permutación decodificada) para eliminar óptimos locales cercanos como la ruta de `39.9950 km`.

---

### Anexo A. Inventario de Archivos del Proyecto

- `data/puntos.csv` — Coordenadas de los 9 nodos.
- `src/datos.py`, `src/rutas.py`, `src/busqueda.py`, `src/metaheuristicas.py`, `src/experimentos.py` — Implementación modular.
- `main.py` — Script ejecutable principal (`python main.py`).
- `tests/test_proyecto.py` — 12 pruebas unitarias (`python -m unittest discover -s tests -v`).
- `resultados/` — Tablas (`comparacion_final.csv`, `resumen_metaheuristicas.csv`, `corridas_metaheuristicas.csv`, `validacion_rutas.csv`, `resultados.md`, `busqueda.json`) y 5 gráficas `.png`.
- `README.md`, `requirements.txt`, `CONTRATO_PROYECTO.md`, `REPORTE_TECNICO.md`.

---

### Anexo B. Guion para Presentación Oral (12 min) y Demo (5 min)

#### Distribución sugerida para la presentación (12 minutos)
1. **Diapositivas 1–2 (2 min) — Problema y Modelo Matemático:** contexto de distribución, tabla/mapa de los 9 nodos, fórmula de distancia euclidiana $9\times 9$ y función objetivo $L(\Pi)$.
2. **Diapositivas 3–4 (3 min) — Búsqueda Exacta (UCS vs $A^*$):** grafo de estados con bitmask de 8 bits, fórmula de la heurística MST (Prim), admisibilidad y comparación `1,025` vs `16` estados expandidos (`mapa_ruta_optima.png`).
3. **Diapositivas 5–6 (3 min) — Metaheurísticas y Random-Keys:** cómo `decodificar` convierte $[0, 1]^8$ en permutación, control estricto de `3,000` evaluaciones con `Evaluador`, y resumen de operadores de GWO, PSO, TLBO y GA.
4. **Diapositivas 7–8 (3 min) — Resultados y Comparación:** tabla de Sección 8, tabla de 20 corridas (`TLBO 60 %`, `GWO 40 %`, `GA 35 %`, `PSO 15 %`), gráficas `convergencia_comparada.png` y `distribucion_distancias.png`.
5. **Diapositiva 9 (1 min) — Conclusiones:** cuándo usar $A^*$ vs metaheurísticas, por qué ganó TLBO y mejora futura con 2-opt.

#### Guion de demostración funcional (5 minutos)
1. **Minuto 0–1 (Estructura y datos):** mostrar `data/puntos.csv` y el árbol de módulos en `src/`.
2. **Minuto 1–2 (Pruebas unitarias):** ejecutar `python -m unittest discover -s tests -v` mostrando las 12 pruebas en verde (`OK`).
3. **Minuto 2–4 (Ejecución completa en vivo):** ejecutar `python main.py` (~5 s), señalando en consola la coincidencia `UCS = A* = fuerza bruta = 39.589315 km`, `1025` vs `16` expandidos y las tablas comparativas finales.
4. **Minuto 4–5 (Evidencia generada):** abrir `resultados/validacion_rutas.csv` (`valida=True` en las 82 filas) y mostrar `resultados/mapa_ruta_optima.png` junto con `resultados/convergencia_comparada.png`.
