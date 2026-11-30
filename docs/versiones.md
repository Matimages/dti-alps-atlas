# Versiones

La versión tiene la forma **MAYOR.MENOR** y está en `alps/__init__.py` (`__version__`). La app la muestra bajo el
título, y el informe de cada sujeto (`informe.md`, `informe.json`) guarda con qué versión se procesó.

## Cuándo cambia el número

| Cambio | Ejemplo | Nueva versión |
|---|---|---|
| Cambia el valor del ALPS para los mismos datos (método, parámetros, atlas, ROIs, herramientas) | Registro no lineal, otras ROIs, otra versión de eddy | **MAYOR** (1.x → 2.0) |
| Mejora que no cambia el ALPS | Un QC nuevo, umbrales del semáforo, textos, figuras, instalación, corrección de errores de la app | **MENOR** (1.0 → 1.1) |

Así, dos resultados con la misma versión MAYOR son comparables entre sí.

## Cómo publicar una versión

1. Cambiar `__version__` en `alps/__init__.py` y agregar la entrada abajo (qué cambió y por qué, con su fuente si es
   metodológico, como en `docs/decisiones.md`).
2. Correr los tests (`herramientas/python/bin/python -m pytest tests`) y procesar al menos un sujeto en la app.
3. Commit, etiqueta y publicación en GitHub (Releases), por ejemplo para la 1.1:

   ```bash
   git tag -a v1.1 -m "Versión 1.1"
   git push origin main v1.1
   ```

   Luego, en GitHub: **Releases → Draft a new release → v1.1**, con el texto de la entrada de abajo.

## Historial

### 1.0 (2026-11-29): primera versión estable

- Pipeline de 7 pasos:
  - entrada DICOM o NIfTI;
  - FSL eddy;
  - FA del sujeto;
  - registro afín al atlas FSL HCP1065 de 1 mm;
  - DWI al atlas con los bvecs rotados;
  - tensor DTI con DSI Studio en el atlas;
  - ALPS en las ROIs de Liu et al. 2024.
- Control de calidad con semáforo:
  - movimiento y volúmenes outlier de eddy;
  - correlación del FA del sujeto con el del atlas;
  - % de vóxeles con V1 en el eje esperado en cada ROI;
  - umbrales: media ± 2 DE (amarillo) y ± 3 DE (rojo) de los 16 controles ses-01 de ds001378 (`alps/umbrales_qc.json`).
- App Streamlit para macOS y Linux (Windows con WSL2), con instalación mínima (`app/instalar.sh`), informe por paso y
  descarga de todos los resultados en un `.zip`.
- Manuales: [`manual_usuario.md`](manual_usuario.md) y [`manual_tecnico.md`](manual_tecnico.md).
