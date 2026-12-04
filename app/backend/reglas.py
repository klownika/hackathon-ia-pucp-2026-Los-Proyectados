"""Lógica de negocio: de los mapas del modelo a decisiones. Ajustar umbrales y textos al usuario elegido."""
import numpy as np

UMBRAL_HELADA_C = 0.0
UMBRAL_HELADA_FUERTE_C = -3.0
UMBRAL_VIENTO_MS = 10.0


def evaluar_zona(Y, tY, i, j, a_lima):
    """Y: (N,70,35,4) = RH %, T K, U, V m/s. Devuelve resumen, serie y alertas de un píxel."""
    rh, t, u, v = (Y[:, i, j, k].astype(float) for k in range(4))
    tc, ws = t - 273.15, np.hypot(u, v)
    alertas = []
    if tc.min() < UMBRAL_HELADA_C:
        k = int(tc.argmin())
        alertas.append({"tipo": "helada", "nivel": "alto" if tc.min() < UMBRAL_HELADA_FUERTE_C else "medio",
                        "hora": a_lima(tY[k]), "valor": round(float(tc.min()), 1),
                        "accion": "Cubrir cultivos y proteger animales antes de la medianoche"})
    if ws.max() > UMBRAL_VIENTO_MS:
        k = int(ws.argmax())
        alertas.append({"tipo": "viento", "nivel": "alto", "hora": a_lima(tY[k]),
                        "valor": round(float(ws.max()), 1), "accion": "Evitar tramos expuestos"})
    return {"tmin": round(float(tc.min()), 1), "tmax": round(float(tc.max()), 1),
            "rh_media": round(float(rh.mean())), "viento_max": round(float(ws.max()), 1),
            "serie": [{"hora": a_lima(h), "t": round(float(a), 1), "rh": round(float(b)), "viento": round(float(c), 1)}
                      for h, a, b, c in zip(tY, tc, rh, ws)],
            "alertas": alertas}
