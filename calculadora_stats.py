import math
import csv
from collections import Counter


# =========================
# 1) MOTOR: CÁLCULO (puro)
# =========================
# Estas funciones NO deberían pedir input() ni imprimir.
# Son el “cerebro” reutilizable: le das datos, te devuelve números.


def media(datos):
    """Promedio. Si esto te da raro, revisa tus datos, no tu fe."""
    return sum(datos) / len(datos)


def mediana(datos):
    """Centro de la distribución. Ordena para no inventar."""
    datos_ordenados = sorted(datos)
    n = len(datos)
    mitad = n // 2

    if n % 2 == 0:
        return (datos_ordenados[mitad - 1] + datos_ordenados[mitad]) / 2
    else:
        return datos_ordenados[mitad]


def moda(datos):
    """
    Devuelve:
    - None si es amodal (todos aparecen igual)
    - Lista si hay 1 o más modas (uni o multi-modal)
    """
    frec = Counter(datos)
    max_frec = max(frec.values())
    modas = [x for x, f in frec.items() if f == max_frec]

    if len(modas) == len(frec):
        return None
    return modas


def varianza(datos, muestral=True):
    """
    Varianza:
    - muestral=True: divide por (n-1) (psicometría / inferencia)
    - muestral=False: divide por n (población completa)
    """
    mu = media(datos)
    n = len(datos)
    suma = sum((x - mu) ** 2 for x in datos)
    return suma / (n - 1 if muestral else n)


def desviacion_estandar(datos, muestral=True):
    """DE = raíz(varianza)."""
    return math.sqrt(varianza(datos, muestral))


def puntuaciones_z(datos, muestral=True):
    """Z = (X - media) / DE"""
    mu = media(datos)
    sd = desviacion_estandar(datos, muestral)
    return [(x - mu) / sd for x in datos]


def calcular_todo(datos, muestral=True):
    """
    Panel de control: devuelve todo en un dict.
    Nota: calculamos Z una sola vez y de ahí sacamos T, para no recalcular.
    """
    zs = puntuaciones_z(datos, muestral=muestral)
    ts = [50 + 10 * z for z in zs]  # T = 50 + 10Z

    return {
        "n": len(datos),
        "media": media(datos),
        "mediana": mediana(datos),
        "moda": moda(datos),
        "varianza": varianza(datos, muestral=muestral),
        "desviacion_estandar": desviacion_estandar(datos, muestral=muestral),
        "z": zs,
        "t": ts,
        "frecuencias": Counter(datos),
    }


# =========================
# 2) PERCENTILES (puntos de corte)
# =========================
# OJO: aquí "percentiles" = "puntos de corte" (cuartiles/deciles/eneatipos),
# no "percentil de cada sujeto" (ranking). Esto es baremación.
# Método: interpolación lineal sobre datos ordenados (estilo Excel PERCENTILE.INC / numpy default).


def percentil_valor(datos_ordenados, p):
    """
    Devuelve el valor del percentil p (0..100) con interpolación lineal.
    - datos_ordenados DEBE venir sorted().
    """
    if not (0 <= p <= 100):
        raise ValueError("p debe estar entre 0 y 100")

    n = len(datos_ordenados)
    if n == 1:
        return float(datos_ordenados[0])

    q = p / 100  # p en proporción
    h = (n - 1) * q
    i = int(math.floor(h))
    frac = h - i

    a = datos_ordenados[i]
    b = datos_ordenados[min(i + 1, n - 1)]

    return a + frac * (b - a)


def puntos_de_corte(datos, tipo):
    """
    Calcula puntos de corte según tipo:
    - cuartiles: P25, P50, P75
    - deciles: P10..P90
    - eneatipos (stanines): 9 categorías => cortes en 100/9 * 1..8
    Retorna (etiqueta, cortes) donde cortes = [(percentil, valor), ...]
    """
    t = tipo.strip().lower()

    if t in ("cuartiles", "cuartil", "q"):
        ps = [25, 50, 75]
        etiqueta = "Cuartiles (Q1/Q2/Q3)"
    elif t in ("deciles", "decil", "d"):
        ps = [10, 20, 30, 40, 50, 60, 70, 80, 90]
        etiqueta = "Deciles (D1..D9)"
    elif t in ("eneatipos", "eneatipo", "e", "stanine"):
        step = 100 / 9
        ps = [step * k for k in range(1, 9)]
        etiqueta = "Eneatipos (E1..E9) cortes"
    else:
        raise ValueError("Tipo no reconocido. Usa: cuartiles / deciles / eneatipos")

    datos_ord = sorted(datos)
    cortes = [(p, percentil_valor(datos_ord, p)) for p in ps]
    return etiqueta, cortes


def asignar_categoria_por_cortes(x, cortes):
    """
    Dado un valor x y una lista de cortes [(p, valor_corte), ...] ordenados,
    devuelve el número de categoría:
      - Cuartiles: 1..4
      - Deciles: 1..10
      - Eneatipos: 1..9
    Regla: si x <= corte_k -> cae en categoría k, si pasa todos -> última categoría.
    """
    valores = [v for _, v in cortes]
    for i, corte in enumerate(valores, start=1):
        if x <= corte:
            return i
    return len(valores) + 1


def etiqueta_categoria(tipo, categoria):
    """Devuelve un label humano para la categoría."""
    t = tipo.strip().lower()
    if t in ("cuartiles", "cuartil", "q"):
        return f"Q{categoria}"  # Q1..Q4
    if t in ("deciles", "decil", "d"):
        return f"D{categoria}"  # D1..D10
    if t in ("eneatipos", "eneatipo", "e", "stanine"):
        return f"E{categoria}"  # E1..E9
    return str(categoria)


# =========================
# 3) UTILIDADES: ENTRADA/SALIDA
# =========================
# Aquí está la “capa humana”: parsear entrada, mostrar resumen, exportar CSV.
# Terminal no es para imprimir 255 filas como si fuera TikTok infinite scroll.
# Para eso: CSV o paginador (less).


def _int_si_se_puede(x):
    """
    Si x es un float con .0, lo vuelve int para que no se vea como 19.0.
    Si no, lo deja quieto.
    """
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def parsear_datos_desde_texto(texto):
    """
    Convierte: "10, 12, 8, 15" -> [10, 12, 8, 15] (ints si se puede)
    - permite espacios
    - ignora vacíos
    - si metes decimales, se quedan como float
    """
    partes = [p.strip() for p in texto.split(",")]
    partes = [p for p in partes if p != ""]

    datos = []
    for p in partes:
        x = float(p)
        datos.append(int(x) if x.is_integer() else x)
    return datos


def imprimir_resumen(resultados, top_k=8):
    """Resumen rápido: lo importante sin spamear el terminal."""
    print("\n=== RESULTADOS (RESUMEN) ===")
    print("n:", resultados["n"])
    print("Media:", round(resultados["media"], 2))
    print("Mediana:", round(resultados["mediana"], 2))
    print("Moda:", resultados["moda"])
    print("Varianza:", round(resultados["varianza"], 3))
    print("Desviación estándar:", round(resultados["desviacion_estandar"], 3))

    frec = resultados["frecuencias"]
    total = resultados["n"]
    print("\n=== FRECUENCIAS (TOP) ===")
    for x, c in frec.most_common(top_k):
        pct = (c / total) * 100
        print(f"X={_int_si_se_puede(x)}: {c} ({pct:.1f}%)")


def imprimir_tabla_xzt(datos, zs, ts, limite=40, categorias=None, etiqueta_col="CAT"):
    """
    Imprime solo las primeras 'limite' filas.
    Si categorias no es None, imprime una columna extra con la categoría (Q/D/E).
    """
    print("\n=== TABLA (X, Z, T) ===")
    if categorias is None:
        print(f"{'idx':<6}{'X':<8}{'Z':<8}{'T':<8}")
    else:
        print(f"{'idx':<6}{'X':<8}{'Z':<8}{'T':<8}{etiqueta_col:<8}")

    for i, (x, z, t) in enumerate(zip(datos, zs, ts)):
        if i == limite:
            restante = len(datos) - limite
            print(f"... ({restante} filas más)")
            break

        x_show = _int_si_se_puede(x)
        if categorias is None:
            print(f"{i:<6}{x_show:<8}{z:<8.3f}{t:<8.3f}")
        else:
            print(f"{i:<6}{x_show:<8}{z:<8.3f}{t:<8.3f}{categorias[i]:<8}")


def exportar_csv(nombre_archivo, datos, zs, ts, categorias=None, etiqueta_col="CAT"):
    """
    Exporta idx, X, Z, T a CSV.
    Si categorias se pasa, agrega una columna extra (Q/D/E).
    """
    with open(nombre_archivo, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        header = ["idx", "X", "Z", "T"]
        if categorias is not None:
            header.append(etiqueta_col)
        writer.writerow(header)

        for i, (x, z, t) in enumerate(zip(datos, zs, ts)):
            row = [i, x, round(z, 3), round(t, 3)]
            if categorias is not None:
                row.append(categorias[i])
            writer.writerow(row)


def exportar_cortes_csv(nombre_archivo, etiqueta, cortes):
    """Exporta puntos de corte (cuartiles/deciles/eneatipos) a CSV."""
    with open(nombre_archivo, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["tipo", etiqueta])
        writer.writerow(["percentil", "valor_corte"])
        for p, v in cortes:
            writer.writerow([round(p, 3), round(v, 3)])


def preguntar_exportacion_csv():
    """
    Pregunta si se exporta X/Z/T a CSV y cómo llamarlo.
    Devuelve nombre.csv o None.
    """
    resp = input("\n¿Exportar tabla X/Z/T a CSV? (s/n): ").strip().lower()
    if resp not in ("s", "si", "y", "yes"):
        return None

    nombre = input("Nombre del archivo (Enter = tabla_z_t.csv): ").strip()
    if nombre == "":
        nombre = "tabla_z_t.csv"
    if not nombre.lower().endswith(".csv"):
        nombre += ".csv"
    return nombre


def preguntar_percentiles():
    """
    Pregunta si quiere puntos de corte y el tipo.
    Devuelve tipo o None.
    """
    resp = input("\n¿Calcular percentiles (puntos de corte)? (s/n): ").strip().lower()
    if resp not in ("s", "si", "y", "yes"):
        return None

    tipo = input("Tipo [cuartiles/deciles/eneatipos]: ").strip().lower()
    return tipo


def imprimir_cortes(etiqueta, cortes):
    print(f"\n=== PUNTOS DE CORTE: {etiqueta} ===")
    for p, v in cortes:
        print(f"P{p:>6.2f} -> {v:.3f}")


# =========================
# 4) MAIN: EJECUCIÓN
# =========================

if __name__ == "__main__":
    print("Calculadora de Stats (media/mediana/moda/varianza/Z/T)")
    print("Entrada: números separados por comas. Ej: 10,12,8,15,9,12")
    print("Tip Linux: para ver TODO lo que se imprime: python3 archivo.py | less")

    entrada = input("\nPega tus datos: ").strip()

    try:
        datos = parsear_datos_desde_texto(entrada)

        if len(datos) < 2:
            raise ValueError("Necesitas al menos 2 datos para varianza/DE/Z/T.")

        # si DE=0, no hay Z/T (división por 0). Eso es estadística, no bug.
        if desviacion_estandar(datos) == 0:
            raise ValueError("DE=0: todos los datos son iguales. Z/T no aplican.")

        resultados = calcular_todo(datos, muestral=True)

        # --- Percentiles (puntos de corte) opcional ---
        categorias = None
        etiqueta_col = "CAT"

        tipo_pct = preguntar_percentiles()
        if tipo_pct:
            etiqueta, cortes = puntos_de_corte(datos, tipo_pct)
            imprimir_cortes(etiqueta, cortes)

            # asignar categoría a cada sujeto (Q/D/E)
            categorias_num = [asignar_categoria_por_cortes(x, cortes) for x in datos]
            categorias = [etiqueta_categoria(tipo_pct, c) for c in categorias_num]

            # etiqueta de columna para CSV
            if tipo_pct.strip().lower() in ("cuartiles", "cuartil", "q"):
                etiqueta_col = "CUARTIL"
            elif tipo_pct.strip().lower() in ("deciles", "decil", "d"):
                etiqueta_col = "DECIL"
            else:
                etiqueta_col = "ENEATIPO"

            resp_export = input("¿Exportar estos cortes a CSV también? (s/n): ").strip().lower()
            if resp_export in ("s", "si", "y", "yes"):
                nombre_cortes = input("Nombre (Enter = cortes_percentiles.csv): ").strip()
                if nombre_cortes == "":
                    nombre_cortes = "cortes_percentiles.csv"
                if not nombre_cortes.lower().endswith(".csv"):
                    nombre_cortes += ".csv"
                exportar_cortes_csv(nombre_cortes, etiqueta, cortes)
                print(f"Archivo de cortes generado: {nombre_cortes}")

        # imprimir tabla (con o sin categoría)
        imprimir_resumen(resultados, top_k=8)
        imprimir_tabla_xzt(
            datos,
            resultados["z"],
            resultados["t"],
            limite=40,
            categorias=categorias,
            etiqueta_col=etiqueta_col
        )

        # --- Tabla X/Z/T opcional (con categoría si existe) ---
        nombre_csv = preguntar_exportacion_csv()
        if nombre_csv:
            exportar_csv(nombre_csv, datos, resultados["z"], resultados["t"], categorias=categorias, etiqueta_col=etiqueta_col)
            print(f"\nArchivo CSV generado: {nombre_csv}")
        else:
            print("\nNo se exportó la tabla X/Z/T a CSV.")

    except ValueError as e:
        print("\n[ERROR] Entrada inválida:", e)
        print("Tip: usa solo números y comas. Ej: 1, 2, 3.5, 4")
