"""Lectura de data/corpus.yaml: la lista de normas, verdad de referencia del proyecto."""

from pathlib import Path

import yaml

from normativa_salud_rag.modelos import Norma

RAIZ = Path(__file__).resolve().parents[2]
CORPUS_YAML = RAIZ / "data" / "corpus.yaml"
DIR_RAW = RAIZ / "data" / "raw"
DIR_PROCESSED = RAIZ / "data" / "processed"
DIR_REPORTS = RAIZ / "reports"


def cargar_corpus(ruta: Path = CORPUS_YAML) -> list[Norma]:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    normas = [Norma.model_validate(n) for n in datos["normas"]]
    ids = [n.id for n in normas]
    repetidos = {i for i in ids if ids.count(i) > 1}
    if repetidos:
        raise ValueError(f"ids repetidos en {ruta.name}: {sorted(repetidos)}")
    return normas
