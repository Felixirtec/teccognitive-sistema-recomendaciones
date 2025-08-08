# Controllers/analizer_controller.py

"""
Capa de negocio para el analizador de archivos EDA.
"""

from flask import jsonify, Response
from Services.analizer_core import (
    perform_eda   as core_perform_eda,
    generate_recommendations
)
import re

def perform_eda(file_path: str):
    """
    Ejecuta el pipeline de EDA sobre un archivo CSV, genera recomendaciones
    y devuelve una respuesta con el texto de EDA (depurado), recomendaciones
    y las imágenes en Base64.
    - file_path: ruta al archivo CSV a analizar
    """
    try:
        # 1) Ejecuta el EDA y obtiene un dict de imágenes Base64
        images = core_perform_eda(file_path)

        # 2) Lee el log completo y depura líneas innecesarias
        with open('eda_output.txt', 'r', encoding='utf-8') as f:
            raw = f.read()

        # Tomamos desde el bloque de resumen inicial
        start = raw.find('=== Primeras 10 filas')
        eda_text = raw[start:] if start >= 0 else raw

        # Filtrar warnings, trazas, y referencias a subplots o fig/ax
        lines = eda_text.splitlines()
        filtered = []
        skip_pattern = re.compile(
            r'(UserWarning|WARNING|Unhandled Exception|Traceback|plt\.subplots|fig\d|ax\d)'
        )
        for line in lines:
            if not line.strip():
                continue
            if skip_pattern.search(line):
                continue
            filtered.append(line)

        clean_text = "\n".join(filtered)

        # 3) Genera el texto de recomendaciones a partir del EDA depurado
        recommendations = generate_recommendations(clean_text)

    except FileNotFoundError as err:
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 404, "message": str(err)},
            "id": 1
        }]), 404

    except Exception as err:
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 500, "message": "Error interno: " + str(err)},
            "id": 1
        }]), 500

    # Empaquetar las tres salidas en un único dict
    return {
        "eda_text":        clean_text,
        "recommendations": recommendations,
        "images":          images
    }
