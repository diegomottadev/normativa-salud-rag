"""CLI del proyecto: `uv run normativa --help`."""

import logging
from datetime import date
from pathlib import Path

import typer

from normativa_salud_rag.chunking import VERSION_CHUNKING, trocear
from normativa_salud_rag.corpus import (
    CORPUS_YAML,
    DIR_PROCESSED,
    DIR_RAW,
    DIR_REPORTS,
    cargar_corpus,
)
from normativa_salud_rag.ingest import Descargador, IngestaIncompleta
from normativa_salud_rag.modelos import Chunk, Norma

app = typer.Typer(help="Asistente de normativa sanitaria argentina.", no_args_is_help=True)
CHUNKS_JSONL = DIR_PROCESSED / "chunks.jsonl"
DIR_INDEX = DIR_PROCESSED.parent / "index"
PREGUNTAS_YAML = DIR_PROCESSED.parent / "eval" / "preguntas.yaml"
EVAL_MD = DIR_REPORTS / "eval-recuperacion.md"
EVAL_RESPUESTAS_MD = DIR_REPORTS / "eval-respuestas.md"
EVAL_INGENUO_MD = DIR_REPORTS / "eval-ingenuo.md"
VARIANTES_MD = DIR_REPORTS / "comparacion-variantes.md"
DIR_CACHE_LLM = DIR_PROCESSED.parent / "cache" / "llm"
# Vector de la pregunta y puntajes del releedor. Los usan `preguntar`, `buscar` y
# `comparar-variantes` (que no mide tiempos); las demás evaluaciones miden el tiempo real.
DIR_CACHE_BUSQUEDA = DIR_PROCESSED.parent / "cache"
AUDITORIA_MD = DIR_REPORTS / "auditoria-chunking.md"


@app.callback()
def _configurar(
    verbose: bool = typer.Option(True, help="Registro con hora de cada pedido"),
) -> None:
    logging.basicConfig(
        level=logging.INFO if verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )


@app.command()
def ingestar(corpus: Path = CORPUS_YAML) -> None:
    """Descarga las normas del corpus (1 pedido cada 10 s; lo ya descargado no se repite)."""
    normas = cargar_corpus(corpus)
    try:
        rutas = Descargador(DIR_RAW).descargar_todas(normas)
    except IngestaIncompleta as e:
        typer.secho(f"ERROR: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from e
    typer.echo(f"{len(rutas)} normas en {DIR_RAW}")


@app.command(name="trocear")
def trocear_cmd(corpus: Path = CORPUS_YAML) -> None:
    """Divide cada norma descargada en un chunk por artículo y escribe chunks.jsonl."""
    normas = cargar_corpus(corpus)
    chunks = _trocear_todas(normas)
    DIR_PROCESSED.mkdir(parents=True, exist_ok=True)
    with CHUNKS_JSONL.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(c.model_dump_json() + "\n")
    typer.echo(
        f"{len(chunks)} chunks de {len(normas)} normas en {CHUNKS_JSONL} ({VERSION_CHUNKING})"
    )


@app.command()
def auditar(corpus: Path = CORPUS_YAML) -> None:
    """Compara artículos esperados (contados a mano) con los obtenidos y escribe el informe."""
    normas = cargar_corpus(corpus)
    filas = auditoria(normas, _trocear_todas(normas))
    DIR_REPORTS.mkdir(parents=True, exist_ok=True)
    AUDITORIA_MD.write_text(informe_auditoria(filas), encoding="utf-8")
    typer.echo(informe_auditoria(filas))
    if any(not f["ok"] for f in filas):
        raise typer.Exit(1)


@app.command()
def buscar(
    pregunta: str,
    modo: str = typer.Option("rerank", help="bm25 | densa | hibrida | rerank"),
    k: int = typer.Option(5, help="Cuántos artículos mostrar"),
    corpus: Path = CORPUS_YAML,
) -> None:
    """Muestra los artículos que mejor responden la pregunta, con su norma, link y vigencia."""
    import time

    from normativa_salud_rag.indice import MODOS, Indice, cargar_chunks

    if modo not in MODOS:
        typer.secho(f"ERROR: modo {modo!r}. Opciones: {', '.join(MODOS)}", fg="red", err=True)
        raise typer.Exit(2)
    for ruidoso in ("httpx", "sentence_transformers", "faiss.loader"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    normas = {n.id: n for n in cargar_corpus(corpus)}
    try:
        indice = Indice(
            cargar_chunks(CHUNKS_JSONL),
            DIR_INDEX,
            titulos={i: n.titulo for i, n in normas.items()},
            cache_busqueda=DIR_CACHE_BUSQUEDA,
        )
    except (FileNotFoundError, ValueError) as e:
        typer.secho(f"ERROR: {e}", fg="red", err=True)
        raise typer.Exit(1) from e
    inicio = time.perf_counter()
    resultados = indice.buscar(pregunta, modo=modo, k=k)  # type: ignore[arg-type]
    segundos = time.perf_counter() - inicio
    if not resultados:
        typer.echo("Sin resultados.")
    for r in resultados:
        n = normas.get(r.chunk.id_norma)
        typer.echo(f"{r.posicion}. {r.chunk.ruta}  [{r.puntaje:.3f}]")
        typer.echo(f"   {describir_vigencia(n, normas)}")
        typer.echo(f"   {r.chunk.url}")
        extracto = " ".join(r.chunk.texto.split())
        typer.echo(f"   {extracto[:220]}{'…' if len(extracto) > 220 else ''}")
    typer.echo(f"\n({modo}, {segundos:.1f} s)")


@app.command()
def evaluar(
    modos: str = typer.Option("bm25,densa,hibrida,rerank", help="Modos separados por coma"),
    split: str = typer.Option("todos", help="dev | test | todos"),
    preguntas: Path = PREGUNTAS_YAML,
    corpus: Path = CORPUS_YAML,
) -> None:
    """Corre el set de evaluación en cada modo de búsqueda y escribe el informe."""
    import hashlib
    import time

    from normativa_salud_rag.evaluacion import Corrida, cargar_preguntas, informe, resumir
    from normativa_salud_rag.indice import MODOS, Indice, cargar_chunks

    lista_modos = [m.strip() for m in modos.split(",") if m.strip()]
    if not lista_modos or any(m not in MODOS for m in lista_modos):
        typer.secho(f"ERROR: modos {lista_modos}. Opciones: {', '.join(MODOS)}", fg="red", err=True)
        raise typer.Exit(2)
    for ruidoso in ("httpx", "sentence_transformers", "faiss.loader"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    normas = {n.id: n for n in cargar_corpus(corpus)}
    todas = cargar_preguntas(preguntas)
    elegidas = [p for p in todas if split == "todos" or p.split == split]
    indice = Indice(
        cargar_chunks(CHUNKS_JSONL), DIR_INDEX, titulos={i: n.titulo for i, n in normas.items()}
    )
    indice.densa()  # arma o carga el índice antes de medir tiempos

    resumenes = []
    for modo in lista_modos:
        por_split: dict[str, list[Corrida]] = {}
        for p in elegidas:
            inicio = time.perf_counter()
            resultados = indice.buscar(p.pregunta, modo=modo, k=10)  # type: ignore[arg-type]
            segundos = time.perf_counter() - inicio
            primero = resultados[0].chunk.id_norma if resultados else None
            por_split.setdefault(p.split, []).append(
                Corrida(
                    pregunta=p,
                    ranking=[r.chunk.chunk_id for r in resultados],
                    puntajes=[r.puntaje for r in resultados],
                    segundos=segundos,
                    top1_derogada=primero is not None
                    and normas[primero].vigencia.estado == "derogada",
                )
            )
            logging.getLogger("normativa.evaluar").info("%s %s %.1f s", modo, p.id, segundos)
        resumenes += [resumir(modo, s, c) for s, c in sorted(por_split.items())]

    huella_set = hashlib.sha256(preguntas.read_bytes()).hexdigest()[:12]
    huella_chunks = hashlib.sha256(CHUNKS_JSONL.read_bytes()).hexdigest()[:12]
    encabezado = [
        (
            f"Fecha: {date.today().isoformat()} · Chunking `{VERSION_CHUNKING}` · "
            f"chunks.jsonl `{huella_chunks}` · preguntas.yaml `{huella_set}`"
        ),
        "",
        (
            "Set armado por el autor, sin preguntas reales de usuarios. Las preguntas de dev se usaron "
            "para diseñar el índice; las de test no se usaron para ajustar nada."
        ),
    ]
    texto = informe(resumenes, encabezado)
    DIR_REPORTS.mkdir(parents=True, exist_ok=True)
    EVAL_MD.write_text(texto, encoding="utf-8")
    typer.echo(texto)


def _asistente(corpus: Path, cache_busqueda: Path | None = None):
    """Índice + modelo de lenguaje con caché. Sale con un mensaje claro si falta algo.

    `cache_busqueda`: guardar la búsqueda (vector de la pregunta y puntajes del releedor), para
    repetir preguntas en segundos.
    """
    from normativa_salud_rag.indice import Indice, cargar_chunks
    from normativa_salud_rag.llm import GroqLLM, LLMConCache, SinClave
    from normativa_salud_rag.respuesta import VERSION_PROMPT, Asistente

    for ruidoso in ("httpx", "sentence_transformers", "faiss.loader"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    normas = {n.id: n for n in cargar_corpus(corpus)}
    try:
        llm = LLMConCache(GroqLLM(), DIR_CACHE_LLM, VERSION_PROMPT)
        indice = Indice(
            cargar_chunks(CHUNKS_JSONL),
            DIR_INDEX,
            titulos={i: n.titulo for i, n in normas.items()},
            cache_busqueda=cache_busqueda,
        )
    except (SinClave, FileNotFoundError, ValueError) as e:
        typer.secho(f"ERROR: {e}", fg="red", err=True)
        raise typer.Exit(1) from e
    return Asistente(indice, normas, llm), normas


@app.command()
def preguntar(pregunta: str, corpus: Path = CORPUS_YAML) -> None:
    """Responde con cita textual verificada, norma, artículo, link y aviso de vigencia."""
    asistente, _ = _asistente(corpus, cache_busqueda=DIR_CACHE_BUSQUEDA)
    r = asistente.responder(pregunta)
    typer.echo(formatear_respuesta(r))


def formatear_respuesta(r) -> str:
    por_id = {x.chunk.chunk_id: x.chunk for x in r.contexto}
    if r.estado != "responde":
        lineas = [
            "No encontré la respuesta en las normas que conozco.",
            f"({r.motivo})",
        ]
    else:
        lineas = [r.texto, ""]
        for c in r.citas_validas:
            chunk = por_id[c.chunk_id]
            lineas += [f"  «{' '.join(c.texto.split())}»", f"  — {chunk.ruta}", f"    {chunk.url}"]
        if r.citas_validas:
            lineas.append("")
        lineas += [f"Vigencia: {a}" for a in r.avisos]
    origen = "caché" if r.desde_cache else (r.modelo or "sin llamar al modelo")
    lineas += [
        "",
        "Muestra lo que dice la norma; no es asesoramiento legal.",
        f"({r.segundos:.1f} s · {origen})",
    ]
    return "\n".join(lineas)


@app.command(name="evaluar-respuestas")
def evaluar_respuestas(
    split: str = typer.Option("todos", help="dev | test | todos"),
    preguntas: Path = PREGUNTAS_YAML,
    corpus: Path = CORPUS_YAML,
) -> None:
    """Responde cada pregunta del set y mide citas, abstenciones y trampas de vigencia."""
    import hashlib

    from normativa_salud_rag.eval_respuestas import (
        CorridaRespuesta,
        informe_respuestas,
        resumir_respuestas,
    )
    from normativa_salud_rag.evaluacion import cargar_preguntas
    from normativa_salud_rag.respuesta import UMBRAL_ABSTENCION, VERSION_PROMPT

    asistente, normas = _asistente(corpus)
    asistente.indice.densa()
    elegidas = [p for p in cargar_preguntas(preguntas) if split == "todos" or p.split == split]
    corridas: list = []
    for p in elegidas:
        r = asistente.responder(p.pregunta)
        corridas.append(CorridaRespuesta(p, r, normas))
        logging.getLogger("normativa.evaluar").info(
            "%s %s %.1f s%s", p.id, r.estado, r.segundos, " (caché)" if r.desde_cache else ""
        )
    por_split: dict[str, list] = {}
    for c in corridas:
        por_split.setdefault(c.pregunta.split, []).append(c)
    resumenes = [resumir_respuestas(s, cs) for s, cs in sorted(por_split.items())]
    huella_set = hashlib.sha256(preguntas.read_bytes()).hexdigest()[:12]
    modelos = sorted({c.respuesta.modelo for c in corridas if c.respuesta.modelo})
    encabezado = [
        (
            f"Fecha: {date.today().isoformat()} · Prompt `{VERSION_PROMPT}` · "
            f"umbral de abstención {UMBRAL_ABSTENCION} · preguntas.yaml `{huella_set}` · "
            f"modelos: {', '.join(modelos) or '–'}"
        ),
        "",
        "Set armado por el autor. El umbral se eligió en dev; test no se usó para ajustar nada.",
    ]
    texto = informe_respuestas(resumenes, corridas, encabezado)
    DIR_REPORTS.mkdir(parents=True, exist_ok=True)
    EVAL_RESPUESTAS_MD.write_text(texto, encoding="utf-8")
    typer.echo(texto)


@app.command(name="comparar-ingenuo")
def comparar_ingenuo(
    preguntas: Path = PREGUNTAS_YAML,
    corpus: Path = CORPUS_YAML,
) -> None:
    """Hace las preguntas trampa al asistente ingenuo (cap. 8) y a este, y cuenta las falladas."""
    import hashlib

    from normativa_salud_rag.evaluacion import cargar_preguntas
    from normativa_salud_rag.ingenuo import (
        K_INGENUO,
        VERSION_PROMPT_INGENUO,
        AsistenteIngenuo,
        Comparacion,
        citados_ingenuo,
        corregir_trampa,
        informe_ingenuo,
    )
    from normativa_salud_rag.llm import GroqLLM, LLMConCache
    from normativa_salud_rag.respuesta import VERSION_PROMPT

    asistente, normas = _asistente(corpus)
    asistente.indice.densa()
    ingenuo = AsistenteIngenuo(
        asistente.indice,
        LLMConCache(GroqLLM(json=False), DIR_CACHE_LLM, VERSION_PROMPT_INGENUO),
    )
    trampas = [p for p in cargar_preguntas(preguntas) if p.es_trampa]
    filas = []
    for p in trampas:
        ri = ingenuo.responder(p.pregunta)
        re_ = asistente.responder(p.pregunta)
        texto_este = " ".join([re_.texto, *re_.avisos]) if re_.estado == "responde" else ""
        citados_este = [c.chunk_id for c in re_.citas_validas if c.chunk_id]
        filas.append(
            Comparacion(
                id=p.id,
                split=p.split,
                tipo=p.tipo,
                pregunta=p.pregunta,
                gold=p.gold,
                ingenuo=corregir_trampa(ri.texto, citados_ingenuo(ri), normas),
                este=corregir_trampa(texto_este, citados_este, normas),
                texto_ingenuo=ri.texto,
                texto_este=texto_este,
                este_abstuvo=re_.estado != "responde",
            )
        )
        logging.getLogger("normativa.evaluar").info(
            "%s ingenuo=%s este=%s",
            p.id,
            "FALLA" if filas[-1].ingenuo.fallada else "ok",
            "FALLA" if filas[-1].este.fallada else "ok",
        )
    huella_set = hashlib.sha256(preguntas.read_bytes()).hexdigest()[:12]
    encabezado = [
        (
            f"Fecha: {date.today().isoformat()} · preguntas.yaml `{huella_set}` · "
            f"prompts `{VERSION_PROMPT_INGENUO}` / `{VERSION_PROMPT}` · mismo modelo de Groq y "
            f"temperatura 0 en los dos"
        ),
        "",
        (
            f"Ingenuo (RF-09, pipeline del cap. 8 de *Hands-On LLMs*): búsqueda densa top-{K_INGENUO} "
            "y un prompt que pide responder con cita; sin verificación, vigencia ni abstención. "
            "Este: búsqueda híbrida con rerank, cadena de derogaciones, cita verificada y vigencia "
            "por código."
        ),
    ]
    texto = informe_ingenuo(filas, encabezado)
    DIR_REPORTS.mkdir(parents=True, exist_ok=True)
    EVAL_INGENUO_MD.write_text(texto, encoding="utf-8")
    typer.echo(texto)


@app.command(name="comparar-variantes")
def comparar_variantes(
    variantes: str = typer.Option("", help="Nombres separados por coma (vacío = todas)"),
    preguntas: Path = PREGUNTAS_YAML,
    corpus: Path = CORPUS_YAML,
) -> None:
    """Corre variantes del asistente sobre dev y muestra qué preguntas mejoran o empeoran."""
    import hashlib

    from normativa_salud_rag.eval_respuestas import CorridaRespuesta
    from normativa_salud_rag.evaluacion import cargar_preguntas
    from normativa_salud_rag.llm import LLMConCache
    from normativa_salud_rag.respuesta import VERSION_PROMPT, Asistente
    from normativa_salud_rag.variantes import elegir, informe_variantes

    try:
        elegidas = elegir(variantes)
    except ValueError as e:
        typer.secho(f"ERROR: {e}", fg="red", err=True)
        raise typer.Exit(1) from e
    actual, normas = _asistente(corpus, cache_busqueda=DIR_CACHE_BUSQUEDA)
    dev = [p for p in cargar_preguntas(preguntas) if p.split == "dev"]
    corridas: dict[str, list] = {}
    for v in elegidas:
        asistente = Asistente(
            actual.indice,
            normas,
            LLMConCache(actual.llm.llm, DIR_CACHE_LLM, v.version_prompt),
            umbral=v.umbral,
            sistema=v.sistema,
            k_contexto=v.k_contexto,
            max_contexto=v.max_contexto,
            frases=v.frases,
        )
        corridas[v.nombre] = []
        for p in dev:
            c = CorridaRespuesta(p, asistente.responder(p.pregunta), normas)
            corridas[v.nombre].append(c)
            logging.getLogger("normativa.evaluar").info(
                "%s %s %s%s",
                v.nombre,
                p.id,
                c.resultado,
                " (caché)" if c.respuesta.desde_cache else "",
            )
    huella_set = hashlib.sha256(preguntas.read_bytes()).hexdigest()[:12]
    encabezado = [
        (
            f"Fecha: {date.today().isoformat()} · Prompt base `{VERSION_PROMPT}` · "
            f"preguntas.yaml `{huella_set}` · solo dev, test no se toca"
        ),
    ]
    texto = informe_variantes(corridas, encabezado)
    DIR_REPORTS.mkdir(parents=True, exist_ok=True)
    VARIANTES_MD.write_text(texto, encoding="utf-8")
    typer.echo(texto)


def describir_vigencia(n: Norma | None, normas: dict[str, Norma]) -> str:
    """La vigencia sale del corpus, nunca del texto: `desconocida` no se muestra como vigente."""
    if n is None:
        return "Vigencia: sin verificar (la norma no está en el corpus)"

    def nombre(i: str) -> str:
        return normas[i].nombre if i in normas else i

    v = n.vigencia
    texto = {
        "vigente": "Vigente",
        "modificada": "Vigente con modificaciones",
        "derogada": "DEROGADA",
        "desconocida": "Vigencia sin verificar",
    }[v.estado]
    if v.estado == "derogada" and v.derogada_por:
        texto += f" por {nombre(v.derogada_por)}"
    if v.estado == "modificada" and v.modificada_por:
        texto += f" (por {', '.join(nombre(i) for i in v.modificada_por)})"
    if v.verificado:
        texto += f" · verificado {v.verificado.isoformat()}"
    return texto


def _trocear_todas(normas: list[Norma]) -> list[Chunk]:
    faltan = [n.id for n in normas if not (DIR_RAW / f"{n.id}.html").exists()]
    if faltan:
        typer.secho(
            f"ERROR: sin descargar: {faltan}. Corré `normativa ingestar`.", fg="red", err=True
        )
        raise typer.Exit(1)
    chunks: list[Chunk] = []
    for n in normas:
        chunks.extend(trocear(n, (DIR_RAW / f"{n.id}.html").read_text(encoding="utf-8")))
    return chunks


def auditoria(normas: list[Norma], chunks: list[Chunk]) -> list[dict]:
    filas = []
    for n in normas:
        propios = [c for c in chunks if c.id_norma == n.id]
        arts = sorted(
            {c.articulo for c in propios if c.tipo == "articulo" and ":anexo-" not in c.chunk_id}
        )
        filas.append(
            {
                "norma": n.nombre,
                "texto": n.texto,
                "esperados": n.articulos_esperados,
                "obtenidos": len(arts),
                "consecutivos": arts == list(range(1, len(arts) + 1)),
                "chunks": len(propios),
                "intercalados": len({(c.articulo, c.sufijo) for c in propios if c.sufijo}),
                "divididos": len({c.articulo for c in propios if c.parte and c.tipo == "articulo"}),
                "anexos": len(
                    {c.chunk_id.split(":")[1] for c in propios if ":anexo-" in c.chunk_id}
                ),
                "notas": sum(len(c.notas) for c in propios),
                "ok": len(arts) == n.articulos_esperados and arts == list(range(1, len(arts) + 1)),
            }
        )
    return filas


def informe_auditoria(filas: list[dict]) -> str:
    lineas = [
        "# Auditoría del chunking por artículo",
        "",
        (
            f"Fecha: {date.today().isoformat()} · Versión del chunking: `{VERSION_CHUNKING}` · "
            "Requisito: RF-02 (chunks = artículos en todas las normas auditadas)."
        ),
        "",
        (
            "Los artículos esperados se contaron a mano en la página oficial de cada norma "
            "(`articulos_esperados` en `data/corpus.yaml`)."
        ),
        "",
        (
            "| Norma | Texto | Artículos esperados | Obtenidos | Consecutivos | Intercalados (bis) | Chunks | "
            "Artículos divididos | Anexos con texto | Notas Infoleg | Resultado |"
        ),
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        lineas.append(
            f"| {f['norma']} | {f['texto']} | {f['esperados']} | {f['obtenidos']} | "
            f"{'sí' if f['consecutivos'] else 'no'} | {f['intercalados']} | {f['chunks']} | "
            f"{f['divididos']} | "
            f"{f['anexos']} | {f['notas']} | {'✅' if f['ok'] else '❌'} |"
        )
    total_ok = sum(f["ok"] for f in filas)
    lineas += ["", f"**{total_ok} de {len(filas)} normas coinciden.**", ""]
    return "\n".join(lineas)


if __name__ == "__main__":
    app()
