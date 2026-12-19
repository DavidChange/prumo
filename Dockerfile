# Imagem da API do Prumo. As chaves nunca entram aqui: chegam como variáveis na hora de rodar.
FROM python:3.14-slim

WORKDIR /prumo
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=src/v1:src/v2:src/v3:src/v4:src/v5

# Primeiro as bibliotecas: mudar o código não instala tudo de novo
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# Sem poderes de administrador dentro do container
RUN useradd --no-create-home prumo
COPY --chown=prumo:prumo src ./src
USER prumo

# O Render escolhe a porta e avisa pela variável PORT
CMD ["sh", "-c", "exec uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}"]
