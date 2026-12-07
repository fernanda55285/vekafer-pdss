from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

import Conexion

CRITERIOS = [
    ("Precio prom. insumos",          "costo"),
    ("Variedad de insumos",           "beneficio"),
    ("Antigüedad (días)",             "beneficio"),
    ("Volumen de compras",            "beneficio"),
]

@dataclass
class ResultadoTopsis:
    alternativas: list[str]             # nombres de proveedores
    matriz: np.ndarray                  # m × n (alternativas × criterios)
    pesos: np.ndarray                   # n,
    closeness: np.ndarray               # m, en [0, 1]
    ranking: list[tuple[str, float]]    # ordenado desc
    criterios: list[tuple[str, str]]    # (nombre, tipo)

def cargar_matriz_proveedores() -> tuple[list[str], np.ndarray]:
    rows = Conexion.db.fetch_all(
        """SELECT pr.id, pr.nombre, pr.creado_en,
                  COALESCE(AVG(i.precio_unitario), 0) AS precio_prom,
                  COUNT(DISTINCT pi.insumo_clave)     AS variedad,
                  COALESCE((SELECT COUNT(*) FROM compras c
                            WHERE c.proveedor_id = pr.id), 0) AS n_compras
           FROM proveedores pr
           LEFT JOIN proveedor_insumos pi ON pi.proveedor_id = pr.id
           LEFT JOIN insumos i ON i.clave = pi.insumo_clave
           GROUP BY pr.id, pr.nombre, pr.creado_en
           ORDER BY pr.nombre;"""
    )
    alternativas: list[str] = []
    datos: list[list[float]] = []
    hoy = date.today()
    for r in rows:
        alternativas.append(r["nombre"])
        creado = r["creado_en"]
        dias = (hoy - creado.date()).days if creado else 0
        datos.append([
            float(r["precio_prom"] or 0),
            float(r["variedad"] or 0),
            float(max(dias, 0)),
            float(r["n_compras"] or 0),
        ])
    return alternativas, np.array(datos, dtype=float)

def calcular(
    pesos_relativos: list[float],
) -> ResultadoTopsis:
    alternativas, X = cargar_matriz_proveedores()
    if X.size == 0:
        raise ValueError("No hay proveedores en la base de datos.")

    #Normalización vectorial (euclidiana por columna)
    norma_col = np.sqrt((X ** 2).sum(axis=0))
    norma_col = np.where(norma_col == 0, 1, norma_col)
    R = X / norma_col

    #Pesos (los normalizamos para que sumen 1)
    w = np.array(pesos_relativos, dtype=float)
    if w.sum() == 0:
        w = np.ones_like(w)
    w = w / w.sum()
    V = R * w

    #Soluciones ideal (A+) y anti-ideal (A-) según tipo
    A_mas = np.zeros(V.shape[1])
    A_men = np.zeros(V.shape[1])
    for j, (_nombre, tipo) in enumerate(CRITERIOS):
        if tipo == "beneficio":
            A_mas[j] = V[:, j].max()
            A_men[j] = V[:, j].min()
        else:                            # costo
            A_mas[j] = V[:, j].min()
            A_men[j] = V[:, j].max()

    #Distancias a A+ y A-
    d_mas = np.sqrt(((V - A_mas) ** 2).sum(axis=1))
    d_men = np.sqrt(((V - A_men) ** 2).sum(axis=1))

    #coef. de proximidad relativa
    denom = d_mas + d_men
    denom = np.where(denom == 0, 1, denom)
    closeness = d_men / denom

    #Rank
    orden = np.argsort(-closeness)
    ranking = [(alternativas[i], float(closeness[i])) for i in orden]

    return ResultadoTopsis(
        alternativas=alternativas,
        matriz=X,
        pesos=w,
        closeness=closeness,
        ranking=ranking,
        criterios=CRITERIOS,
    )
