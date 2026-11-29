"""App Streamlit delgada: recibe el DWI, llama a alps.pipeline.ejecutar y muestra el resultado con el detalle de cada paso.

Uso: streamlit run app/app.py (Linux o macOS; en Windows, dentro de WSL)
"""
import io
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from alps import __version__, atlas, calidad, indice, informe, tensor  # noqa: E402
from alps.pipeline import _id_desde_ruta, ejecutar  # noqa: E402

RESULTADOS = RAIZ / "resultados_app"
NOMBRES = {"csv": "ALPS (.csv)", "informe": "Informe (.md)", "figura_alps": "Figura ALPS", "figura": "Figura DTI",
           "figura_eddy": "Figura eddy", "rois": "ROIs (NIfTI)", "fa": "FA", "md": "MD", "txx": "Dxx (txx)",
           "tyy": "Dyy (tyy)", "tzz": "Dzz (tzz)"}


def _ruta_local(texto):
    """Acepta rutas de Windows (C:\\...) cuando la app corre en WSL, donde ese disco está en /mnt/c."""
    texto = texto.strip().strip('"')
    windows = re.match(r"^([A-Za-z]):[\\/](.*)$", texto)
    if windows and sys.platform != "win32" and Path("/mnt").is_dir():
        return Path("/mnt", windows[1].lower(), *re.split(r"[\\/]+", windows[2]))
    return Path(texto)


def _archivos(carpeta):
    rutas = {"csv": carpeta / "alps.csv", "informe": carpeta / "informe.md", "figura_alps": carpeta / "qc_alps.png",
             "figura": carpeta / "qc_dti.png", "figura_eddy": carpeta / "qc_eddy.png",
             "rois": carpeta / "rois_atlas.nii.gz", **{m: carpeta / f"dti.fz.{m}.nii.gz" for m in tensor.METRICAS}}
    return {nombre: ruta for nombre, ruta in rutas.items() if ruta.exists()}


GRANDES = ("dwi_atlas.nii.gz", "dwi_atlas.sz", "dti.fz")  # intermedios de cientos de MB que se pueden regenerar


@st.cache_data(max_entries=2)
def _zip_resultados(carpeta, marca):
    """Todos los archivos de la carpeta del sujeto en un .zip, menos GRANDES. `marca` (fecha de alps.csv) renueva la caché."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(Path(carpeta).iterdir()):
            if f.is_file() and f.name not in GRANDES:
                z.write(f, f"{Path(carpeta).name}/{f.name}")
    return buf.getvalue()


def _mostrar_paso(paso, carpeta):
    st.markdown(paso["que_hizo"])
    if paso.get("figura") and (carpeta / paso["figura"]).exists():
        st.image(str(carpeta / paso["figura"]))
    for i in range(0, len(paso["datos"]), 4):  # filas de hasta 4 métricas, para que no se corten
        for col, (etiqueta, valor) in zip(st.columns(4), paso["datos"][i:i + 4]):
            col.metric(etiqueta, valor)
    if paso["tabla"]:
        st.dataframe(paso["tabla"], hide_index=True, width="stretch")
    for nota in paso["notas"]:
        (st.warning if "SUPUESTO" in nota or "outlier" in nota else st.info)(nota)
    if paso["comandos"]:
        with st.expander("Comandos ejecutados (copiados del log)"):
            st.code("\n\n".join(paso["comandos"]), language="bash", wrap_lines=True)
    st.markdown("**Documentación en que se basa**")
    st.markdown("\n".join(f"- [{texto}]({url})" if url else f"- {texto}" for texto, url in paso["fuentes"]))


COLORES = {"verde": ":green[●]", "amarillo": ":orange[●]", "rojo": ":red[●]", "sin umbral": ":gray[●]"}


def _mostrar_calidad(carpeta):
    """Semáforo de alps/calidad.py; lo calcula si el sujeto se procesó antes de que existiera el QC."""
    try:
        qc = calidad.leer(carpeta) or calidad.evaluar(carpeta)
    except Exception as e:  # p. ej. faltan archivos de una corrida antigua
        st.info(f"Sin control de calidad para este sujeto: {e}")
        return
    st.markdown("##### Control de calidad")
    for i, (clave, (etiqueta, unidad, _)) in enumerate(calidad.METRICAS.items()):
        if i % 3 == 0:
            columnas = iter(st.columns(3))
        next(columnas).metric(f"{COLORES[qc['semaforo'][clave]]} {etiqueta}", f"{qc['metricas'][clave]:.2f} {unidad}")
    st.caption("Verde: dentro de media ± 2 DE de los controles de ds001378 (ses-01); amarillo: entre 2 y 3 DE hacia el "
               "lado malo; rojo: más de 3 DE; gris: aún sin umbrales. Umbral empírico (SUPUESTO, ver alps/calidad.py).")
    with st.expander("Figuras y detalle del control de calidad"):
        for figura in ("qc_registro.png", "qc_movimiento.png"):
            st.image(str(carpeta / figura))
        st.dataframe(qc["rois"], hide_index=True, width="stretch")
        st.markdown("Fuentes: movimiento y outliers, Bastiani et al. 2019 (QUAD, FSL eddy); correlación con el template "
                    "como bondad del registro, DSI Studio (`--export_r`); eje esperado de V1 en las ROIs, Taoka et al. 2017.")


def _mostrar_resultado(carpeta, versiones, pasos, fila=None):
    rutas = _archivos(carpeta)
    st.subheader(f"Resultado · {carpeta.name}")
    if fila:
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            c1.metric("ALPS promedio", indice.formato(fila["alps"]))
            c2.metric("Hemisferio izquierdo", indice.formato(fila["alps_L"]))
            c3.metric("Hemisferio derecho", indice.formato(fila["alps_R"]))
    st.image(str(rutas.get("figura_alps", rutas.get("figura"))))
    _mostrar_calidad(carpeta)
    with st.expander("Detalle técnico: qué hizo cada paso, con qué parámetros y en qué documentación se basa"):
        st.caption("Versiones: " + " · ".join(f"{k} {v}" for k, v in versiones.items()))
        for pestaña, paso in zip(st.tabs([p["titulo"] for p in pasos]), pasos):
            with pestaña:
                _mostrar_paso(paso, carpeta)
    st.markdown("##### Descargas")
    st.caption(f"Carpeta: {carpeta}")
    st.download_button("Descargar todo (.zip)", _zip_resultados(str(carpeta), (carpeta / "alps.csv").stat().st_mtime),
                       f"{carpeta.name}_resultados.zip", type="primary",
                       help="Todos los archivos del sujeto (figuras, mapas, logs, informe), sin los intermedios más pesados.")
    lista = list(rutas.items())
    for i in range(0, len(lista), 6):  # filas de hasta 6 botones
        for col, (nombre, ruta) in zip(st.columns(6), lista[i:i + 6]):
            col.download_button(NOMBRES[nombre], ruta.read_bytes(), ruta.name, width="stretch")


st.set_page_config(page_title="DTI-ALPS", page_icon="🧠", layout="wide")
# Estilo: el tema (colores claros, azul) va en app/abrir_app.command; aquí solo el tamaño y color de las cifras.
st.markdown("<style>[data-testid='stMetricValue']{color:#1F4E79;font-weight:600}</style>", unsafe_allow_html=True)
st.title("Índice DTI-ALPS")
st.markdown("Análisis de la difusividad a lo largo del espacio perivascular (Taoka et al. 2017), propuesto como marcador "
            "de la función glinfática, calculado con un atlas estándar en DTI clínica de 1.5T.")
st.caption("FSL eddy → registro afín al atlas HCP1065 → tensor DTI en el atlas (DSI Studio) → ALPS en las ROIs de "
           f"referencia de Liu et al. 2024 · Magíster BME423, Universidad de Valparaíso · Versión {__version__}")

procesar, candidatos = st.tabs(["Procesar un sujeto", "Atlas y ROIs de referencia"])

with procesar:
    modo = st.radio("Entrada", ["Subir archivos", "Ruta local", "Sujeto ya procesado"], horizontal=True)
    entrada = bval = bvec = id_sujeto = None
    if modo == "Subir archivos":
        archivos = st.file_uploader("Un .zip con DICOM, o un NIfTI (.nii/.nii.gz) junto con su .bval y su .bvec",
                                    accept_multiple_files=True)
        if archivos:
            tmp = Path(tempfile.mkdtemp(prefix="alps_"))
            for a in archivos:
                (tmp / a.name).write_bytes(a.getbuffer())
            nombres = [a.name for a in archivos]
            zips = [n for n in nombres if n.lower().endswith(".zip")]
            niftis = [n for n in nombres if n.lower().endswith((".nii", ".nii.gz"))]
            bvals = [n for n in nombres if n.lower().endswith(".bval")]
            bvecs = [n for n in nombres if n.lower().endswith(".bvec")]
            if len(zips) == 1:
                entrada = tmp / zips[0]
            elif len(niftis) == 1 and len(bvals) == 1 and len(bvecs) == 1:
                entrada, bval, bvec = tmp / niftis[0], tmp / bvals[0], tmp / bvecs[0]
            else:
                st.warning("Sube un .zip DICOM, o exactamente un NIfTI, un .bval y un .bvec.")
    elif modo == "Ruta local":
        ruta = st.text_input("Ruta a un NIfTI DWI (con .bval/.bvec del mismo nombre), carpeta DICOM o .zip DICOM")
        if ruta:
            entrada = _ruta_local(ruta)
            if not entrada.exists():
                st.warning(f"No existe: {entrada}")
                entrada = None
    else:  # ver un sujeto procesado antes, sin volver a correr eddy (~45 min)
        hechos = sorted(p.parent.name for p in RESULTADOS.glob("*/informe.json"))
        elegido = st.selectbox("Sujeto", hechos, index=None, placeholder="Elige un sujeto procesado")
        if elegido:
            st.session_state["resultado"] = (RESULTADOS / elegido, *informe.leer(RESULTADOS / elegido))

    if entrada is not None:
        id_sujeto = st.text_input("Identificador", value=_id_desde_ruta(entrada))

    if modo != "Sujeto ya procesado" and st.button("Procesar", type="primary", disabled=entrada is None):
        with st.status("Procesando…", expanded=True) as estado:
            try:
                r = ejecutar(entrada, RESULTADOS / id_sujeto, bval, bvec, id_sujeto=id_sujeto, avisar=st.write)
                st.session_state["resultado"] = (r["archivos"]["csv"].parent, r["versiones"], r["pasos"], r["fila"])
                estado.update(label="Listo", state="complete", expanded=False)
            except Exception as e:  # se muestra el error al usuario en vez de cortar la app
                estado.update(label="Error", state="error")
                st.exception(e)

    if "resultado" in st.session_state:
        _mostrar_resultado(*st.session_state["resultado"])

with candidatos:
    st.markdown(
        "**Atlas usado: FSL HCP1065 1 mm** (derecha), con las ROIs esféricas de Liu et al. 2024 como referencia. A la "
        "izquierda, el JHU-ICBM-FA que usa Liu, para comparar. Ambos vienen con FSL y están en la misma grilla MNI de 1 mm.")
    c1, c2 = st.columns(2)
    c1.markdown("**JHU-ICBM-FA 1 mm**: el template de Liu et al. 2024. Solo FA, sin la dirección de las fibras.")
    c2.markdown("**FSL HCP1065 1 mm**: FA y dirección principal (V1) promedio de 1065 sujetos. En color-FA se ven el "
                "azul (proyección) y el verde (asociación) con que los neurorradiólogos ubicaron las ROIs en "
                "Marín et al. 2025.")
    figura = RESULTADOS / "atlas_candidatos.png"
    try:
        if not figura.exists():
            RESULTADOS.mkdir(exist_ok=True)
            atlas.figura_candidatos(figura)
        st.image(str(figura))
    except FileNotFoundError as e:
        st.info(str(e))
    st.caption("Fuentes: FSL 6.0.7.23 (`data/atlases/JHU`, `data/standard/FSL_HCP1065_*`); color-FA: Pajevic & "
               "Pierpaoli 1999, Magn Reson Med 42:526-40; ROIs: Liu et al. 2024 (alps/rois.py).")
