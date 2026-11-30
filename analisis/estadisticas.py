"""Estadísticas del lote de 50 DWI de ds001378: las tablas y figuras de resultados del informe (report/).

Entradas:
- carpeta con un subdirectorio por DWI procesado (sub-XX_ses-0Y, con alps.csv y los archivos del QC); por defecto
  resultados_app/, o el primer argumento;
- participants.tsv de ds001378, en la carpeta del dataset indicada por la variable DTI_ALPS_DATASET;
- tablas de los neurorradiólogos (no públicas): ver alps/expertos.py (variable DTI_ALPS_EXPERTOS).
Salidas en salidas/estadisticas/ (no versionado): resultados.md, resultados.json, alps_50.csv y las figuras.

Fuentes:
- ICC: modelo de dos vías, efectos aleatorios, acuerdo absoluto, medida única, ICC(A,1) (McGraw & Wong 1996;
  = ICC(2,1) de Shrout & Fleiss 1979). Es el que usan Marín et al. 2025 (entre neurorradiólogos) y Liu, Barisano
  et al. 2024 (test-retest e inter-evaluador). IC 95 % con las fórmulas de McGraw & Wong 1996.
  Interpretación: < 0.5 pobre, 0.5-0.75 moderada, 0.75-0.9 buena, > 0.9 excelente (Koo & Li 2016, citado por ambos).
- Bland-Altman: Liu et al. 2024 (Figs. 3, 5 y 7). Límites de acuerdo = media de la diferencia ± 1.96 DE.
- Controles vs SCA: Mann-Whitney bilateral (aprobado por el autor; SUPUESTO: no hay fuente del área para este dataset).
ALPS con 2 decimales, como Marín et al. 2025.
Uso (desde la raíz del repositorio): DTI_ALPS_DATASET=<ruta a ds001378> python analisis/estadisticas.py [carpeta]
"""
import csv
import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from alps import calidad, expertos  # noqa: E402

RES = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "resultados_app"
OUT = RAIZ / "salidas" / "estadisticas"
OUT.mkdir(parents=True, exist_ok=True)
PART = Path(os.environ.get("DTI_ALPS_DATASET", "")) / "participants.tsv"


def icc_a1(y):
    """ICC(A,1) e IC 95 % (McGraw & Wong 1996) para una matriz n sujetos × k mediciones sin faltantes."""
    y = np.asarray(y, float)
    n, k = y.shape
    g = y.mean()
    msr = k * ((y.mean(1) - g) ** 2).sum() / (n - 1)
    msc = n * ((y.mean(0) - g) ** 2).sum() / (k - 1)
    mse = ((y - y.mean(1, keepdims=True) - y.mean(0, keepdims=True) + g) ** 2).sum() / ((n - 1) * (k - 1))
    icc = (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n)
    a = k * icc / (n * (1 - icc))
    b = 1 + k * icc * (n - 1) / (n * (1 - icc))
    v = (a * msc + b * mse) ** 2 / ((a * msc) ** 2 / (k - 1) + (b * mse) ** 2 / ((n - 1) * (k - 1)))
    fs, fi = stats.f.ppf(0.975, n - 1, v), stats.f.ppf(0.975, v, n - 1)
    bajo = n * (msr - fs * mse) / (fs * (k * msc + (k * n - k - n) * mse) + n * msr)
    alto = n * (fi * msr - mse) / (k * msc + (k * n - k - n) * mse + n * fi * msr)
    return icc, bajo, alto


def bland_altman(a, b, titulo, ruta, nombres=("A", "B")):
    a, b = np.asarray(a), np.asarray(b)
    m, d = (a + b) / 2, a - b
    sesgo, de = d.mean(), d.std(ddof=1)
    fig, ax = plt.subplots(figsize=(5.5, 4))
    ax.scatter(m, d, s=18, color="#2b6cb0")
    for y, estilo in ((sesgo, "-"), (sesgo + 1.96 * de, "--"), (sesgo - 1.96 * de, "--")):
        ax.axhline(y, color="gray", ls=estilo, lw=1)
    ax.set_xlabel(f"Media de {nombres[0]} y {nombres[1]} (ALPS)")
    ax.set_ylabel(f"{nombres[0]} − {nombres[1]}")
    ax.set_title(f"{titulo}\nsesgo {sesgo:+.2f}, límites {sesgo - 1.96 * de:+.2f} a {sesgo + 1.96 * de:+.2f}", fontsize=10)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    return {"sesgo": sesgo, "de": de, "lim_inf": sesgo - 1.96 * de, "lim_sup": sesgo + 1.96 * de, "n": len(d)}


def f2(x):
    return f"{x:.2f}"


def leer_alps():
    """{id: {alps, alps_L, alps_R}} de todos los sujetos procesados."""
    out = {}
    for c in sorted(RES.glob("sub-*_ses-0*")):
        fila = next(csv.DictReader(open(c / "alps.csv")))
        out[c.name] = {k: float(fila[k]) for k in ("alps", "alps_L", "alps_R")}
    return out


def main():
    alps = leer_alps()
    part = {r["participant_id"]: r for r in csv.DictReader(open(PART), delimiter="\t")}
    grupo = lambda s: "control" if "control" in s else "SCA"  # noqa: E731
    sujetos = sorted({i.split("_")[0] for i in alps})
    r = {"n_dwi": len(alps)}
    lineas = [f"# Estadísticas del lote ({len(alps)} DWI de ds001378, código v1.0)\n"]

    # 1. Descriptivos
    lineas.append("## 1. ALPS por grupo y sesión (media ± DE [mín, máx])\n")
    for g in ("control", "SCA"):
        for ses in ("ses-01", "ses-02"):
            v = np.array([alps[f"{s}_{ses}"]["alps"] for s in sujetos if grupo(s) == g])
            edades = [float(part[s]["age_exam_ses01"]) for s in sujetos if grupo(s) == g]
            lineas.append(f"- {g} {ses}: {f2(v.mean())} ± {f2(v.std(ddof=1))} [{f2(v.min())}, {f2(v.max())}], n = {len(v)}"
                          + (f"; edad ses-01 {np.mean(edades):.1f} ± {np.std(edades, ddof=1):.1f} años" if ses == "ses-01" else ""))
    dias = np.array([float(part[s]["days_interval_between_ses01_and_ses02"]) for s in sujetos])
    lineas.append(f"- Intervalo entre sesiones: {dias.min() / 365.25:.1f} a {dias.max() / 365.25:.1f} años "
                  f"(mediana {np.median(dias) / 365.25:.1f})\n")

    # 2. Entre sesiones
    lineas.append("## 2. Concordancia entre sesiones (ses-01 vs ses-02), ICC(A,1) y Bland-Altman\n")
    for nombre, grupo_s in (("todos", sujetos), ("controles", [s for s in sujetos if grupo(s) == "control"]),
                            ("SCA", [s for s in sujetos if grupo(s) == "SCA"])):
        y = np.array([[alps[f"{s}_ses-01"]["alps"], alps[f"{s}_ses-02"]["alps"]] for s in grupo_s])
        icc, lo, hi = icc_a1(y)
        ba = bland_altman(y[:, 0], y[:, 1], f"Sesión 1 vs sesión 2 ({nombre}, n = {len(y)})",
                          OUT / f"ba_sesiones_{nombre}.png", ("ses-01", "ses-02"))
        r[f"sesiones_{nombre}"] = {"icc": icc, "ic95": [lo, hi], **ba}
        lineas.append(f"- {nombre} (n = {len(y)}): ICC = {f2(icc)} [IC 95 % {f2(lo)}; {f2(hi)}]; "
                      f"Bland-Altman sesgo {ba['sesgo']:+.2f}, límites {ba['lim_inf']:+.2f} a {ba['lim_sup']:+.2f}")
    lineas.append("")

    # 3. Atlas vs neurorradiólogos (16 controles ses-01)
    lineas.append("## 3. Atlas vs neurorradiólogos (16 controles ses-01)\n")
    # Unidad = hemisferio (16 sujetos × L/R), como read_alps.m de Marín et al. 2025, que calcula un ALPS por hemisferio.
    # Un hemisferio sin sus dos ROIs nombradas queda sin valor para ese experto (alps/expertos.py).
    lineas.append("Unidad: hemisferio (16 sujetos × izquierdo/derecho), como `read_alps.m` de Marín et al. 2025.\n")
    filas = []
    for s in sujetos:
        if grupo(s) != "control":
            continue
        e = expertos.alps_expertos(f"{s}_ses-01")
        for h in ("L", "R"):
            filas.append((s, alps[f"{s}_ses-01"][f"alps_{h}"],
                          {x: (e.get(x) or {}).get(f"alps_{h}") for x in expertos.EXPERTOS}))
    completos = [f for f in filas if all(v is not None for v in f[2].values())]
    y4 = np.array([[f[2][x] for x in expertos.EXPERTOS] for f in completos])
    icc, lo, hi = icc_a1(y4)
    r["entre_expertos"] = {"icc": icc, "ic95": [lo, hi], "n": len(y4)}
    lineas.append(f"- Entre los 4 neurorradiólogos (hemisferios con las 4 mediciones, n = {len(y4)}): "
                  f"ICC = {f2(icc)} [{f2(lo)}; {f2(hi)}] (Marín et al. 2025 reportan 0.34)")
    for x in expertos.EXPERTOS:
        par = np.array([[f[1], f[2][x]] for f in filas if f[2][x] is not None])
        icc, lo, hi = icc_a1(par)
        r[f"atlas_vs_{x}"] = {"icc": icc, "ic95": [lo, hi], "n": len(par)}
        lineas.append(f"- Atlas vs {x} (n = {len(par)} hemisferios): ICC = {f2(icc)} [{f2(lo)}; {f2(hi)}]; "
                      f"{x} {f2(par[:, 1].mean())} ± {f2(par[:, 1].std(ddof=1))}")
    media_exp = np.array([np.mean([v for v in f[2].values() if v is not None]) for f in filas])
    atlas_h = np.array([f[1] for f in filas])
    icc, lo, hi = icc_a1(np.column_stack([atlas_h, media_exp]))
    ba = bland_altman(atlas_h, media_exp, f"Atlas vs promedio de los neurorradiólogos (n = {len(filas)} hemisferios)",
                      OUT / "ba_atlas_expertos.png", ("atlas", "expertos"))
    r["atlas_vs_media_expertos"] = {"icc": icc, "ic95": [lo, hi], **ba}
    lineas.append(f"- Atlas vs promedio de los expertos disponibles (n = {len(filas)}): ICC = {f2(icc)} [{f2(lo)}; {f2(hi)}]; "
                  f"Bland-Altman sesgo {ba['sesgo']:+.2f}, límites {ba['lim_inf']:+.2f} a {ba['lim_sup']:+.2f}")
    lineas.append(f"- Atlas {f2(atlas_h.mean())} ± {f2(atlas_h.std(ddof=1))}; "
                  f"promedio expertos {f2(media_exp.mean())} ± {f2(media_exp.std(ddof=1))}\n")

    # 4. Controles vs SCA (ses-01)
    lineas.append("## 4. Controles vs SCA por sesión, Mann-Whitney bilateral\n")
    fig, ax = plt.subplots(figsize=(5, 4))
    for i, ses in enumerate(("ses-01", "ses-02")):
        c = [alps[f"{s}_{ses}"]["alps"] for s in sujetos if grupo(s) == "control"]
        a = [alps[f"{s}_{ses}"]["alps"] for s in sujetos if grupo(s) == "SCA"]
        u, p = stats.mannwhitneyu(c, a, alternative="two-sided")
        r[f"grupos_{ses}"] = {"U": u, "p": p, "n_control": len(c), "n_sca": len(a)}
        lineas.append(f"- {ses}: control {f2(np.median(c))} vs SCA {f2(np.median(a))} (medianas); U = {u:.0f}, p = {p:.3f}")
        ax.boxplot([c, a], positions=[3 * i + 1, 3 * i + 2], widths=0.7)
    ax.set_xticks([1, 2, 4, 5], ["Control\nses-01", "SCA\nses-01", "Control\nses-02", "SCA\nses-02"])
    ax.set_ylabel("ALPS")
    fig.tight_layout()
    fig.savefig(OUT / "grupos.png", dpi=150)
    plt.close(fig)
    lineas.append("")

    # 5. Control de calidad en los 50
    lineas.append("## 5. Semáforo de calidad en los 50 DWI\n")
    conteo, marcados = {}, []
    for c in sorted(RES.glob("sub-*_ses-0*")):
        q = calidad.leer(c)
        for k, color in q["semaforo"].items():
            conteo.setdefault(k, {}).setdefault(color, 0)
            conteo[k][color] += 1
        malos = {k: v for k, v in q["semaforo"].items() if v in ("amarillo", "rojo")}
        if malos:
            marcados.append(f"  - {c.name} (ALPS {f2(alps[c.name]['alps'])}): "
                            + ", ".join(f"{calidad.METRICAS[k][0]} {v}" for k, v in malos.items()))
    for k, cont in conteo.items():
        lineas.append(f"- {calidad.METRICAS[k][0]}: " + ", ".join(f"{v} {n}" for v, n in sorted(cont.items())))
    lineas.append(f"- DWI con algún amarillo o rojo: {len(marcados)}")
    lineas += marcados
    r["qc_conteo"] = conteo

    (OUT / "resultados.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    (OUT / "resultados.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    with open(OUT / "alps_50.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "grupo", "alps_L", "alps_R", "alps"])
        for i, v in alps.items():
            w.writerow([i, grupo(i), v["alps_L"], v["alps_R"], v["alps"]])
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
