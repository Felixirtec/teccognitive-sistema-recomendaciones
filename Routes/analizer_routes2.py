# Routes/analizer_routes.py

from flask import request, jsonify, Response, current_app
from config import basic_auth, components_reco_id
from Controllers import analizer_controller
import middleware
import tempfile, os
from werkzeug.utils import secure_filename

@basic_auth.required
def analizador_archivos():
    headers      = request.headers
    mail         = headers.get("mail", "")
    client_id    = headers.get("client_id", "")
    content_type = headers.get("Content-Type", "")
    accept       = headers.get("Accept", "")

    # 1) Validación de headers: debe ser multipart/form-data y aceptar JSON
    if not content_type.startswith("multipart/form-data"):
        return jsonify([{
            "jsonrpc": "2.0",
            "error":  {"code": 400, "message": "Content-Type debe ser multipart/form-data"},
            "id": 1
        }]), 400
    if "application/json" not in accept:
        return jsonify([{
            "jsonrpc": "2.0",
            "error":  {"code": 400, "message": "Accept debe incluir application/json"},
            "id": 1
        }]), 400

    # 2) Validación de archivo en form-data
    if 'file' not in request.files:
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 400, "message": "Falta el archivo CSV en form-data ('file')"},
            "id": 1
        }]), 400

    csv_file = request.files['file']
    if csv_file.filename == "":
        return jsonify([{
            "jsonrpc": "2.0",
            "error": {"code": 400, "message": "Filename vacío"},
            "id": 1
        }]), 400

    # 3) Autenticación / autorización
    if not middleware.verify_user_request(mail, components_reco_id, client_id,):
        return jsonify({
            "status_code": 401,
            "result": None,
            "error": "Acceso no permitido"
        }), 401

    # 4) Guardar archivo en temp
    filename = secure_filename(csv_file.filename)
    tmpdir   = tempfile.mkdtemp()
    path     = os.path.join(tmpdir, filename)
    csv_file.save(path)

    # 5) Bloque de negocio
    try:
        resultado = analizer_controller.perform_eda(path)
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

    # 6) Respuesta normal
    return jsonify(resultado), 200
