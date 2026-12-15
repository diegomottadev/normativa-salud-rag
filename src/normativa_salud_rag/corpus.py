"""Lectura de data/corpus.yaml: la lista de normas, verdad de referencia del proyecto."""

import re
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


_TIPO = r"(?:ley|decreto|disposici[oó]n|disp\.?|resoluci[oó]n|res\.?)"


def normas_nombradas(texto: str, normas: dict[str, Norma], sueltos: bool = False) -> list[str]:
    """Normas que el texto nombra: "Disp. 10.401", "Ley 17565" o "4616/2019".

    El número tiene que ir después del tipo de norma o antes de "/año": así "art. 150" no se
    confunde con el Decreto 150/1992. Con `sueltos`, también vale el número solo ("la 10401")
    si tiene 4 cifras o más: los cortos (150, 435) se confunden con artículos.
    """
    plano = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", texto)
    nombradas = []
    for i, n in normas.items():
        num = re.sub(r"\D", "", n.numero)
        anio = str(n.anio)
        patrones = [
            rf"\b{_TIPO}[^\d\n]{{0,25}}(?<!\d){num}(?!\d)",
            rf"(?<!\d){num}/(?:{anio}|{anio[2:]})(?!\d)",
        ]
        if sueltos and len(num) >= 4:
            patrones.append(rf"(?<![\d/]){num}(?![\d/])")
        if any(re.search(p, plano, re.IGNORECASE) for p in patrones):
            nombradas.append(i)
    return nombradas
