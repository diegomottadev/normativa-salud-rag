"""Chunking por artículo de las páginas de argentina.gob.ar/normativa (PRD §6.2, RF-02).

Cada artículo es un chunk, con su ruta `Norma > Capítulo > Anexo > Art. N` (cap. 8, p. 330–333: varios
vectores por documento y el título del documento en cada chunk). Un artículo de más de
`LIMITE_PALABRAS` se divide por incisos.

La página trae el texto en <article>, con un encabezado (fecha, Boletín) antes de la marca
"Texto original/actualizado de la norma" y notas al final ("Antecedentes normativos", "Nota Infoleg:",
"Archivos anexos", la línea de publicación "e. 04/06/2019 N° ..."): todo eso queda afuera.
Las notas de Infoleg en medio del texto ("(Nota Infoleg: Por Circular 5/2017 ...)") no son texto de la
norma: se guardan aparte, en `Chunk.notas` del pedazo donde aparecen, porque suelen avisar cambios.

Un encabezado de artículo solo se acepta si su número es el siguiente esperado (1, 2, 3…): así una
mención como "Artículo 5 de la ley" al comienzo de una línea no corta el texto. Si un encabezado no se
reconoce, los siguientes tampoco y el artículo se pierde: la auditoría (esperados vs. obtenidos) lo
muestra.

Formatos sumados con las leyes de la tarea 04 (cada uno tiene su caso en tests/fixtures):
- "Artículo 21 bis.-": un artículo intercalado es su propio chunk (`art-21-bis`), no parte del 21;
- un encabezado mal numerado en la fuente (Ley 17.565: "Artículo 17." entre el 46 y el 48) se acepta
  como el esperado solo si tiene forma de encabezado (número seguido de "." o guion) y el siguiente
  encabezado es el esperado + 1;
- una nota de Infoleg que ocupa varios párrafos sigue hasta que cierra su paréntesis;
- los "TITULO II — De las Droguerías" son un nivel arriba del capítulo: un título nuevo cierra el
  capítulo anterior, así la ruta no arrastra un capítulo que ya terminó;
- las listas anexas de sustancias ("ENUMERACION DE LOS ESTUPEFACIENTES INCLUIDOS EN LA LISTA I") son
  anexos propios, aunque no digan "ANEXO".
"""

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from normativa_salud_rag.modelos import Chunk, Norma

VERSION_CHUNKING = "articulo-v2"
LIMITE_PALABRAS = 400

MARCA_INICIO = re.compile(r"^Texto (original|actualizado) de la norma$")
MARCAS_FIN = ("Antecedentes normativos", "Archivos anexos")
RE_NOTA_INFOLEG = re.compile(r"^\(Nota Infoleg:")
BLOQUES = ["p", "div", "li", "tr", "table", "blockquote", "section", "hr"] + [
    f"h{i}" for i in range(1, 7)
]
RE_PUBLICACION = re.compile(r"^e\.\s*\d{2}/\d{2}/\d{4}")
RE_ARTICULO = re.compile(r"^(?:ART[IÍ]CULO|Art[ií]culo|ART\.|Art\.)\s*(\d+)\s*(?:[°º]|(?!\d))")
RE_ARTICULO_PARTIDO = re.compile(r"^(?:ART[IÍ]CULO|Art[ií]culo|ART|Art)\.?$")
RE_ANEXO = re.compile(r"^ANEXO\s+([IVXLC]+|\d+)\b", re.IGNORECASE)
RE_TITULO = re.compile(r"^T[IÍ]TULO\s+[IVXLC\d]+\b", re.IGNORECASE)
RE_CAPITULO = re.compile(r"^CAP[IÍ]TULO\s+[IVXLC\d]+\b", re.IGNORECASE)
RE_BIS = re.compile(
    r"^(?:ART[IÍ]CULO|Art[ií]culo|ART\.|Art\.)\s*(\d+)\s*[°º]?\s*(bis|ter|qu[aá]ter)\b",
    re.IGNORECASE,
)
# Forma estricta de encabezado (número y después punto o guion): la usa la regla del mal numerado.
RE_ENCABEZADO_ESTRICTO = re.compile(
    r"^(?:ART[IÍ]CULO|Art[ií]culo|ART\.|Art\.)\s*(\d+)\s*[°º]?\s*(?:\.-|\.|-|—|–)"
)
RE_LISTAS = re.compile(r"^LISTAS$")
RE_LISTA = re.compile(
    r"^ENUMERACI[OÓ]N DE (?:LOS|LAS) .{0,60}INCLUID[OA]S EN LA LISTA\s+([IVX]+)\b"
)
RE_INCISO = re.compile(r"^(?:[a-zñ]|\d{1,2})\)\s")


def extraer_lineas(html: str) -> list[str]:
    """Texto de la norma, una línea por párrafo, sin encabezado ni notas finales de la página.

    Las líneas se arman por bloque (<p>, <div>, <br>…), no por nodo de texto: un enlace o una negrita
    en medio de un párrafo no lo parte en dos.
    """
    soup = BeautifulSoup(html, "lxml")
    contenedor = soup.select_one("article") or soup.body or soup
    for br in contenedor.find_all("br"):
        br.replace_with("\n")
    for bloque in contenedor.find_all(BLOQUES):
        bloque.insert_before("\n")
        bloque.insert_after("\n")
    crudas = (re.sub(r"\s+", " ", l).strip() for l in contenedor.get_text().split("\n"))
    lineas = _unir_encabezados_partidos([l for l in crudas if l])

    inicio = next((i + 1 for i, l in enumerate(lineas) if MARCA_INICIO.match(l)), 0)
    cuerpo = []
    for linea in lineas[inicio:]:
        if linea.startswith(MARCAS_FIN) or linea == "Nota Infoleg:":
            break
        if RE_PUBLICACION.match(linea):
            continue
        cuerpo.append(linea)
    return cuerpo


def _unir_encabezados_partidos(lineas: list[str]) -> list[str]:
    """El HTML a veces parte "Art. 8º —" en "Art" + ". 8º —": se vuelve a unir."""
    unidas: list[str] = []
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        if RE_ARTICULO_PARTIDO.match(linea) and i + 1 < len(lineas):
            siguiente = lineas[i + 1]
            sep = "" if siguiente.startswith(".") else " "
            unidas.append(f"{linea}{sep}{siguiente}")
            i += 2
            continue
        unidas.append(linea)
        i += 1
    return unidas


@dataclass
class _Seccion:
    tipo: str  # considerandos | articulo | anexo
    articulo: int | None = None
    sufijo: str | None = None  # bis, ter…
    anexo: str | None = None
    capitulo: str | None = None
    lineas: list[str] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)


def trocear(norma: Norma, html: str) -> list[Chunk]:
    secciones: list[_Seccion] = []
    actual = _Seccion("considerandos")
    capitulo: str | None = None
    ultimo_art_cuerpo = 0
    anexo_actual: str | None = None
    ultimo_art_anexo = 0

    titulo: str | None = None  # "TITULO IV — De las Sanciones": un nivel arriba del capítulo

    def encabezado() -> str | None:
        """Título y capítulo vigentes, como tramo de la ruta del chunk."""
        return " > ".join(x for x in (titulo, capitulo) if x) or None

    def cerrar(nueva: _Seccion) -> _Seccion:
        if actual.lineas:
            secciones.append(actual)
        return nueva

    lineas = extraer_lineas(html)
    nota_abierta = 0  # paréntesis sin cerrar de la nota de Infoleg en curso
    for i, linea in enumerate(lineas):
        if nota_abierta > 0:
            actual.notas[-1] += "\n" + linea
            nota_abierta += linea.count("(") - linea.count(")")
            continue
        if RE_NOTA_INFOLEG.match(linea):
            actual.notas.append(linea)
            nota_abierta = linea.count("(") - linea.count(")")
            continue
        if RE_LISTAS.match(linea):
            anexo_actual, ultimo_art_anexo, titulo, capitulo = "lista", 0, None, None
            actual = cerrar(_Seccion("anexo", anexo="Listas"))
            actual.lineas.append(linea)
            continue
        m_lista = RE_LISTA.match(linea)
        if m_lista:
            arrastre = actual.lineas if actual.anexo == "Listas" else []
            anexo_actual, ultimo_art_anexo = f"lista-{m_lista.group(1)}", 0
            titulo, capitulo = None, None
            if arrastre:
                actual.lineas = []  # el título "LISTAS" pasa a la primera lista
            actual = cerrar(_Seccion("anexo", anexo=f"Lista {m_lista.group(1)}"))
            actual.lineas.extend(arrastre + [linea])
            continue
        m_bis = RE_BIS.match(linea)
        if m_bis and anexo_actual is None and int(m_bis.group(1)) == ultimo_art_cuerpo:
            actual = cerrar(
                _Seccion(
                    "articulo",
                    articulo=ultimo_art_cuerpo,
                    sufijo=m_bis.group(2).lower(),
                    capitulo=encabezado(),
                )
            )
            actual.lineas.append(linea)
            continue
        m_anexo = RE_ANEXO.match(linea)
        if m_anexo and len(linea) <= 80 and not linea.endswith("(pdf)"):
            anexo_actual = m_anexo.group(1).upper()
            ultimo_art_anexo, titulo, capitulo = 0, None, None
            actual = cerrar(_Seccion("anexo", anexo=anexo_actual))
            actual.lineas.append(linea)
            continue
        if RE_TITULO.match(linea) and len(linea) <= 120:
            titulo, capitulo = linea, None
            continue
        if RE_CAPITULO.match(linea) and len(linea) <= 120:
            capitulo = linea
            continue
        m_art = RE_ARTICULO.match(linea)
        if m_art:
            n = int(m_art.group(1))
            if anexo_actual is None and (
                n == ultimo_art_cuerpo + 1 or _mal_numerado(lineas, i, ultimo_art_cuerpo)
            ):
                n = ultimo_art_cuerpo + 1
                ultimo_art_cuerpo = n
                actual = cerrar(_Seccion("articulo", articulo=n, capitulo=encabezado()))
                actual.lineas.append(linea)
                continue
            if anexo_actual is not None and n == ultimo_art_anexo + 1:
                ultimo_art_anexo = n
                actual = cerrar(
                    _Seccion("articulo", articulo=n, anexo=anexo_actual, capitulo=encabezado())
                )
                actual.lineas.append(linea)
                continue
        actual.lineas.append(linea)
    cerrar(actual)

    chunks: list[Chunk] = []
    for s in secciones:
        chunks.extend(_a_chunks(norma, s))
    return chunks


def _mal_numerado(lineas: list[str], i: int, ultimo: int) -> bool:
    """¿La línea i es el artículo ultimo+1 con un número equivocado en la fuente?

    Sí, si tiene forma estricta de encabezado y el próximo encabezado estricto es ultimo+2.
    """
    if not RE_ENCABEZADO_ESTRICTO.match(lineas[i]):
        return False
    for siguiente in lineas[i + 1 :]:
        m = RE_ENCABEZADO_ESTRICTO.match(siguiente)
        if m:
            return int(m.group(1)) == ultimo + 2
    return False


def _a_chunks(norma: Norma, s: _Seccion) -> list[Chunk]:
    ruta = [norma.nombre]
    if s.capitulo:
        ruta.append(s.capitulo)
    es_lista = bool(s.anexo and s.anexo.startswith("Lista"))
    if s.anexo:
        ruta.append(s.anexo if es_lista else f"Anexo {s.anexo}")
    id_base = f"{norma.id}"
    if s.anexo:
        # "Lista I" → "anexo-lista-I": el romano en mayúscula, como en "anexo-I".
        id_base += ":anexo-" + (f"lista-{s.anexo.split()[-1]}" if es_lista else s.anexo)
    if s.tipo == "articulo":
        sufijo = f" {s.sufijo}" if s.sufijo else ""
        ruta.append(f"Art. {s.articulo}{sufijo}")
        id_base += f":art-{s.articulo}" + (f"-{s.sufijo}" if s.sufijo else "")
    elif s.tipo == "considerandos":
        ruta.append("Considerandos")
        id_base += ":considerandos"

    if s.tipo == "articulo":
        partes = _empaquetar(s.lineas, es_corte=lambda l: bool(RE_INCISO.match(l)))
    else:
        partes = _empaquetar(s.lineas, es_corte=lambda l: True)

    chunks = []
    for k, lineas in enumerate(partes, start=1):
        varias = len(partes) > 1
        chunks.append(
            Chunk(
                chunk_id=f"{id_base}:p{k}" if varias else id_base,
                id_norma=norma.id,
                tipo=s.tipo,
                ruta=" > ".join(ruta) + (f" (parte {k} de {len(partes)})" if varias else ""),
                articulo=s.articulo,
                sufijo=s.sufijo,
                parte=f"{k}/{len(partes)}" if varias else None,
                texto="\n".join(lineas),
                notas=s.notas,
                url=norma.url,
            )
        )
    return chunks


def _palabras(lineas: list[str]) -> int:
    return sum(len(l.split()) for l in lineas)


def _empaquetar(lineas: list[str], es_corte) -> list[list[str]]:
    """Agrupa líneas en partes de hasta LIMITE_PALABRAS, cortando solo donde `es_corte` lo permite."""
    if _palabras(lineas) <= LIMITE_PALABRAS:
        return [lineas]
    # Bloques indivisibles: cada bloque empieza en un punto de corte permitido.
    bloques: list[list[str]] = []
    for i, linea in enumerate(lineas):
        if i == 0 or not es_corte(linea):
            if bloques:
                bloques[-1].append(linea)
            else:
                bloques.append([linea])
        else:
            bloques.append([linea])
    # Un bloque que solo ya pasa el límite (un inciso muy largo) se divide por párrafo.
    bloques = [
        sub
        for b in bloques
        for sub in ([[l] for l in b] if _palabras(b) > LIMITE_PALABRAS else [b])
    ]
    partes: list[list[str]] = [[]]
    for b in bloques:
        if partes[-1] and _palabras(partes[-1]) + _palabras(b) > LIMITE_PALABRAS:
            partes.append([])
        partes[-1].extend(b)
    return partes
