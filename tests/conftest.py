"""Configuración común de los tests.

En macOS x86_64, torch, faiss-cpu y scikit-learn traen cada uno su copia de OpenMP. Con dos modelos
cargados en el mismo proceso, las copias chocan y el proceso muere con "Segmentation fault".
Un solo hilo de OpenMP lo evita (verificado). Tiene que fijarse antes de importar torch o faiss.
"""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
