# Resultados de las ejecuciones

Generado por `impl/scripts/resumen_e3.py` a partir de los registros de `evidencias/`. Versión final: `039af58`.

## Ejecuciones

| Ejecución | Versión | Inicio | Ejecutor | Navegador | Aprobadas | Fallidas | Bloqueadas | No ejecutadas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RUN01 | `db32693` | 2026-11-27T22:15:32-03:00 | Alejandro Suarez | Chromium 153.0.8010.12 (Playwright, sin interfaz) | 18 | 2 | 0 | 0 |
| RUN02 | `039af58` | 2026-11-27T22:32:49-03:00 | Alejandro Suarez | Chromium 153.0.8010.12 (Playwright, sin interfaz) | 20 | 0 | 0 | 0 |
| RUN03 | `039af58` | 2026-11-27T22:35:48-03:00 | Alejandro Suarez | Chromium 153.0.8010.12 (Playwright, sin interfaz) | 20 | 0 | 0 | 0 |

Regresión RUN04 (batería completa sobre la versión final): carga 11/11, compose_interna 18/18, compose_red 10/10, e2e_frontend 27/27, fallos_F1_F2_F3_F4_F6_F7 6/6, fallos_F5 1/1, gateway 13/13, graphql 16/16, negocio 73/73, retencion 14/14, seguridad 32/32. Total 221/221.

## Prueba por prueba

| Prueba | Flujo | CA | Viewport | RUN01 (línea base) | RUN02 | RUN03 | Resultado consolidado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PR01 | F01 | CA01 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR02 | F01 | CA02 | 1366x768 | fallida | aprobada | aprobada | aprobada |
| PR03 | F01 | CA03 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR04 | F04 | CA04 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR05 | F04 | CA05 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR06 | F04 | CA06 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR07 | F04 | CA07 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR08 | F05 | CA08 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR09 | F05 | CA09 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR10 | F05 | CA10 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR11 | F05 | CA11 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR12 | F05 | CA12 | 1366x768 | fallida | aprobada | aprobada | aprobada |
| PR13 | F05 | CA13 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR14 | F01 | CA01 | 390x844 | aprobada | aprobada | aprobada | aprobada |
| PR15 | F04 | CA04 | 390x844 | aprobada | aprobada | aprobada | aprobada |
| PR16 | F05 | CA08 | 390x844 | aprobada | aprobada | aprobada | aprobada |
| PR17 | F04 | CA05 | 390x844 | aprobada | aprobada | aprobada | aprobada |
| PR18 | F04 | CA26 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR19 | F05 | CA27 | 1366x768 | aprobada | aprobada | aprobada | aprobada |
| PR20 | F07 | CA28 | 1366x768 | aprobada | aprobada | aprobada | aprobada |

## Indicadores (versión final)

| Indicador | Valor | Cómo se calcula |
| --- | --- | --- |
| Cobertura del diseño | 14/14 = 100.0 % | requisitos RF1–RF14 con criterio y prueba definidos / 14 |
| Ejecución del plan (PR01–PR20) | 20/20 = 100.0 % | pruebas distintas con resultado / planificadas; bloqueadas 0, no ejecutadas 0 |
| Aprobación observada | 20/20 = 100.0 % | aprobadas en todas las ejecuciones finales / ejecutadas; fallidas 0, intermitentes 0 |
| Logro demostrado | 14/14 = 100.0 % | requisitos con todos sus criterios demostrados / 14; un requisito parcial no cuenta |

Los porcentajes describen estas ejecuciones en este entorno; no son probabilidad de éxito en producción.

## Requisitos

| Requisito | Criterios | Conclusión | Límite de validez |
| --- | --- | --- | --- |
| RF1 | CA01 (demostrada), CA02 (demostrada), CA03 (demostrada), CA04 (demostrada), CA06 (demostrada), CA07 (demostrada) | demostrado | entorno local, datos ficticios |
| RF2 | CA04 (demostrada), CA05 (demostrada), CA07 (demostrada), CA26 (demostrada) | demostrado | pago probado contra el doble de prueba (L01) |
| RF3 | CA08 (demostrada), CA12 (demostrada), CA16 (demostrada) | demostrado | entorno local, datos ficticios |
| RF4 | CA04 (demostrada), CA20 (demostrada), CA26 (demostrada) | demostrado | entorno local, datos ficticios |
| RF5 | CA14 (demostrada), CA17 (demostrada), CA28 (demostrada) | demostrado | entorno local, datos ficticios |
| RF6 | CA14 (demostrada), CA22 (demostrada) | demostrado | entorno local, datos ficticios |
| RF7 | CA01 (demostrada), CA19 (demostrada) | demostrado | entorno local, datos ficticios |
| RF8 | CA04 (demostrada), CA18 (demostrada) | demostrado | envío del correo probado contra el doble de prueba (L01) |
| RF9 | CA11 (demostrada), CA24 (demostrada) | demostrado | entorno local, datos ficticios |
| RF10 | CA19 (demostrada), CA22 (demostrada), CA23 (demostrada) | demostrado | entorno local, datos ficticios |
| RF11 | CA14 (demostrada) | demostrado | correo probado contra el doble de prueba (L01) |
| RF12 | CA08 (demostrada), CA09 (demostrada), CA10 (demostrada), CA11 (demostrada), CA13 (demostrada), CA15 (demostrada), CA23 (demostrada), CA27 (demostrada), CA28 (demostrada) | demostrado | entorno local, datos ficticios |
| RF13 | CA21 (demostrada) | demostrado | entorno local, datos ficticios |
| RF14 | CA25 (demostrada) | demostrado | entorno local, datos ficticios |
