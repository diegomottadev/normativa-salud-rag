# Auditoría del chunking por artículo

Fecha: 2026-12-11 · Versión del chunking: `articulo-v1` · Requisito: RF-02 (chunks = artículos en 5 normas auditadas).

Los artículos esperados se contaron a mano en la página oficial de cada norma (`articulos_esperados` en `data/corpus.yaml`).

| Norma | Texto | Artículos esperados | Obtenidos | Consecutivos | Chunks | Artículos divididos | Anexos con texto | Notas Infoleg | Resultado |
|---|---|---|---|---|---|---|---|---|---|
| Disp. ANMAT 10401/2016 | original | 15 | 15 | sí | 23 | 0 | 4 | 1 | ✅ |
| Disp. ANMAT 10874/2017 | original | 18 | 18 | sí | 23 | 0 | 0 | 0 | ✅ |
| Disp. ANMAT 4616/2019 | original | 16 | 16 | sí | 20 | 0 | 0 | 0 | ✅ |
| Ley 26.689 | original | 9 | 9 | sí | 11 | 1 | 0 | 0 | ✅ |
| Decreto 150/1992 | actualizado | 23 | 23 | sí | 28 | 1 | 2 | 2 | ✅ |

**5 de 5 normas coinciden.**
