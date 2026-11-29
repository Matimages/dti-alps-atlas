"""Semáforo del control de calidad (alps/calidad.py): media ± 2 / 3 DE, solo hacia el lado malo."""
from alps import calidad

UMBRALES = {k: {"media": 1.0, "de": 0.1, "n": 16} for k in calidad.METRICAS}


def _metricas(valor):
    return {k: valor for k in calidad.METRICAS}


def test_dentro_de_2_de_es_verde():
    assert set(calidad.semaforo(_metricas(1.15), UMBRALES).values()) == {"verde"}


def test_lado_malo_depende_de_la_metrica():
    s = calidad.semaforo(_metricas(1.25), UMBRALES)  # +2.5 DE: malo si "alto es malo"
    assert s["mov_abs"] == "amarillo" and s["r_registro"] == "verde"
    s = calidad.semaforo(_metricas(0.6), UMBRALES)  # −4 DE: malo si "bajo es malo"
    assert s["r_registro"] == "rojo" and s["mov_abs"] == "verde"


def test_sin_umbrales():
    assert set(calidad.semaforo(_metricas(1.0), {}).values()) == {"sin umbral"}


def test_de_cero():
    u = {k: {"media": 0.0, "de": 0.0, "n": 16} for k in calidad.METRICAS}
    assert calidad.semaforo(_metricas(0.5), u)["vol_outlier_pct"] == "rojo"
    assert calidad.semaforo(_metricas(0.0), u)["vol_outlier_pct"] == "verde"
