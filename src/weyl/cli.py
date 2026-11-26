"""CLI de WEYL — Diffing semántico y comparación estructural en C."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

import typer
from yutani.cli import crear_app
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from weyl import __version__
from weyl.core.differ import comparar_archivos_c

console = Console()
err_console = Console(stderr=True)

# Contrato de línea de comandos del ecosistema (-h/--help, --version/-v, errores de datos como
# mensajes) y textos de Typer en español, desde yutani (N-ECO-14).
app = crear_app(
    "weyl",
    __version__,
    "⚖️ WEYL — Herramienta de diffing semántico y comparación estructural (por bloques y funciones) entre códigos C.",
    add_completion=True,
)


SCHEMA_VERSION = "1.0.0"
JSON_OPT = "Emitir el resultado en JSON versionado (schema_version)."


def _emitir_json(comando: str, datos: dict) -> None:
    """Imprime `datos` como JSON con el envoltorio común de los comandos de weyl."""
    payload = {"schema_version": SCHEMA_VERSION, "herramienta": "weyl", "comando": comando}
    payload.update(datos)
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def generar_seccion_markdown(reporte) -> str:
    """Genera sección de comparación semántica y diffing estructural para Dredd."""
    status = "ok" if reporte.similitud_global >= 0.7 else "fail"
    lines = [
        f"<!-- dredd-section: weyl, tool=weyl, version=1.0.0, status={status} -->\n",
        "## Comparación Semántica con Solución Canónica (Weyl)\n",
    ]
    lines.append(f"- **Archivo estudiante:** `{reporte.archivo_estudiante.name}`")
    lines.append(f"- **Archivo solución modelo:** `{reporte.archivo_modelo.name}`")
    lines.append(f"- **Similitud global:** `{reporte.similitud_global * 100:.1f}%`\n")
    if reporte.similitud_global >= 0.9:
        lines.append("> [!TIP]\n> **Alta Correspondencia Estructural:** La entrega replica fielmente la arquitectura y diseño de la solución modelo.\n")
    else:
        lines.append("> [!NOTE]\n> **Divergencia Estructural:** La entrega presenta funciones adicionales, faltantes o algoritmos diferentes.\n")

    if reporte.funciones:
        lines.append("| Función | Estado | Similitud | Líneas (Est / Mod) | Detalle de Diferencias |")
        lines.append("| :--- | :---: | :---: | :---: | :--- |")
        for d in reporte.funciones:
            cambio_raw = d.cambios[0] if d.cambios else "Sin cambios"
            cambio_txt = cambio_raw.replace("|", "&#124;")
            nom_limpio = d.nombre.replace("|", "&#124;")
            lines.append(f"| `{nom_limpio}()` | **{d.estado}** | {d.similitud * 100:.0f}% | {d.lineas_estudiante} / {d.lineas_modelo} | {cambio_txt} |")
        lines.append("")
    return "\n".join(lines)


@app.command("diff")
@app.command("check")
def diff_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    side_by_side: bool = typer.Option(False, "--side-by-side", "-s", help="Visualizar comparación lado a lado en dos columnas."),
    alpha_norm: bool = typer.Option(False, "--alpha", "-a", help="Activar normalización de identificadores (Alpha-Equivalence)."),
    json_output: bool = typer.Option(False, "--json", help="Salida en formato JSON."),
    output_md: Optional[Path] = typer.Option(None, "--md", "--output-md", "-o", help="Generar sección de reporte en formato Markdown para fusión en Dredd."),
) -> None:
    """Compara semánticamente ambos códigos función por función."""
    if not estudiante.is_file():
        err_console.print(f"[red]Error:[/red] No se encontró el archivo del estudiante: '{estudiante}'.")
        raise typer.Exit(code=2)
    if not modelo.is_file():
        err_console.print(f"[red]Error:[/red] No se encontró la solución modelo: '{modelo}'.")
        raise typer.Exit(code=2)

    reporte = comparar_archivos_c(estudiante, modelo, normalizar_alpha=alpha_norm)

    if output_md:
        md_text = generar_seccion_markdown(reporte)
        output_md.parent.mkdir(parents=True, exist_ok=True)
        output_md.write_text(md_text, encoding="utf-8")
        console.print(f"[green]✓ Sección Markdown generada en:[/green] [cyan]{output_md}[/cyan]")
        raise typer.Exit(code=0)

    if json_output:
        _emitir_json("diff", {k: v for k, v in reporte.to_dict().items() if k != "schema_version"})
        raise typer.Exit(code=0)

    if side_by_side:
        from rich.columns import Columns
        from rich.syntax import Syntax
        c1 = estudiante.read_text(encoding="utf-8", errors="replace")
        c2 = modelo.read_text(encoding="utf-8", errors="replace")
        p1 = Panel(Syntax(c1, "c", line_numbers=True), title=f"Estudiante ({estudiante.name})", border_style="cyan")
        p2 = Panel(Syntax(c2, "c", line_numbers=True), title=f"Modelo ({modelo.name})", border_style="green")
        console.print(Columns([p1, p2]))
        return

    tabla = Table(title=f"Comparación Semántica: {estudiante.name} vs {modelo.name}")
    tabla.add_column("Función", style="bold cyan")
    tabla.add_column("Estado", justify="center")
    tabla.add_column("Similitud", justify="right")
    tabla.add_column("Líneas (Est/Mod)", justify="center")
    tabla.add_column("Detalle de Cambios")

    for d in reporte.funciones:
        color = "green" if d.estado == "IDENTICA" else "yellow" if d.estado == "MODIFICADA" else "red" if d.estado == "ELIMINADA" else "blue"
        cambio_txt = d.cambios[0] if d.cambios else "Sin cambios"
        tabla.add_row(
            f"{d.nombre}()",
            f"[{color}]{d.estado}[/{color}]",
            f"{d.similitud * 100:.0f}%",
            f"{d.lineas_estudiante} / {d.lineas_modelo}",
            cambio_txt[:50],
        )

    console.print(tabla)


@app.command("doctor")
def doctor_cmd(json_output: bool = typer.Option(False, "--json", help=JSON_OPT)) -> None:
    """Verifica el estado del entorno de diffing semántico WEYL."""
    jplag_ok, jplag_det = False, "yutani.jplag no disponible"
    try:
        from yutani.jplag import jplag_disponible
        jplag_ok, jplag_det = jplag_disponible()
    except ImportError:
        pass

    componentes = [
        {
            "componente": "Extractor estructural",
            "estado": "OK",
            "requerido": True,
            "detalle": "Funciones y bloques por regex y balanceo de llaves (sin AST)",
        },
        {
            "componente": "Motor JPlag (multi-lenguaje)",
            "estado": "OK" if jplag_ok else "OPCIONAL",
            "requerido": False,
            "detalle": jplag_det,
        },
    ]

    if json_output:
        _emitir_json("doctor", {"ok": True, "componentes": componentes})
        return
    tabla = Table(title="🏥 Diagnóstico del Entorno WEYL (doctor)", border_style="cyan")
    tabla.add_column("Componente", style="bold white")
    tabla.add_column("Estado", justify="center")
    tabla.add_column("Detalle")

    # El motor no usa Tree-Sitter: extrae funciones con expresiones regulares y balanceo de
    # llaves sobre el fuente enmascarado (sin comentarios ni literales). Un sondeo de
    # `tree_sitter_c` marcaba "operativo" algo que weyl nunca consulta.
    tabla.add_row(
        "Extractor estructural",
        "[bold green]✓ Operativo[/bold green]",
        "Funciones y bloques por regex y balanceo de llaves (sin AST)",
    )
    tabla.add_row(
        "Motor JPlag (multi-lenguaje)",
        "[bold green]✓ Disponible[/bold green]" if jplag_ok else "[yellow]– Opcional[/yellow]",
        jplag_det,
    )

    console.print(tabla)


@app.command("track")
def track_cmd(
    dir_r1: Path = typer.Argument(..., help="Directorio o archivo de la revisión inicial (r1)."),
    dir_r2: Path = typer.Argument(..., help="Directorio o archivo de la reentrega (r2)."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Analiza la evolución semántica y mejoras introducidas entre revisiones sucesivas de un estudiante."""
    if not dir_r1.exists() or not dir_r2.exists():
        err_console.print(f"[red]Error:[/red] No se encontraron una o ambas rutas de revisión: '{dir_r1}', '{dir_r2}'.")
        raise typer.Exit(code=2)

    if not json_output:
        console.print(f"\n[bold cyan]📈 Seguimiento Evolutivo: {dir_r1.name} ➔ {dir_r2.name}[/bold cyan]\n")

    files_r1 = {f.name: f for f in (dir_r1.glob("*.c") if dir_r1.is_dir() else [dir_r1])}
    files_r2 = {f.name: f for f in (dir_r2.glob("*.c") if dir_r2.is_dir() else [dir_r2])}

    comunes = set(files_r1.keys()) & set(files_r2.keys())
    if not comunes:
        if json_output:
            _emitir_json("track", {"archivos": []})
            return
        console.print("[yellow]No se encontraron archivos C coincidentes entre ambas revisiones.[/yellow]")
        return

    if json_output:
        archivos = []
        for fname in sorted(comunes):
            rep = comparar_archivos_c(files_r1[fname], files_r2[fname])
            archivos.append({"archivo": fname, "funciones": [
                {"nombre": fn.nombre, "estado": fn.estado, "similitud": round(fn.similitud, 2),
                 "cambios": fn.cambios[:5]} for fn in rep.funciones]})
        _emitir_json("track", {"archivos": archivos})
        return

    tabla = Table(title="Evolución de Funciones entre Revisiones")
    tabla.add_column("Archivo / Función", style="bold cyan")
    tabla.add_column("Estado", justify="center")
    tabla.add_column("Similitud", justify="right")
    tabla.add_column("Cambios Detectados")

    for fname in sorted(comunes):
        rep = comparar_archivos_c(files_r1[fname], files_r2[fname])
        for fn in rep.funciones:
            color = "green" if fn.estado == "IDENTICA" else "yellow" if fn.estado == "MODIFICADA" else "red"
            cambio_str = fn.cambios[0] if fn.cambios else "Sin cambios estructurales"
            tabla.add_row(f"{fname}::{fn.nombre}()", f"[{color}]{fn.estado}[/{color}]", f"{fn.similitud * 100:.0f}%", cambio_str)

    console.print(tabla)


@app.command("report")
def report_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Ruta de destino del archivo Markdown."),
) -> None:
    """Genera directamente la sección de reporte Markdown de WEYL para Dredd."""
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print(f"[red]Error:[/red] Uno o ambos archivos no existen.")
        raise typer.Exit(code=2)
    reporte = comparar_archivos_c(estudiante, modelo)
    md_content = generar_seccion_markdown(reporte)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(md_content, encoding="utf-8")
        console.print(f"[green]✓ Reporte Markdown generado en:[/green] [cyan]{output}[/cyan]")
    else:
        print(md_content)


@app.command("check-api")
def check_api_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Verifica que las firmas de funciones respeten los contratos y parámetros de la consigna."""
    from weyl.core.api_checker import comparar_firmas_api
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print(f"[red]Error:[/red] Uno o ambos archivos no existen.")
        raise typer.Exit(code=2)
    discrepancias = comparar_firmas_api(estudiante, modelo, console=Console(quiet=True) if json_output else console)
    if json_output:
        _emitir_json("check-api", {"ok": not discrepancias, "discrepancias": discrepancias})
    if discrepancias:
        raise typer.Exit(code=1)


@app.command("check-complexity")
def check_complexity_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Detecta transformaciones algorítmicas, reducciones de anidación o cambio recursión/iteración."""
    from weyl.core.complexity import auditar_transformaciones_algoritmicas
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print(f"[red]Error:[/red] Uno o ambos archivos no existen.")
        raise typer.Exit(code=2)
    transformaciones = auditar_transformaciones_algoritmicas(
        estudiante, modelo, console=Console(quiet=True) if json_output else console)
    if json_output:
        _emitir_json("check-complexity", {"transformaciones": transformaciones})


@app.command("detect-orphans")
def detect_orphans_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante a auditar."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Detecta funciones auxiliares huérfanas o código muerto agregado en la entrega."""
    from weyl.core.orphan_detector import detectar_funciones_huerfanas
    if not estudiante.is_file():
        err_console.print(f"[red]Error:[/red] No se encontró el archivo: '{estudiante}'.")
        raise typer.Exit(code=2)
    huerfanas = detectar_funciones_huerfanas(estudiante, console=Console(quiet=True) if json_output else console)
    if json_output:
        _emitir_json("detect-orphans", {"archivo": str(estudiante), "huerfanas": huerfanas})


@app.command("export-html")
def export_html_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    output: Path = typer.Option(Path("weyl_report.html"), "--output", "-o", help="Ruta de destino del reporte HTML interactivo."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Genera un reporte interactivo en formato HTML con diferencias semánticas."""
    from weyl.core.html_report import generar_html_diff
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print(f"[red]Error:[/red] Uno o ambos archivos no existen.")
        raise typer.Exit(code=2)
    reporte = comparar_archivos_c(estudiante, modelo)
    res = generar_html_diff(reporte, output)
    if json_output:
        _emitir_json("export-html", {"salida": str(res), "similitud_global": round(reporte.similitud_global, 2)})
        return
    console.print(f"[bold green]✓ Reporte HTML interactivo generado en:[/bold green] [cyan]{res}[/cyan]")


@app.command("ast-diff")
def ast_diff_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Visualiza en formato jerárquico Rich el árbol de funciones y bloques (no es un AST del compilador)."""
    from weyl.core.ast_analyzer import generar_arbol_ast_diff
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print("[red]Error:[/red] Uno o ambos archivos no existen.")
        raise typer.Exit(code=2)
    if json_output:
        from weyl.core.ast_analyzer import datos_ast_diff
        _emitir_json("ast-diff", {"funciones": datos_ast_diff(estudiante, modelo)})
        return
    arbol = generar_arbol_ast_diff(estudiante, modelo)
    console.print(arbol)


@app.command("matrix")
def matrix_cmd(
    estudiante: Path = typer.Argument(..., help="Código C del estudiante."),
    modelo: Path = typer.Argument(..., help="Código C de la solución modelo."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Genera la matriz cruzada de similitud función por función bajo Alpha-Equivalence."""
    from weyl.core.matrix import calcular_matriz_similitud, renderizar_matriz_rich
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print("[red]Error:[/red] Uno o ambos archivos no existen.")
        raise typer.Exit(code=2)
    matriz = calcular_matriz_similitud(estudiante, modelo)
    if json_output:
        _emitir_json("matrix", {"matriz": matriz})
        return
    renderizar_matriz_rich(matriz, console=console)


@app.command("diff-project")
def diff_project_cmd(
    dir_estudiante: Path = typer.Argument(..., help="Directorio del proyecto del estudiante."),
    dir_modelo: Path = typer.Argument(..., help="Directorio del proyecto modelo."),
    json_output: bool = typer.Option(False, "--json", help="Emitir resultado en JSON."),
) -> None:
    """Realiza diffing semántico modular entre proyectos con múltiples archivos .c."""
    from weyl.core.project_differ import comparar_directorios_modulares
    if not dir_estudiante.is_dir() or not dir_modelo.is_dir():
        err_console.print("[red]Error:[/red] Ambos caminos deben ser directorios válidos.")
        raise typer.Exit(code=2)
    res = comparar_directorios_modulares(dir_estudiante, dir_modelo)
    if json_output:
        _emitir_json("diff-project", res)
        return
    tabla = Table(title=f"Comparación de Proyecto Modular: {dir_estudiante.name} vs {dir_modelo.name}")
    tabla.add_column("Módulo", style="bold cyan")
    tabla.add_column("Estado", justify="center")
    tabla.add_column("Similitud", justify="right")
    tabla.add_column("Detalle")
    for m in res["modulos"]:
        col = "green" if m["estado"] == "COINCIDENTE" else "yellow" if m["estado"] == "DIVERGENTE" else "red"
        det = m.get("detalle") or f"Funciones: {m.get('funciones_estudiante')} vs {m.get('funciones_modelo')}"
        tabla.add_row(m["archivo"], f"[{col}]{m['estado']}[/{col}]", f"{m['similitud']}%", det)
    console.print(tabla)
    console.print(f"[bold]Similitud promedio del proyecto:[/bold] [cyan]{res['similitud_promedio_pct']}%[/cyan]")


@app.command("audit-memory")
def audit_memory_cmd(
    revision1: Path = typer.Argument(..., help="Directorio o archivo de la revisión 1."),
    revision2: Path = typer.Argument(..., help="Directorio o archivo de la revisión 2."),
    json_output: bool = typer.Option(False, "--json", help="Emitir resultado en JSON."),
) -> None:
    """Audita cambios en llamadas a malloc, calloc, realloc y free entre dos revisiones."""
    from weyl.core.project_differ import auditar_gestion_memoria_revisiones
    if not revision1.exists() or not revision2.exists():
        err_console.print("[red]Error:[/red] Ambas rutas deben existir.")
        raise typer.Exit(code=2)
    res = auditar_gestion_memoria_revisiones(revision1, revision2)
    if json_output:
        _emitir_json("audit-memory", res)
        return
    tabla = Table(title="Auditoría de Gestión de Memoria entre Revisiones")
    tabla.add_column("Revisión", style="bold cyan")
    tabla.add_column("malloc / calloc / realloc", justify="center")
    tabla.add_column("free()", justify="center")
    tabla.add_column("Balance Neto", justify="right")
    tabla.add_row("R1 (Previa)", f"{res['r1']['malloc']} / {res['r1']['calloc']} / {res['r1']['realloc']}", str(res['r1']['free']), str(res['r1']['balance_neto']))
    tabla.add_row("R2 (Reentrega)", f"{res['r2']['malloc']} / {res['r2']['calloc']} / {res['r2']['realloc']}", str(res['r2']['free']), str(res['r2']['balance_neto']))
    console.print(tabla)
    color = "green" if res["mejora_balance"] else "yellow"
    console.print(Panel(f"[{color}]{res['detalle']}[/{color}]", title="Diagnóstico de Evolución de Memoria", border_style=color))


@app.command("suggest")
def suggest_cmd(
    estudiante: Path = typer.Argument(..., help="Código C de la entrega."),
    modelo: Path = typer.Argument(..., help="Solución modelo."),
    docente: bool = typer.Option(False, "--docente", help="Confirmar que la salida es para el docente (se basa en la solución)."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Sugerencias de refactorización comparando con la solución modelo (solo en modo docente)."""
    if not docente:
        err_console.print("[red]Error:[/red] estas sugerencias se basan en la solución modelo: son para el docente. "
                          "Confirmalo con --docente.")
        raise typer.Exit(code=2)
    if not estudiante.is_file() or not modelo.is_file():
        err_console.print("[red]Error:[/red] Ambos archivos deben existir.")
        raise typer.Exit(code=2)
    from weyl.core.sugerencias import sugerir

    sugerencias = sugerir(estudiante, modelo)
    if json_output:
        _emitir_json("suggest", {"sugerencias": [s.__dict__ for s in sugerencias]})
        return
    if not sugerencias:
        console.print("[green]Sin sugerencias: las funciones comunes tienen una estructura parecida a la solución.[/green]")
        return
    tabla = Table(title="Sugerencias de refactorización (solo docente)")
    for col in ("Función", "Aspecto", "Detalle"):
        tabla.add_column(col)
    for s in sugerencias:
        tabla.add_row(s.funcion, s.aspecto, s.detalle)
    console.print(tabla)


@app.command("similarity")
def similarity_cmd(
    entrega1: Path = typer.Argument(..., help="Código C de la primera entrega."),
    entrega2: Path = typer.Argument(..., help="Código C de la segunda entrega."),
    umbral: float = typer.Option(90.0, "--threshold", "-t", help="Umbral de similitud porcentual para marcar los archivos como muy parecidos."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Similitud estructural entre dos archivos, resistente a renombrar variables y reordenar.

    Compara dos archivos. El plagio en una cohorte completa (todos contra todos, con informe) es
    de `dredd plagiarism` (N-ECO-12).
    """
    _similitud(entrega1, entrega2, umbral, json_output, "similarity")


@app.command("cohort")
def cohort_cmd(
    directorio: Path = typer.Argument(..., exists=True, file_okay=False, help="Carpeta con una subcarpeta (o un .c suelto) por entrega."),
    umbral: float = typer.Option(90.0, "--threshold", "-t", min=0.0, max=100.0, help="Similitud (%) a partir de la cual dos entregas van al mismo grupo."),
    plantilla: Optional[Path] = typer.Option(None, "--plantilla", exists=True, help="Código de la cátedra (archivo o carpeta) a descontar de cada entrega."),
    comunes: float = typer.Option(0.5, "--comunes", min=0.0, max=1.0, help="Descontar lo que está en al menos esta fracción de las entregas (desde 4 entregas; 0 no descuenta)."),
    csv_salida: Optional[Path] = typer.Option(None, "--csv", help="Escribir la matriz completa en este CSV."),
    engine: str = typer.Option("ast", "--engine", help="Motor de similitud: ast (Tree-sitter interno) o jplag (multi-lenguaje)."),
    lang: str = typer.Option("c", "--lang", help="Lenguaje de las entregas cuando se usa --engine jplag (c, python, java)."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Matriz de similitud de un lote de entregas sobre el AST o JPlag: todas contra todas.

    Renombrar y reordenar funciones no cambia el resultado, y lo que comparte la mayoría del lote no
    cuenta. Es un indicio para mirar a mano, no una prueba de copia. El informe de una cohorte evaluada es de `dredd cluster-errors --similitud`.
    """
    from weyl.core.similitud_ast import comparar_lote, entregas_de_directorio, matriz_csv

    datos: dict[str, Any]
    if engine == "jplag":
        from yutani.jplag import ejecutar_jplag
        try:
            pares = ejecutar_jplag(directorio, lenguaje=lang, codigo_base=plantilla, umbral=umbral / 100.0)
        except Exception as exc:
            err_console.print(f"[red]Error al ejecutar JPlag:[/red] {exc}")
            raise typer.Exit(code=2) from exc
        entregas = sorted({p["entrega_a"] for p in pares} | {p["entrega_b"] for p in pares})
        matriz: dict[str, dict[str, float]] = {e: {o: (100.0 if e == o else 0.0) for o in entregas} for e in entregas}
        grupos = []
        for p in pares:
            a, b, sim = p["entrega_a"], p["entrega_b"], p["similitud_pct"]
            matriz[a][b] = matriz[b][a] = sim
            grupos.append({"entregas": [a, b], "similitud_min": sim, "similitud_max": sim})
        datos = {
            "motor": "jplag",
            "entregas": len(entregas) or len(list(directorio.iterdir())),
            "grupos": grupos,
            "matriz": matriz,
            "pares": pares,
            "sin_codigo": [],
        }
    else:
        datos = comparar_lote(entregas_de_directorio(directorio), umbral=umbral, plantilla=plantilla, comunes=comunes)
    if csv_salida:
        csv_salida.parent.mkdir(parents=True, exist_ok=True)
        csv_salida.write_text(matriz_csv(datos["matriz"]), encoding="utf-8")
    if json_output:
        _emitir_json("cohort", datos)
        return
    if not datos["entregas"]:
        console.print(f"[yellow]No hay entregas con código C en {directorio}.[/yellow]")
        return
    if datos["grupos"]:
        tabla = Table(title=f"Entregas parecidas (≥ {umbral:g} %)")
        for columna in ("Grupo", "Entregas", "Similitud %"):
            tabla.add_column(columna)
        for i, grupo in enumerate(datos["grupos"], 1):
            tabla.add_row(str(i), ", ".join(grupo["entregas"]), f"{grupo['similitud_min']:g}–{grupo['similitud_max']:g}")
        console.print(tabla)
    else:
        console.print(f"[green]{datos['entregas']} entregas comparadas: ningún par supera el {umbral:g} %.[/green]")
    if datos["sin_codigo"]:
        console.print(f"[dim]Sin código propio para comparar: {', '.join(datos['sin_codigo'])}.[/dim]")
    if csv_salida:
        console.print(f"[dim]Matriz completa: {csv_salida}[/dim]")


@app.command("check-plagiarism", hidden=True)
def check_plagiarism_cmd(
    entrega1: Path = typer.Argument(..., help="Código C de la primera entrega."),
    entrega2: Path = typer.Argument(..., help="Código C de la segunda entrega."),
    umbral: float = typer.Option(90.0, "--threshold", "-t", help="Umbral de similitud porcentual para sospecha de copia."),
    json_output: bool = typer.Option(False, "--json", help=JSON_OPT),
) -> None:
    """Alias anterior de `weyl similarity` (se va a retirar)."""
    err_console.print("[yellow]Aviso:[/yellow] `weyl check-plagiarism` pasa a llamarse `weyl similarity` (similitud "
                      "estructural entre dos archivos); el plagio en una cohorte es de `dredd plagiarism`. "
                      "Este alias se va a retirar.")
    _similitud(entrega1, entrega2, umbral, json_output, "check-plagiarism")


def _similitud(entrega1: Path, entrega2: Path, umbral: float, json_output: bool, comando: str) -> None:
    from weyl.core.alpha_equiv import normalizar_alpha_equivalencia
    import difflib
    if not entrega1.is_file() or not entrega2.is_file():
        err_console.print("[red]Error:[/red] Ambos archivos deben existir.")
        raise typer.Exit(code=2)
    txt1 = entrega1.read_text(encoding="utf-8", errors="replace")
    txt2 = entrega2.read_text(encoding="utf-8", errors="replace")
    norm1 = normalizar_alpha_equivalencia(txt1)
    norm2 = normalizar_alpha_equivalencia(txt2)
    ratio = difflib.SequenceMatcher(None, norm1, norm2).ratio() * 100.0

    if json_output:
        # `sospechoso` se conserva por compatibilidad; `similares` es el nombre nuevo.
        _emitir_json(comando, {"similitud_pct": round(ratio, 1), "umbral_pct": umbral,
                               "similares": ratio >= umbral, "sospechoso": ratio >= umbral})
        raise typer.Exit(code=1 if ratio >= umbral else 0)

    color = "red" if ratio >= umbral else "green"
    console.print(Panel(
        f"Similitud estructural (con nombres normalizados): [bold {color}]{ratio:.1f}%[/bold {color}]\n"
        f"Umbral: [yellow]{umbral:.1f}%[/yellow]\n"
        f"Resultado: {'🚨 Estructura casi idéntica: revisalo a mano (para toda la cohorte, `dredd plagiarism`)' if ratio >= umbral else '✓ Código suficientemente diferenciado'}",
        title="Similitud estructural",
        border_style=color,
    ))
    raise typer.Exit(code=1 if ratio >= umbral else 0)


def main() -> None:
    app()


if __name__ == "__main__":
    main()


