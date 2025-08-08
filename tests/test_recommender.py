# tests/test_recommender.py
# ─────────────────────────────────────────────────────────────
#  Suite de pruebas para el **endpoint** POST /recomendarcategorias
#
#  ▸ Mantiene el MISMO estilo / convenciones de los tests del
#    módulo de “clasificación de preguntas”.
#  ▸ Cada prueba valida un escenario de negocio o de seguridad.
#  ▸ Se ejecuta con:  $ pytest -q  tests/test_recommender.py
#    (o simplemente  $ pytest  para correr todos los tests).
# ─────────────────────────────────────────────────────────────

from run import app                       # instancia Flask que ya expone el endpoint
from base64 import b64encode
import json

from config import (                      # credenciales leídas del .env o KV
    user_basic_auth,
    password_basic_auth,
    client_id_tec_cognitive
)

# ─────────────────────────────────────────────────────────────
#  Cabeceras comunes que SÍ pasan la autenticación BasicAuth
# ─────────────────────────────────────────────────────────────
user_pass      = f"{user_basic_auth}:{password_basic_auth}"
auth_header    = "Basic " + b64encode(user_pass.encode()).decode()
BASE_HEADERS   = {
    "Authorization": auth_header,
    "mail": "ana.balderrabano@tec.mx",       # correo de pruebas
    "client_id": client_id_tec_cognitive,    # API-Key válida
    "Content-Type": "application/json",
    "Accept": "application/json"
}

client = app.test_client()                  # test-client de Flask


# ═════════════════════════════════════════════════════════════
#  1) Seguridad: sin credenciales  →  401
# ═════════════════════════════════════════════════════════════
def test_status_code_401():
    """Sin cabeceras → la vista debe rechazar con 401."""
    resp = client.post("/recomendarcategorias")     # no headers
    assert resp.status_code == 401


# ═════════════════════════════════════════════════════════════
#  2) Validación: método JSON-RPC incorrecto  →  400
# ═════════════════════════════════════════════════════════════
def test_metodo_no_valido():
    """El campo 'method' no coincide → 400."""
    payload = [{
        "jsonrpc": "2.0",
        "method": "recomendar-categoriaX",          # ← typo intencional
        "params": {"matricula": "FOO", "k": 3},
        "id": 1
    }]
    resp = client.post("/recomendarcategorias",
                       data=json.dumps(payload),
                       headers=BASE_HEADERS)
    assert resp.status_code == 400
    assert b"Metodo no valido" in resp.data


# ═════════════════════════════════════════════════════════════
#  3) Seguridad: client_id incorrecto  →  401
# ═════════════════════════════════════════════════════════════
def test_client_id_incorrecto():
    """API-Key (client_id) errónea debe devolver 401."""
    bad_headers = BASE_HEADERS.copy()
    bad_headers["client_id"] = "123456"
    payload = [{
        "jsonrpc": "2.0",
        "method": "recomendar-categorias",
        "params": {"matricula": "FOO"},
        "id": 1
    }]
    resp = client.post("/recomendarcategorias",
                       data=json.dumps(payload),
                       headers=bad_headers)
    assert resp.status_code == 401


# ═════════════════════════════════════════════════════════════
#  4) Validación: falta 'matricula'  →  400
# ═════════════════════════════════════════════════════════════
def test_falta_matricula():
    """Si no se envía 'matricula' en params → 400."""
    payload = [{
        "jsonrpc": "2.0",
        "method": "recomendar-categorias",
        "params": {},          # ← sin matricula
        "id": 1
    }]
    resp = client.post("/recomendarcategorias",
                       data=json.dumps(payload),
                       headers=BASE_HEADERS)
    assert resp.status_code == 400
    assert b"Falta 'matricula'" in resp.data


# ═════════════════════════════════════════════════════════════
#  5) Happy path 200
# ═════════════════════════════════════════════════════════════
def test_ok_200():
    """
    Petición correcta:
      – headers válidos
      – método correcto
      – params con 'matricula'
    Debe devolver 200 y una lista 'recomendaciones'.
    """
    payload = [{
        "jsonrpc": "2.0",
        "method": "recomendar-categorias",
        "params": {"matricula": "FOO", "k": 3},
        "id": 1
    }]
    resp = client.post("/recomendarcategorias",
                       data=json.dumps(payload),
                       headers=BASE_HEADERS)
    assert resp.status_code == 200
    body = resp.get_json()
    assert "recomendaciones" in body
    assert isinstance(body["recomendaciones"], list)
