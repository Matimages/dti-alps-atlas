# report/

Informe final del proyecto (BME423), en LaTeX, y su PDF.

| Archivo | Qué es |
|---|---|
| `main.tex`, `main.pdf` | Informe completo (pseudo-paper). |
| `resumen.tex`, `resumen.pdf` | Resumen de 2 páginas para los compañeros (presentación del jueves 2026-12-03). |
| `referencias.bib` | Bibliografía BibTeX. Los artículos se verificaron en PubMed (PMID y DOI). |
| `figuras/` | De `resultados_app/sub-control01_ses-01/` (versión 1.0): `qc_eddy.png`, `qc_registro.png`, `qc_dti.png`, `qc_alps.png`, `qc_movimiento.png`; de `resultados_app/`: `atlas_candidatos.png`; de `analisis/estadisticas.py` (lote de 50 DWI): `ba_sesiones_todos.png`, `ba_atlas_expertos.png`, `grupos.png`. |

Los números de la sección de resultados salen de `analisis/estadisticas.py` (ver su docstring).

## Compilar

Con XeLaTeX + BibTeX. Se verificó con [Tectonic](https://tectonic-typesetting.github.io) 0.17.0, que descarga solo
los paquetes que necesita:

```bash
cd report
tectonic -X compile main.tex
tectonic -X compile resumen.tex
```

En Overleaf: subir la carpeta `report/` como `.zip` (**New Project → Upload Project**), elegir `main.tex` o
`resumen.tex` como documento principal y **Compiler: XeLaTeX**. El preámbulo también admite pdfLaTeX, pero se probó con
XeLaTeX.

## Marcadores

- `\supuesto`: decisión sin fuente directa, igual que en `docs/decisiones.md`.
- `\pendiente{...}` (rojo): no queda ninguno.
