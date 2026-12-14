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
