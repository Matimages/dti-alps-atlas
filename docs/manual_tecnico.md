# Manual técnico: DTI-ALPS con atlas estándar (versión 1.0)

Para quien mantenga o revise el código. El uso de la app está en [`manual_usuario.md`](manual_usuario.md). Otras
referencias:
- cada decisión metodológica, con su fuente y la alternativa descartada: [`decisiones.md`](decisiones.md);
- el diagrama del pipeline: [`pipeline.md`](pipeline.md);
- el historial de versiones: [`versiones.md`](versiones.md).

## 1. Método en una frase

El DWI corregido por FSL eddy se registra (afín) al atlas FSL HCP1065 de 1 mm usando su FA, se lleva completo al atlas
con los bvecs rotados, y recién ahí se ajusta el tensor con DSI Studio. Así Dxx, Dyy y Dzz quedan en los ejes del atlas.
El ALPS se mide en las 4 esferas de Liu et al. 2024:

```
ALPS = mean(Dxx_proy, Dxx_asoc) / mean(Dyy_proy, Dzz_asoc)
```

## 2. Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `alps/` | Paquete Python: el pipeline. Lo usan la CLI y la app |
| `app/app.py` | App Streamlit; solo llama a `alps.pipeline.ejecutar` y muestra los resultados |
| `app/instalar.sh`, `app/abrir_app.command` | Instalación mínima y lanzador |
| `tests/` | Tests con pytest (fórmula, ROIs, rotación de bvecs, entrada, semáforo, tabla de expertos) |
| `docs/` | Documentación (este manual, decisiones, pipeline, versiones, instalación corta) |
| `herramientas/` (no versionado) | Lo que instala `app/instalar.sh` |
| `resultados_app/` (no versionado) | Una carpeta por sujeto procesado |

## 3. Módulos de `alps/`

| Módulo | Paso | Qué hace |
|---|---|---|
| `entrada.py` | 1 | DICOM → NIfTI con dcm2niix; valida `.bval`/`.bvec`; crea el `.sz` de DSI Studio |
| `preproceso.py` | 2 | `bet2 -m` sobre el b0 y `eddy_cpu --nthr=<núcleos>`; figura `qc_eddy.png` |
| `registro.py` | 3–5 | FA del sujeto (DIPY, OLS); registro afín de 12 gdl al FA del HCP1065 (DIPY, información mutua); DWI al atlas y rotación de bvecs por descomposición polar |
| `dsi_studio.py`, `tensor.py` | 6 | DSI Studio `--action=src/rec/exp` (DTI, `--make_isotropic=0`); mapas reordenados a la grilla del atlas |
| `rois.py`, `indice.py` | 7 | Esferas de radio 2.5 mm (81 vóxeles); medias y fórmula ALPS |
| `salida.py` | 7 | `alps.csv`, `rois_atlas.nii.gz`, figura `qc_alps.png` |
| `informe.py` | — | `informe.md` / `informe.json`: qué hizo cada paso, comandos, parámetros y fuentes |
| `calidad.py` | QC | Movimiento y volúmenes outlier, correlación del registro, V1 en las ROIs y semáforo |
| `pipeline.py` | — | `ejecutar(entrada, carpeta)`: encadena todo |
| `expertos.py` | — | ALPS de los 4 neurorradiólogos de Marín et al. 2025 (datos no públicos), para comparar |
| `atlas.py` | — | Figura de los atlas candidatos (pestaña "Atlas y ROIs de referencia") |

Si un archivo pasa de ~200 líneas, se avisa antes de seguir creciendo (regla del proyecto). Hoy lo superan
`informe.py` y `app/app.py`.

## 4. Dependencias e instalación

`app/instalar.sh` instala todo en `herramientas/`, sin `sudo`:
- **micromamba:** gestiona los dos entornos.
- **Entorno `herramientas/python`:** Python 3.12 con las versiones fijas de `requirements.txt` (numpy, scipy, nibabel,
  DIPY 1.12.1, matplotlib, Streamlit, dcm2niix, pytest).
- **Entorno `herramientas/entorno`:** solo `fsl-eddy`, `fsl-bet2`, `fsl-data_standard` (atlas HCP1065) y
  `fsl-data_atlases`. Licencia FSL: uso no comercial.
- **DSI Studio 2026.7.25:** el ejecutable según la plataforma (macOS arm64/Intel, Linux).
- **`herramientas/config.sh`:** define `FSLDIR`, `PATH` y `DTI_ALPS_DSI_STUDIO`.

Python y FSL van en entornos separados: mezclados, en macOS se cargan dos copias de OpenMP (`OMP: Error #15`).

## 5. Línea de comandos

Desde la carpeta del repositorio, después de `. herramientas/config.sh`:

```bash
herramientas/python/bin/python -m alps ruta/sub-01_dwi.nii.gz -o resultados_app/sub-01     # pipeline completo
herramientas/python/bin/python -m alps.calidad resultados_app/sub-01                        # solo el QC
herramientas/python/bin/python -m alps.calidad --umbrales resultados_app/sub-control*_ses-01  # umbrales del semáforo
herramientas/python/bin/python -m pytest tests                                              # tests
```

## 6. Archivos de cada sujeto (`resultados_app/<id>/`)

| Archivo | Paso | Contenido |
|---|---|---|
| `b0*.nii.gz`, `acqparams.txt`, `index.txt` | 2 | b0, máscara de bet2 y entradas de eddy |
| `eddy.nii.gz`, `eddy.eddy_*` | 2 | DWI corregido, bvecs rotados, movimiento por volumen, outliers |
| `fa_sujeto.nii.gz`, `fa_sujeto_en_atlas.nii.gz`, `registro_afin.txt` | 3–4 | FA del sujeto, el mismo FA en el atlas y la matriz afín |
| `dwi_atlas.{nii.gz,bval,bvec,sz}` | 5–6 | DWI en el atlas (~400 MB; se puede borrar) y su archivo de DSI Studio |
| `dti.fz`, `dti.fz.{fa,md,txx,tyy,tzz,txy,txz,tyz}.nii.gz` | 6 | Tensor y mapas en la grilla del atlas (182×218×182, 1 mm) |
| `alps.csv`, `rois_atlas.nii.gz` | 7 | Medias por ROI, ALPS L, R y promedio; ROIs con etiquetas 1–4 |
| `calidad.json` | QC | Métricas, tabla por ROI y semáforo |
| `qc_eddy.png`, `qc_movimiento.png`, `qc_registro.png`, `qc_dti.png`, `qc_alps.png` | — | Figuras de control |
| `informe.md`, `informe.json` | — | Detalle de cada paso; `informe.json` es lo que lee la app en "Sujeto ya procesado" |
| `fsl.log`, `dsi_studio.log` | — | Cada comando ejecutado con su salida |

## 7. Control de calidad

Se calcula solo con los archivos anteriores; no reprocesa.
- **Movimiento:** RMS medio absoluto y relativo (`eddy.eddy_movement_rms`).
- **Volúmenes outlier:** un volumen es outlier si eddy marcó al menos uno de sus cortes (`eddy.eddy_outlier_map`);
  Bastiani et al. 2019.
- **Registro:** correlación de Pearson entre el FA del sujeto en el atlas y el FA del HCP1065 (FA del atlas > 0.1).
- **ROIs:** % de vóxeles cuyo V1 apunta en z (SCR) o en y (SLF) (Taoka et al. 2017), y FA medio.
- **Semáforo (SUPUESTO):** amarillo fuera de media ± 2 DE de los controles ses-01 de ds001378, rojo fuera de ± 3 DE,
  solo hacia el lado malo. Los umbrales están en `alps/umbrales_qc.json`; sin ese archivo, el semáforo sale gris.

## 8. Reproducibilidad

El ALPS de un mismo examen varía ~±1 % entre corridas y computadores:
- **eddy no es determinista.** Corrido dos veces en la misma máquina difiere 0.027 mm.
- **El registro amplifica esa diferencia** a 0.3–0.5 mm en las ROIs.
- **En macOS el registro converge ~1 mm distinto** que en Linux.

Detalle en `decisiones.md` (Limitaciones conocidas). Por eso cada `informe.json` guarda la versión de la app, de FSL y
de DSI Studio.

## 9. Publicar una versión nueva

Ver [`versiones.md`](versiones.md):
- **MAYOR** si cambia el valor del ALPS;
- **MENOR** si no.

Se cambia `__version__` en `alps/__init__.py`, se agrega la entrada al historial, se etiqueta `vX.Y` y se publica en
GitHub Releases.
