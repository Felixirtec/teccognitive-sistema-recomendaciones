from index_models import User, Permission
from config import id_tec_cognitive


def verify_user_request(mail, components_id, client_id):
    try:
        user = User.query.filter_by(CORREO_ELECTRONICO=mail).first()
        if not user:
            return False
        if user.department.APIM_CLAVE_SUSCRIPCION != client_id:
            return False
        if user.ID_DEPARTAMENTO != int(id_tec_cognitive) and not Permission.query.filter_by(ID_COMPONENTE = int(components_id), ID_DEPARTAMENTO = user.ID_DEPARTAMENTO).first():
            return False
        
        return True
    except Exception:
        return False

