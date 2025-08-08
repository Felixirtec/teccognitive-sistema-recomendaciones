

import logging
import traceback

from routes import app
from config import db

# ── 1) Configuración de logging ────────────────────────────────
handler = logging.StreamHandler()
handler.setLevel(logging.ERROR)
app.logger.addHandler(handler)
app.logger.setLevel(logging.ERROR)

# ── 2) Manejador global de excepciones ─────────────────────────
@app.errorhandler(Exception)
def log_exception(e):
    tb = traceback.format_exc()
    app.logger.error(f"Unhandled Exception:\n{tb}")
    return "Internal Server Error", 500

# ── 3) Punto de entrada ────────────────────────────────────────
def init_db():
    """Crea las tablas si no existen."""
    with app.app_context():
        db.create_all()

if __name__ == "__main__":
    init_db()
    # arrancamos Flask (si lo usas via `python run.py`)
    app.run(host="0.0.0.0", debug=False, port=9876)
