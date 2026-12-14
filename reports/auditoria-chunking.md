# Auditoría del chunking por artículo

Fecha: 2026-12-13 · Versión del chunking: `articulo-v2` · Requisito: RF-02 (chunks = artículos en todas las normas auditadas).

Los artículos esperados se contaron a mano en la página oficial de cada norma (`articulos_esperados` en `data/corpus.yaml`).

| Norma | Texto | Artículos esperados | Obtenidos | Consecutivos | Intercalados (bis) | Chunks | Artículos divididos | Anexos con texto | Notas Infoleg | Resultado |
|---|---|---|---|---|---|---|---|---|---|---|
| Disp. ANMAT 10401/2016 | original | 15 | 15 | sí | 0 | 23 | 0 | 4 | 1 | ✅ |
| Disp. ANMAT 10874/2017 | original | 18 | 18 | sí | 0 | 23 | 0 | 0 | 0 | ✅ |
| Disp. ANMAT 4616/2019 | original | 16 | 16 | sí | 0 | 20 | 0 | 0 | 0 | ✅ |
| Ley 26.689 | original | 9 | 9 | sí | 0 | 11 | 1 | 0 | 0 | ✅ |
| Decreto 150/1992 | actualizado | 23 | 23 | sí | 0 | 28 | 1 | 2 | 2 | ✅ |
| Ley 16.463 | original | 27 | 27 | sí | 0 | 28 | 0 | 0 | 0 | ✅ |
| Ley 17.565 | actualizado | 62 | 62 | sí | 0 | 63 | 0 | 0 | 4 | ✅ |
| Decreto 794/2015 | original | 7 | 7 | sí | 0 | 17 | 0 | 1 | 0 | ✅ |
| Res. MS 641/2021 | actualizado | 3 | 3 | sí | 0 | 6 | 0 | 0 | 0 | ✅ |
| Disp. ANMAT 7038/2015 | original | 20 | 20 | sí | 0 | 23 | 0 | 0 | 0 | ✅ |
| Disp. ANMAT 2069/2018 | original | 5 | 5 | sí | 0 | 8 | 0 | 0 | 0 | ✅ |
| Res. MS 435/2011 | original | 10 | 10 | sí | 0 | 16 | 0 | 0 | 0 | ✅ |
| Disp. ANMAT 3683/2011 | actualizado | 15 | 15 | sí | 0 | 23 | 0 | 2 | 2 | ✅ |
| Ley 17.818 | actualizado | 33 | 33 | sí | 1 | 39 | 0 | 3 | 2 | ✅ |
| Ley 19.303 | actualizado | 36 | 36 | sí | 1 | 39 | 1 | 0 | 4 | ✅ |

**15 de 15 normas coinciden.**
