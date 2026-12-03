# Resultados

**f\* = 39.589315 km**  — ruta óptima: 0 → 5 → 4 → 3 → 8 → 2 → 7 → 1 → 6 → 0

## Comparación (sección 8)

Nota: *estados expandidos* y *evaluaciones de aptitud* NO son la misma medida.

| Algoritmo | Mejor distancia (km) | Promedio (km) | Brecha mejor (%) | Tiempo (s) | Esfuerzo |
|---|---|---|---|---|---|
| UCS | 39.5893 | — | 0.0000 | 0.0080 | 1025 estados expandidos |
| A* | 39.5893 | — | 0.0000 | 0.0029 | 16 estados expandidos |
| GWO | 39.5893 | 41.1258 | 0.0000 | 0.2898 | 3000 evaluaciones |
| PSO | 39.5893 | 42.9081 | 0.0000 | 0.2038 | 3000 evaluaciones |
| TLBO | 39.5893 | 40.3498 | 0.0000 | 0.1061 | 3000 evaluaciones |
| GA | 39.5893 | 41.1978 | 0.0000 | 0.2109 | 3000 evaluaciones |

## Detalle de las metaheurísticas (20 ejecuciones)

| Algoritmo | Mejor distancia (km) | Peor distancia (km) | Promedio (km) | Desv. est. (km) | Tiempo prom. (s) | % ejecuciones que alcanzan f* | Brecha mejor (%) | Brecha promedio (%) | Evals prom. hasta f* | Brecha prom. a 500 evals (%) | Esfuerzo (evaluaciones/ejec.) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GWO | 39.5893 | 46.1921 | 41.1258 | 1.9853 | 0.2898 | 40.0000 | 0.0000 | 3.8811 | 361.7500 | 4.5335 | 3000 |
| PSO | 39.5893 | 51.1900 | 42.9081 | 2.8391 | 0.2038 | 15.0000 | 0.0000 | 8.3831 | 271.6667 | 9.4859 | 3000 |
| TLBO | 39.5893 | 43.0991 | 40.3498 | 1.2295 | 0.1061 | 60.0000 | 0.0000 | 1.9210 | 870.7500 | 10.7403 | 3000 |
| GA | 39.5893 | 48.0474 | 41.1978 | 2.1642 | 0.2109 | 35.0000 | 0.0000 | 4.0629 | 327.8571 | 5.4005 | 3000 |