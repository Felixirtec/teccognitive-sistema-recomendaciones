# recommender_routes.py  

from flask import request, jsonify, Response, current_app
from config import basic_auth, components_id   
from Controllers import analizer_controller   # antes: recommender_controller
import middleware

@basic_auth.required
def analizador_archivos():  # antes: recomendar_categorias
    headers      = request.headers
    mail         = headers.get("mail", "")
    client_id    = headers.get("client_id", "")
    content_type = headers.get("Content-Type")
    accept       = headers.get("Accept")

    # 1) Validación de cabeceras
    if content_type != "application/json" or accept != "application/json":
        return jsonify([{
            "jsonrpc": "2.0",
            "error":  {"code": 400, "message": "Tipo de contenido incorrecto"},
            "id": 1
        }]), 400

    # 2) Autenticación / autorización
    if not middleware.verify_user_request(mail, client_id, components_id):
        return jsonify({
            "status_code": 401,
            "result": None,
            "error": "Acceso no permitido"
        }), 401

    # 3) Validación del método JSON-RPC
    data = request.get_json(force=True)
    if not isinstance(data, list) or data[0].get("method") != "analizar-archivos":
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 400, "message": "Método no válido"},
            "id": 1
        }]), 400

    # 4) Extracción de parámetros
    params    = data[0].get("params", {})
    file_path = params.get("file_path")
    if not file_path:
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 400, "message": "Falta 'file_path'"},
            "id": 1
        }]), 400

    # ── BLOQUE DE NEGOCIO ────────────────────────────────────────
    try:
        resultado = analizer_controller.perform_eda(file_path)

        # Si el controller devolvió un Response (error custom) lo retornamos
        if isinstance(resultado, Response):
            return resultado
        if isinstance(resultado, tuple) and isinstance(resultado[0], Response):
            return resultado

    except FileNotFoundError as e:
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 404, "message": str(e)},
            "id": 1
        }]), 404

    except Exception:
        current_app.logger.exception("Error interno en analizador_archivos")
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 500, "message": "Error interno"},
            "id": 1
        }]), 500

    # ── RESPUESTA NORMAL ────────────────────────────────────────
    # resultado ya es un dict con las tres entradas: eda_text, recommendations, images
    return jsonify(resultado), 200
