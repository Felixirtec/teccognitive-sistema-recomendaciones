from run import app
import os
import io
from base64 import b64encode
import json
from config import user_basic_auth, password_basic_auth, client_id_tec_cognitive

userPass = user_basic_auth+":"+password_basic_auth
userPassEncoded = b64encode(userPass.encode('ascii'))
headers = {
    'Authorization': 'Basic %s' % userPassEncoded.decode("ascii"),
    'client_id': client_id_tec_cognitive,
    'mail': 'ana.balderrabano@tec.mx'#preguntar mail
}


def test_status_code_401():
    tester = app.test_client()
    response = tester.post("/clasificacionpregunta")
    assert response.status_code == 401


def test_metodo_no_valido():
    
    paylod = [{"jsonrpc": "2.0", "method": "clasificacion-pregunt", "params": {"Pregunta": "¿Como cambiarme de campus?","Respuesta":"Para iniciar tu transferencia a otro campus tienes dos opciones: 🤓 1. Ve a mi menu principal, selecciona **Servicios Escolares** y elige **Transferencias** 2. Dentro de [**mitec**](https://mitec.itesm.mx/) escribe en el buscador **Transferencia** y ahi podras ver cual es el proceso y podras hacer tu solicitud ☝ Recuerda que se te notificara cuando finalice el proceso a traves de tu correo institucional. Para cualquier duda envia un correo a **TECservices@servicios.tec.mx**"}}]
    
    headers_local = {
    'Authorization': 'Basic %s' % userPassEncoded.decode("ascii"),
    'mail': 'ana.balderrabano@tec.mx',
    'client_id': client_id_tec_cognitive,
    'Accept': 'application/json'
    }

    tester = app.test_client()
    response = tester.post(
        "/clasificacionpregunta",data=json.dumps(paylod), content_type='application/json', 
        headers=headers_local
    )
    assert response.status_code == 400
    assert response.data == b'[{"error":{"code":400,"message":"Metodo no valido"},"id":1,"jsonrpc":"2.0"}]\n'


def test_metodo_no_valido_2():
    
    paylod = [{"jsonrpc": "2.0", "method": "clasificacion-pregunt", "params": {"Pregunta": "¿Como cambiarme de campus?","Respuesta":"Para iniciar tu transferencia a otro campus tienes dos opciones: 🤓 1. Ve a mi menu principal, selecciona **Servicios Escolares** y elige **Transferencias** 2. Dentro de [**mitec**](https://mitec.itesm.mx/) escribe en el buscador **Transferencia** y ahi podras ver cual es el proceso y podras hacer tu solicitud ☝ Recuerda que se te notificara cuando finalice el proceso a traves de tu correo institucional. Para cualquier duda envia un correo a **TECservices@servicios.tec.mx**"}}]
    
    headers_local = {
    'Authorization': 'Basic %s' % userPassEncoded.decode("ascii"),
    'mail': 'ana.balderrabano@tec.mx',
    'client_id': client_id_tec_cognitive,
    'Accept': 'application/image'
    }

    tester = app.test_client()
    response = tester.post(
        "/clasificacionpregunta",data=json.dumps(paylod), content_type='application/json', 
        headers=headers_local
    )
    assert response.status_code == 400


def test_params():
    
    paylod = [{"jsonrpc": "2.0", "method": "clasificacion-pregunta", "params": {"Pregunta": "¿Como cambiarme de campus?","Respuesta":"Para iniciar tu transferencia a otro campus tienes dos opciones: 🤓 1. Ve a mi menu principal, selecciona **Servicios Escolares** y elige **Transferencias** 2. Dentro de [**mitec**](https://mitec.itesm.mx/) escribe en el buscador **Transferencia** y ahi podras ver cual es el proceso y podras hacer tu solicitud ☝ Recuerda que se te notificara cuando finalice el proceso a traves de tu correo institucional. Para cualquier duda envia un correo a **TECservices@servicios.tec.mx**"}}]
    
    headers_local = {
    'Authorization': 'Basic %s' % userPassEncoded.decode("ascii"),
    'mail': 'ana.balderrabano@tec.mx',
    'client_id': client_id_tec_cognitive,
    'Accept': 'application/json'
    }

    tester = app.test_client()
    response = tester.post(
        "/clasificacionpregunta", data=json.dumps(paylod), content_type='application/json', 
        headers=headers_local
    )
    assert response.status_code == 400


def test_401_2():
    
    paylod = [{"jsonrpc": "2.0", "method": "clasificacion-pregunta", "params": {"pregunta": "¿Como cambiarme de campus?","respuesta":"Para iniciar tu transferencia a otro campus tienes dos opciones: 🤓 1. Ve a mi menu principal, selecciona **Servicios Escolares** y elige **Transferencias** 2. Dentro de [**mitec**](https://mitec.itesm.mx/) escribe en el buscador **Transferencia** y ahi podras ver cual es el proceso y podras hacer tu solicitud ☝ Recuerda que se te notificara cuando finalice el proceso a traves de tu correo institucional. Para cualquier duda envia un correo a **TECservices@servicios.tec.mx**"}}]
    
    headers_local = {
    'Authorization': 'Basic %s' % userPassEncoded.decode("ascii"),
    'mail': 'ana.balderrabano@tec.mx',
    'client_id': "1234",
    'Accept': 'application/json'
    }

    tester = app.test_client()
    response = tester.post(
        "/clasificacionpregunta", data=json.dumps(paylod), content_type='application/json', 
        headers=headers_local
    )
    assert response.status_code == 401

def test_200():
    
    paylod = [{"jsonrpc": "2.0", "method": "clasificacion-pregunta", "params": {"pregunta": "¿Como cambiarme de campus?","respuesta":"Para iniciar tu transferencia a otro campus tienes dos opciones: 🤓 1. Ve a mi menu principal, selecciona **Servicios Escolares** y elige **Transferencias** 2. Dentro de [**mitec**](https://mitec.itesm.mx/) escribe en el buscador **Transferencia** y ahi podras ver cual es el proceso y podras hacer tu solicitud ☝ Recuerda que se te notificara cuando finalice el proceso a traves de tu correo institucional. Para cualquier duda envia un correo a **TECservices@servicios.tec.mx**"}}]
    
    headers_local = {
    'Authorization': 'Basic %s' % userPassEncoded.decode("ascii"),
    'mail': 'ana.balderrabano@tec.mx',
    'client_id': client_id_tec_cognitive,
    'Accept': 'application/json'
    }

    tester = app.test_client()
    response = tester.post(
        "/clasificacionpregunta", data=json.dumps(paylod), content_type='application/json', 
        headers=headers_local
    )
    assert response.status_code == 200