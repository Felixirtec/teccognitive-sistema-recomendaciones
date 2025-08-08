# routes.py  
from config import app, db
from Routes.analizer_routes2 import analizador_archivos

# Regla para exponer el analizador de archivos
app.add_url_rule(
    "/analizadorarchivos",
    view_func=analizador_archivos,
    methods=["POST"]
)

@app.after_request
def after_request(response):
    db.session.close()
    return response
