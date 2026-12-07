"""
Anonimización de datos personales respetando el GDPR y la CCPA.

Este script genera un conjunto de datos ficticio de clientes y le aplica,
paso a paso, cuatro técnicas de protección de la privacidad:

1. Supresión de identificadores directos (nombre y correo).
2. Seudonimización de la cédula con un hash SHA-256 y una sal secreta.
3. Generalización de cuasi-identificadores (edad en rangos y ciudad en región)
   y verificación de k-anonimato.
4. Privacidad diferencial con el mecanismo de Laplace para publicar
   estadísticas agregadas sin revelar a ninguna persona concreta.

Autor: Paúl Andrés Guerra Vicuña
Asignatura: Cultura Digital y Sociedad (UNACH)
"""

import hashlib
import secrets
from pathlib import Path

import numpy as np
import pandas as pd

# Semilla fija para que los resultados se puedan reproducir.
SEMILLA = 7
K_MINIMO = 5          # cada combinación de cuasi-identificadores debe repetirse al menos 5 veces
EPSILON = 1.0         # presupuesto de privacidad: menor epsilon = más privacidad y más ruido
CARPETA = Path(__file__).parent / "datos"

CIUDADES = {
    "Riobamba": "Sierra", "Quito": "Sierra", "Cuenca": "Sierra", "Ambato": "Sierra",
    "Guayaquil": "Costa", "Manta": "Costa", "Machala": "Costa",
    "Puyo": "Amazonía", "Tena": "Amazonía",
}
NOMBRES = ["Ana", "Luis", "María", "Carlos", "Sofía", "Diego", "Valeria", "Jorge",
           "Camila", "Andrés", "Daniela", "Mateo", "Gabriela", "José", "Paola"]
APELLIDOS = ["Vargas", "López", "Guamán", "Pérez", "Cevallos", "Andrade",
             "Moreno", "Villacís", "Yépez", "Castillo", "Naranjo", "Ortiz"]


def generar_datos(n=300):
    """Crea un DataFrame ficticio de clientes; ningún registro pertenece a una persona real."""
    rng = np.random.default_rng(SEMILLA)
    nombres = [f"{rng.choice(NOMBRES)} {rng.choice(APELLIDOS)}" for _ in range(n)]
    return pd.DataFrame({
        "nombre": nombres,
        "cedula": [f"06{rng.integers(10_000_000, 99_999_999)}" for _ in range(n)],
        "correo": [f"{x.split()[0].lower()}{i}@correo.ec" for i, x in enumerate(nombres)],
        "edad": rng.integers(18, 75, n),
        "sexo": rng.choice(["F", "M"], n),
        "ciudad": rng.choice(list(CIUDADES), n, p=[.2, .2, .1, .1, .15, .07, .08, .05, .05]),
        "gasto_mensual": rng.normal(180, 60, n).clip(20).round(2),
    })


def suprimir_identificadores(df):
    """Elimina los identificadores directos, que no aportan al análisis (minimización)."""
    return df.drop(columns=["nombre", "correo"])


def seudonimizar(df, sal):
    """Reemplaza la cédula por un hash SHA-256 con sal.

    La sal se guarda aparte; sin ella no es posible volver a vincular el código
    con la cédula original, por eso el GDPR considera este dato seudonimizado.
    """
    df = df.copy()
    df["id_cliente"] = df["cedula"].map(
        lambda c: hashlib.sha256((sal + c).encode()).hexdigest()[:12])
    return df.drop(columns=["cedula"])


def generalizar(df):
    """Convierte la edad en rangos de 10 años y la ciudad en región natural."""
    df = df.copy()
    inicio = (df["edad"] // 10) * 10
    df["rango_edad"] = inicio.astype(str) + "-" + (inicio + 9).astype(str)
    df["region"] = df["ciudad"].map(CIUDADES)
    return df.drop(columns=["edad", "ciudad"])


def verificar_k_anonimato(df, cuasi, k):
    """Devuelve el tamaño del grupo más pequeño y suprime los grupos con menos de k registros."""
    tamanos = df.groupby(cuasi)[cuasi[0]].transform("size")
    k_actual = int(tamanos.min())
    filtrado = df[tamanos >= k].reset_index(drop=True)
    return k_actual, filtrado


def laplace(valor, sensibilidad, epsilon, rng):
    """Mecanismo de Laplace: suma ruido con escala sensibilidad/epsilon."""
    return valor + rng.laplace(0, sensibilidad / epsilon)


def estadisticas_privadas(df, epsilon):
    """Publica el número de clientes y el gasto medio por región con privacidad diferencial."""
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for region, grupo in df.groupby("region"):
        conteo = laplace(len(grupo), 1, epsilon, rng)             # un cliente cambia el conteo en 1
        gasto = grupo["gasto_mensual"].clip(0, 400)               # se acota para limitar la sensibilidad
        media = laplace(gasto.mean(), 400 / len(grupo), epsilon, rng)
        filas.append({"region": region,
                      "clientes_real": len(grupo), "clientes_privado": round(conteo),
                      "gasto_medio_real": round(gasto.mean(), 2),
                      "gasto_medio_privado": round(media, 2)})
    return pd.DataFrame(filas)


def main():
    CARPETA.mkdir(exist_ok=True)
    original = generar_datos()
    original.to_csv(CARPETA / "clientes_original.csv", index=False)
    print("1) Datos originales (ficticios):")
    print(original.head(3).to_string(index=False), "\n")

    sal = secrets.token_hex(16)  # en un proyecto real se guardaría en un gestor de secretos
    datos = suprimir_identificadores(original)
    datos = seudonimizar(datos, sal)
    print("2) Sin nombre ni correo y con la cédula seudonimizada:")
    print(datos.head(3).to_string(index=False), "\n")

    cuasi = ["rango_edad", "sexo", "region"]
    k_antes, _ = verificar_k_anonimato(original.assign(region=original["ciudad"]),
                                       ["edad", "sexo", "region"], K_MINIMO)
    datos = generalizar(datos)
    k_generalizado, datos = verificar_k_anonimato(datos, cuasi, K_MINIMO)
    k_final, _ = verificar_k_anonimato(datos, cuasi, K_MINIMO)
    print(f"3) k-anonimato con edad y ciudad exactas: k = {k_antes}")
    print(f"   Tras generalizar edad y ciudad:       k = {k_generalizado}")
    print(f"   Tras suprimir grupos con menos de {K_MINIMO}:  k = {k_final}")
    print(f"   Registros publicados: {len(datos)} de {len(original)}\n")
    datos.to_csv(CARPETA / "clientes_anonimizados.csv", index=False)

    print(f"4) Estadísticas con privacidad diferencial (epsilon = {EPSILON}):")
    print(estadisticas_privadas(datos, EPSILON).to_string(index=False))
    print("\nArchivos guardados en la carpeta 'datos'.")


if __name__ == "__main__":
    main()
