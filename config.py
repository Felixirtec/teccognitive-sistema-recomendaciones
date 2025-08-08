# Librerias
#Librerias audio
import json
import logging
import os
import sys
import time
from pathlib import Path
import pprint
import datetime
from flask import jsonify
import re

# Librerias para crear la API
import urllib
from flask import Flask
from flask_wtf import CSRFProtect
from flask_basicauth import BasicAuth
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask import Flask, request, jsonify, make_response, send_file
from sqlalchemy.orm import relationship, backref
from passlib.apps import custom_app_context as pwd_context
# Librerias de azure
from azure.keyvault.secrets import SecretClient
from azure.identity import DefaultAzureCredential
from azure.core.credentials import AzureKeyCredential
from azure.ai.textanalytics import TextAnalyticsClient
from openai import AzureOpenAI
# Cargar .env
from dotenv import load_dotenv
load_dotenv()
wtf_csrf_check_default = os.getenv("WTF_CSRF_CHECK_DEFAULT")
keyVaultName = os.getenv("KEY_VAULT_NAME")
components_reco_id = os.getenv("COMPONENTS_ID")
components_reco_id = os.getenv("COMPONENTS_RECO_ID")

KVUri = f"https://{keyVaultName}.vault.azure.net"
credential_kv = DefaultAzureCredential(additionally_allowed_tenants=['*'])
client_kv = SecretClient(vault_url=KVUri, credential=credential_kv)

user_basic_auth = client_kv.get_secret("user-basicauth-api").value
password_basic_auth = client_kv.get_secret("password-basicauth-api").value
secret_key = client_kv.get_secret("secret-key-api").value
urls_cors = client_kv.get_secret("url-cors").value
user_db = client_kv.get_secret("db-user").value
password_db = client_kv.get_secret("db-password").value
url_db = client_kv.get_secret("db-url").value
name_db = client_kv.get_secret("db-name").value
id_tec_cognitive = client_kv.get_secret("id-teccognitive").value

# -----------------------------------------------------------------------------------------
# Open AI
model_name_openai = client_kv.get_secret("openia-model-deployment-name").value

url_azure_openai = client_kv.get_secret("openia-api-endpoint").value
key_azure_openai = client_kv.get_secret("openai-api-key").value
version_azure_openai = client_kv.get_secret("openai-api-version").value

openai_client = AzureOpenAI(
    api_key=key_azure_openai,  
    api_version=version_azure_openai,
    base_url=f"{url_azure_openai}/openai/deployments/{model_name_openai}",
)

model_name_openai_ada = client_kv.get_secret("openia-model-deployment-name-text-embedding-ada").value
version_azure_openai_ada = client_kv.get_secret("openai-api-version-text-embedding-ada").value
openai_client_ada = AzureOpenAI(
    api_key=key_azure_openai,
    api_version=version_azure_openai_ada,
    azure_endpoint=url_azure_openai,
)
# -----------------------------------------------------------------------------------------

#KEY VAULTS LANGUAGE
url_language = client_kv.get_secret("url-language").value 
key_language = client_kv.get_secret("key-language-api").value  
project_name_tema = client_kv.get_secret("tema-language").value 
deployment_name_tema = client_kv.get_secret("deploy-tema-language").value 
client_id_tec_cognitive = client_kv.get_secret("client-id-teccognitive").value

# Cliente de Text Analytics
text_analytics_client = TextAnalyticsClient(endpoint=url_language, credential=AzureKeyCredential(key_language))
"""
Diccionario que mapea los subtemas tanto como project name como deploy ya 
#que son 33 y de esta forma no se cargaran manualmente
"""
dict_general = {
    "Inscripciones": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria1v6",
        "deployment_name_subtema": "cat1v6",
    },
    "Servicio Social": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria2v1",
        "deployment_name_subtema": "cat2v1",
    },
    "Definiendo Horizontes": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria3v1",
        "deployment_name_subtema": "cat3v1",
    },
    "Seguro de Gastos Medicos Mayores SGMM": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria4v1",
        "deployment_name_subtema": "cat4v1",
    },
    "Sin respuesta": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria5v1",
        "deployment_name_subtema": "cat5v1",
    },
    "Tecnologias Educativas": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria6v1",
        "deployment_name_subtema": "cat6v1",
    },
    "miVidaTec": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria7v1",
        "deployment_name_subtema": "cat7v1",
    },
    "Cursos ULEAD": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria8v2",
        "deployment_name_subtema": "cat8v2",
    },
    "Servicios Escolares": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria9v2",
        "deployment_name_subtema": "cat9v2",
    },
    "Nivelacion flexible": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria11v1",
        "deployment_name_subtema": "cat11v1",
    },
    "Tesoreria": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria12v1",
        "deployment_name_subtema": "cat12v1",
    },
    "Mitec": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria13v2",
        "deployment_name_subtema": "cat13v2",
    },
    "Programas Internacionales": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria15v2",
        "deployment_name_subtema": "cat15v2",
    },
    "Soporte TI": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria16v1",
        "deployment_name_subtema": "cat16v1",
    },
    "Evaluacion del aprendizaje": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria17v1",
        "deployment_name_subtema": "cat17v1",
    },
    "Evaluacion inicial": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria18v1",
        "deployment_name_subtema": "cat18v1",
    },
    "Facturacion": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria19v2",
        "deployment_name_subtema": "cat19v2",
    },
    "CIC": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria20v1",
        "deployment_name_subtema": "cat20v1",
    },
    "Academicos": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria22v1",
        "deployment_name_subtema": "cat22v1",
    },
    "TECservices": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria23v1",
        "deployment_name_subtema": "cat23v1",
    },
    "LiFE": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria24v1",
        "deployment_name_subtema": "cat24v1",
    },
    "Movilidad": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria25v2",
        "deployment_name_subtema": "cat25v2",
    },
    "Credencial": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria26v1",
        "deployment_name_subtema": "cat26v1",
    },
    "Servicio Becario": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria27v1",
        "deployment_name_subtema": "cat27v1",
    },
    "Bienestar Estudiantil": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria28v1",
        "deployment_name_subtema": "cat28v1",
    },
    "Becas": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria30v2",
        "deployment_name_subtema": "cat30v2",
    },
    "Inversion Educativa": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria31v3",
        "deployment_name_subtema": "cat31v3",
    },
    "Calendario": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria32v1",
        "deployment_name_subtema": "cat32v1",
    },
    "Market TEC": {
        "project_name_subtema": "tecbot-tec-cognitive-categoria33v1",
        "deployment_name_subtema": "cat33v1",
    },
}

# Convierte el diccionario a JSON string
dict_general_json = json.dumps(dict_general)
# Guarda el JSON string en Azure Key Vault
dict_secret = client_kv.get_secret("dict-gral-json").value 
dict_gral_recuperado = json.loads(dict_secret)
#Create url conection to database
params = urllib.parse.quote_plus('Driver={ODBC Driver 18 for SQL Server};Server=tcp:'+url_db+',1433;Database='+name_db+';Uid='+user_db+';Pwd='+password_db+';Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;')

# El código que proporcionó está configurando la aplicación Flask y 
#configurando lo necesario
# configuraciones para autenticación y conexión a base de datos.
app = Flask(__name__)
csrf = CSRFProtect(app)
app.config['WTF_CSRF_CHECK_DEFAULT'] = wtf_csrf_check_default
app.config['BASIC_AUTH_USERNAME'] = user_basic_auth
app.secret_key = secret_key
app.config['BASIC_AUTH_PASSWORD'] = password_basic_auth
app.config['SQLALCHEMY_DATABASE_URI'] = "mssql+pyodbc:///?odbc_connect=%s" % params
app.config['SQLALCHEMY_COMMIT_ON_TEARDOWN'] = True
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


# La línea `basic_auth = BasicAuth(app)` crea una instancia de la clase `BasicAuth` y pasa
# la aplicación Flask `app` como argumento. Esto configura la autenticación básica para la aplicación,
# permitir a los usuarios autenticarse con un nombre de usuario y contraseña.
basic_auth = BasicAuth(app)

# `db = SQLAlchemy(app)` está creando una instancia de la clase SQLAlchemy y pasando la aplicación Flask
# `app` como argumento. Esto configura la biblioteca SQLAlchemy para trabajar con la aplicación Flask y
# proporciona una interfaz para interactuar con la base de datos.
db = SQLAlchemy(app)

# La línea `CORS(app,supports_credentials = True, origins = urls_cors, métodos = ["POST"])` es
# configurar el intercambio de recursos entre orígenes (CORS) para la aplicación Flask.
CORS(app, supports_credentials=True, origins=urls_cors, methods=["POST"])
