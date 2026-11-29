"""Control de calidad (QC): números y figuras para decidir si confiar en el ALPS de un sujeto.

Solo lee archivos que el pipeline ya deja en la carpeta del sujeto; no reprocesa (sirve para sujetos procesados antes).
1. Movimiento (eddy): desplazamiento RMS absoluto y relativo medio (`eddy.eddy_movement_rms`, columnas 1 y 2, sin el
   volumen de referencia) y % de volúmenes outlier entre los volúmenes con b > 0. eddy evalúa la señal corte a corte
   (`eddy.eddy_outlier_map`: fila = volumen, columna = corte); un volumen cuenta como outlier si eddy marcó al menos uno
   de sus cortes. Métricas de movimiento y outliers de QUAD (Bastiani et al. 2019, NeuroImage 184:801-12,
   doi:10.1016/j.neuroimage.2018.09.073).
2. Registro: correlación de Pearson entre el FA del sujeto llevado al atlas (`fa_sujeto_en_atlas.nii.gz`) y el FA del
   atlas, en los vóxeles con FA del atlas > 0.1 (la misma de alps/informe.py). DSI Studio reporta la correlación con el
   template como bondad de ajuste del registro (`--export_r`, https://dsi-studio.labsolver.org/doc/cli_reg.html); no da
   un umbral. Figura: contorno del atlas (FA = 0.3, solo visual) sobre el FA del sujeto.
3. ROIs: en cada esfera, % de vóxeles cuya dirección principal (V1 del tensor en el atlas) va en el eje que supone el
   índice ALPS: z (cráneo-caudal) en proyección (SCR) e y (antero-posterior) en asociación (SLF) (Taoka et al. 2017).
   Más el FA medio. V1 y la codificación de ejes son las del color-FA de alps/tensor.py.
Semáforo, SUPUESTO (umbral empírico, sin fuente): amarillo si la métrica sale de media ± 2 DE de los controles ses-01
de ds001378, rojo si sale de ± 3 DE; solo en la dirección mala. Los umbrales están en alps/umbrales_qc.json y se
recalculan con `python -m alps.calidad --umbrales <carpetas>`.

Uso: python -m alps.calidad <carpeta_sujeto> [...]  (escribe calidad.json, qc_registro.png y qc_movimiento.png)
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np

from . import registro, rois

UMBRALES = Path(__file__).with_name("umbrales_qc.json")
EJE_ESPERADO = {"SCR": 2, "SLF": 1}  # índice del eje de V1: 1 = y (antero-posterior), 2 = z (cráneo-caudal)
# métrica: (etiqueta, unidad, dirección mala: +1 = alto es malo, -1 = bajo es malo)
METRICAS = {"mov_abs": ("Movimiento absoluto medio", "mm", 1),
            "mov_rel": ("Movimiento relativo medio", "mm", 1),
            "vol_outlier_pct": ("Volúmenes outlier", "%", 1),
            "r_registro": ("Correlación FA sujeto vs atlas", "", -1),
            "roi_eje_min": ("V1 en el eje esperado (peor ROI)", "%", -1),
            "roi_fa_min": ("FA medio (peor ROI)", "", -1)}


def _movimiento(c):
    rms = np.loadtxt(c / "eddy.eddy_movement_rms")
    mapa = np.loadtxt(c / "eddy.eddy_outlier_map", skiprows=1)  # fila = volumen, columna = corte (1 = outlier)
    dw = np.loadtxt(c / "dwi_atlas.bval", ndmin=1) > 50
    return rms, mapa, {"mov_abs": rms[1:, 0].mean(), "mov_rel": rms[1:, 1].mean(),
                       "vol_outlier_pct": 100 * (mapa[dw].sum(1) > 0).mean()}


def _rois(c, esferas):
    t = {m: nib.load(str(c / f"dti.fz.{m}.nii.gz")).get_fdata(dtype="float32")
         for m in ("fa", "txx", "txy", "txz", "tyy", "tyz", "tzz")}
    filas = []
    for nombre, mascara in esferas.items():
        tensor = np.stack([np.stack([t[a][mascara], t[b][mascara], t[d][mascara]], -1) for a, b, d in
                           (("txx", "txy", "txz"), ("txy", "tyy", "tyz"), ("txz", "tyz", "tzz"))], -2)
        v1 = np.linalg.eigh(tensor)[1][:, :, -1]  # autovector del mayor autovalor
        tipo = nombre.split("_")[1]
        filas.append({"ROI": nombre, "Fibras": "proyección (z)" if tipo == "SCR" else "asociación (y)",
                      "V1 en el eje esperado (%)": round(100 * np.mean(np.abs(v1).argmax(1) == EJE_ESPERADO[tipo]), 1),
                      "FA medio": round(float(t["fa"][mascara].mean()), 3)})
    return filas


def _figura_registro(fa, template, ruta, r):
    """FA del sujeto en el atlas con el contorno del FA del atlas: axial y coronal a la altura de las ROIs, y sagital."""
    i, j, k = rois.CENTROS["L_SCR"]
    cortes = [("Axial (altura de las ROIs)", lambda v: v[::-1, :, k].T),
              ("Coronal (altura de las ROIs)", lambda v: v[::-1, j, :].T), ("Sagital (SCR izquierda)", lambda v: v[i, :, :].T)]
    fig, ejes = plt.subplots(1, 3, figsize=(13, 4.8), facecolor="black")
    for ax, (rotulo, corte) in zip(ejes, cortes):
        ax.imshow(corte(fa), origin="lower", cmap="gray", vmin=0, vmax=0.8)
        ax.contour(corte(template), levels=[0.3], colors="#FFB000", linewidths=0.8)
        ax.set_title(rotulo, color="white", fontsize=11)
        ax.set_axis_off()
    fig.suptitle(f"FA del sujeto registrado (gris) y contorno del FA del atlas HCP1065 (amarillo). Correlación r = {r:.2f}"
                 "\nConvención radiológica en axial y coronal", color="white", fontsize=11)
    fig.tight_layout()
    fig.savefig(ruta, dpi=100, facecolor="black")
    plt.close(fig)


def _figura_movimiento(rms, mapa, ruta):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True)
    a1.plot(rms[:, 0], "o-", label="Absoluto (respecto del 1.er volumen)")
    a1.plot(rms[:, 1], "s-", label="Relativo (respecto del volumen anterior)")
    a1.set_ylabel("Desplazamiento RMS (mm)")
    a1.legend(fontsize=9)
    outlier = mapa.sum(1) > 0
    a2.bar(np.arange(len(mapa)), outlier, color="#C0392B")
    for v in np.flatnonzero(outlier):
        a2.text(v, 1.02, f"{int(mapa[v].sum())} corte(s)", ha="center", fontsize=8)
    a2.set_ylim(0, 1.3)
    a2.set_yticks([0, 1], ["no", "sí"])
    a2.set_ylabel("Volumen outlier")
    a2.set_xlabel("Volumen (numeración de eddy, desde 0)")
    fig.suptitle("Movimiento por volumen y volúmenes outlier según FSL eddy")
    fig.tight_layout()
    fig.savefig(ruta, dpi=100)
    plt.close(fig)


def semaforo(metricas, umbrales=None):
    """{métrica: 'verde' | 'amarillo' | 'rojo' | 'sin umbral'} según media ± 2 / 3 DE de los controles (SUPUESTO)."""
    if umbrales is None:
        umbrales = json.loads(UMBRALES.read_text()) if UMBRALES.exists() else {}
    salida = {}
    for clave, (_, _, signo) in METRICAS.items():
        u = umbrales.get(clave)
        if u is None:
            salida[clave] = "sin umbral"
            continue
        desvio = signo * (metricas[clave] - u["media"])  # > 0: hacia el lado malo
        z = desvio / u["de"] if u["de"] > 0 else (np.inf if desvio > 0 else 0)
        salida[clave] = "rojo" if z > 3 else "amarillo" if z > 2 else "verde"
    return salida


def evaluar(carpeta, template=None):
    """Calcula el QC de un sujeto, escribe calidad.json y las figuras, y devuelve el dict de calidad.json."""
    c = Path(carpeta)
    if template is None:
        template = registro.cargar_template()[0]
    rms, mapa, metricas = _movimiento(c)
    fa = nib.load(str(c / "fa_sujeto_en_atlas.nii.gz")).get_fdata(dtype="float32")
    dentro = template > 0.1
    metricas["r_registro"] = float(np.corrcoef(fa[dentro], template[dentro])[0, 1])
    filas = _rois(c, rois.esferas(template.shape))
    metricas["roi_eje_min"] = min(f["V1 en el eje esperado (%)"] for f in filas)
    metricas["roi_fa_min"] = min(f["FA medio"] for f in filas)
    metricas = {k: round(float(v), 4) for k, v in metricas.items()}
    _figura_registro(fa, template, c / "qc_registro.png", metricas["r_registro"])
    _figura_movimiento(rms, mapa, c / "qc_movimiento.png")
    resultado = {"metricas": metricas, "rois": filas, "semaforo": semaforo(metricas)}
    (c / "calidad.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    return resultado


def leer(carpeta):
    """calidad.json del sujeto (con el semáforo recalculado con los umbrales actuales), o None si no existe."""
    ruta = Path(carpeta) / "calidad.json"
    if not ruta.exists():
        return None
    d = json.loads(ruta.read_text(encoding="utf-8"))
    if set(METRICAS) - set(d["metricas"]):  # calidad.json de una versión anterior: hay que recalcularlo
        return None
    d["semaforo"] = semaforo(d["metricas"])
    return d


def calcular_umbrales(carpetas):
    """Media y DE (n − 1) de cada métrica en las carpetas dadas (los controles ses-01), escritas en umbrales_qc.json."""
    valores = [json.loads((Path(c) / "calidad.json").read_text(encoding="utf-8"))["metricas"] for c in carpetas]
    umbrales = {k: {"media": round(float(np.mean([v[k] for v in valores])), 4),
                    "de": round(float(np.std([v[k] for v in valores], ddof=1)), 4), "n": len(valores)} for k in METRICAS}
    UMBRALES.write_text(json.dumps(umbrales, ensure_ascii=False, indent=1), encoding="utf-8")
    return umbrales


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m alps.calidad", description=__doc__.splitlines()[0])
    p.add_argument("carpetas", nargs="+", help="carpetas de sujetos ya procesados")
    p.add_argument("--umbrales", action="store_true", help="recalcula alps/umbrales_qc.json con estas carpetas")
    a = p.parse_args()
    if a.umbrales:
        print(json.dumps(calcular_umbrales(a.carpetas), indent=1))
    else:
        template = registro.cargar_template()[0]
        for carpeta in a.carpetas:
            r = evaluar(carpeta, template)
            print(Path(carpeta).name, r["metricas"], r["semaforo"])
