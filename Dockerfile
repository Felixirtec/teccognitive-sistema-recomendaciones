# 1. Imagen base con Python 3.10
FROM python:3.10

# 2. Instalar dependencias del sistema, incluyendo ODBC runtime y dev
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      unixodbc \
      unixodbc-dev \
      curl \
      apt-transport-https \
      ffmpeg \
      libsm6 \
      libxext6 \
 && rm -rf /var/lib/apt/lists/*

# 3. Agregar repositorio de Microsoft y msodbcsql18
RUN curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
 && curl https://packages.microsoft.com/config/ubuntu/18.04/prod.list \
      > /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends \
      msodbcsql18 \
 && rm -rf /var/lib/apt/lists/*

# 4. Directorio de trabajo
WORKDIR /app

# 5. Copiar y instalar requirements de Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copiar el resto del código de la aplicación
#COPY Data/ ./Data/
COPY . .

# 7. Exponer el puerto que usa Flask
EXPOSE 9876

# 8. Arrancar el servidor con Gunicorn
CMD ["gunicorn","--capture-output","--log-level", "info","--bind", "0.0.0.0:9876","run:app"]

