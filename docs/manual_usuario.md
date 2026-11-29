# Manual de usuario: DTI-ALPS con atlas estándar (versión 1.0)

Esta app calcula el índice DTI-ALPS de un sujeto a partir de su DTI de difusión. El índice se propone como marcador de
la función glinfática (Taoka et al. 2017). La app no requiere dibujar ROIs: usa un atlas estándar y ROIs fijas de
referencia. El detalle técnico está en [`manual_tecnico.md`](manual_tecnico.md).

## 1. Qué se necesita

- **Computador:** Mac (chip Apple o Intel) o Linux. En Windows funciona dentro de WSL2 (Ubuntu); ver la sección 8.
- **Espacio e internet:** unos 3 GB libres e internet durante la instalación.
- **Datos:** el DWI del sujeto en una de estas dos formas:
  - una carpeta o un `.zip` con los DICOM;
  - un NIfTI (`.nii` o `.nii.gz`) junto con su `.bval` y su `.bvec`. El NIfTI solo no basta, porque no guarda los
    valores b ni las direcciones.

## 2. Instalación (una sola vez, ~10 min)

1. En GitHub: **Releases → v1.0 → Source code (zip)**. Si el Mac no lo descomprime solo, doble clic en el ZIP en
   Descargas: queda la carpeta `dti-alps-atlas-1.0`.
2. Abrir la Terminal (⌘ + Espacio, escribir "Terminal", Enter) y pegar:

   ```bash
   cd ~/Downloads/dti-alps-atlas-1.0 && bash app/instalar.sh
   ```

3. Esperar el mensaje **"Listo."**. La instalación no pide contraseña: todo queda dentro de la carpeta, en
   `herramientas/`.

## 3. Abrir y cerrar la app

```bash
cd ~/Downloads/dti-alps-atlas-1.0 && bash app/abrir_app.command
```

- **Dónde se abre:** en el navegador, en http://localhost:8501. La Terminal tiene que quedar abierta mientras se use
  la app.
- **Para cerrar:** **Ctrl + C** en la Terminal.

## 4. Procesar un sujeto

En la pestaña **Procesar un sujeto**, elegir la entrada:

| Opción | Qué hacer |
|---|---|
| **Subir archivos** | Seleccionar juntos (⌘ + clic) el `.nii.gz`, el `.bval` y el `.bvec`, o un solo `.zip` con los DICOM |
| **Ruta local** | Escribir la ruta del NIfTI (con su `.bval` y `.bvec` del mismo nombre al lado), de la carpeta DICOM o del `.zip` |
| **Sujeto ya procesado** | Elegir de la lista un sujeto procesado antes: se muestra al instante, sin volver a procesar |

- **Identificador:** revisar o cambiar el nombre propuesto. Es el nombre de la carpeta de resultados; si ya existe, se
  sobrescribe.
- **Procesar:** apretar el botón. Toma **30 a 40 minutos**; el paso más largo es el 2/7 (eddy). La app muestra en qué
  paso va.

## 5. Leer el resultado

**ALPS promedio, izquierdo y derecho.** Debajo va la figura con las 4 ROIs sobre el mapa color-FA del sujeto ya
llevado al atlas:
- rojo = izquierda-derecha;
- verde = antero-posterior;
- azul = cráneo-caudal.

Las ROIs de **proyección (SCR)** deben caer sobre azul y las de **asociación (SLF)** sobre verde.

**Control de calidad.** Seis números con un semáforo, para decidir si confiar en la medida:

| Control | Qué mide | Si sale amarillo o rojo |
|---|---|---|
| Movimiento absoluto y relativo medio | Cuánto se movió la cabeza durante el examen (mm) | Revisar la figura de movimiento: el ALPS puede estar afectado |
| Volúmenes outlier | % de volúmenes con señal anómala según eddy (p. ej., por movimiento brusco) | Revisar la figura de eddy y la de movimiento |
| Correlación FA sujeto vs atlas | Qué tan bien calzó el cerebro del sujeto con el atlas | Mirar la figura del registro: el contorno amarillo del atlas debe seguir la sustancia blanca del sujeto |
| V1 en el eje esperado (peor ROI) | % de vóxeles de la ROI con la fibra en la dirección que supone el índice | La ROI puede no estar sobre la fibra correcta: el ALPS es menos confiable |
| FA medio (peor ROI) | Si la ROI cae en sustancia blanca | Idem |

- **Colores:**
  - **verde:** dentro de lo habitual en los controles sanos de ds001378;
  - **amarillo:** entre 2 y 3 desviaciones estándar hacia el lado malo;
  - **rojo:** más de 3;
  - **gris:** aún sin umbrales.
- **Los umbrales son empíricos:** salen de esos mismos datos, no de un estándar publicado. Las figuras de cada control
  están en **"Figuras y detalle del control de calidad"**.

**Detalle técnico.** Una pestaña por paso: qué hizo, comandos ejecutados, parámetros, notas (los SUPUESTOS en amarillo)
y la documentación en que se basa.

**Descargas.** **Descargar todo (.zip)** baja todos los resultados del sujeto, sin los intermedios más pesados. También
se pueden bajar por separado el `.csv`, el informe, las figuras y los mapas.

## 6. Dónde quedan los resultados

En `resultados_app/<Identificador>/`, dentro de la carpeta de la app.
- **Ver en otro computador un sujeto ya procesado:** copiar esa carpeta (o descomprimir el `.zip` de descargas) dentro
  de `resultados_app/` del otro computador. Aparece en **Sujeto ya procesado**.
- **Variación entre corridas:** el ALPS de un mismo examen puede variar alrededor de ±1 % entre corridas o entre
  computadores (detalle en el manual técnico).

## 7. Problemas frecuentes

| Problema | Solución |
|---|---|
| `No such file or directory` al hacer `cd` | La carpeta tiene otro nombre o está en otro lugar: arrastrarla a la Terminal después de escribir `cd ` |
| La página no carga | Revisar que la Terminal siga abierta y sin errores; volver a abrir la app (sección 3) |
| "No se encontró el atlas…" o "No se encontró … de FSL" | La instalación no terminó: volver a correr `bash app/instalar.sh` |
| El NIfTI se rechaza | Falta el `.bval` o el `.bvec`, o no tienen el mismo número de volúmenes que el NIfTI |

## 8. Windows

FSL no existe para Windows. Se instala WSL2 con Ubuntu (`wsl --install` en PowerShell como administrador) y se siguen los
mismos pasos dentro de Ubuntu. Las rutas de Windows (`C:\...`) se pueden escribir tal cual en **Ruta local**.

## 9. Actualizar o desinstalar

- **Actualizar:**
  - bajar la nueva versión desde **Releases** y repetir la instalación;
  - el historial de cambios está en [`versiones.md`](versiones.md);
  - para seguir viendo los resultados anteriores, copiar `resultados_app/` a la carpeta nueva.
- **Desinstalar:** borrar la carpeta de la app. También se pueden borrar las cachés de Streamlit y matplotlib, si no se
  usan esos programas para otra cosa:

  ```bash
  rm -rf ~/Downloads/dti-alps-atlas-1.0 ~/.streamlit ~/.matplotlib
  ```
