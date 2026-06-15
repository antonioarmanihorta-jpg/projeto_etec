from fastapi import FastAPI

app = FastAPI()

from auth_router import auth_router
from admin_router import admin_router
from match_routes import match_router
from prof_router import prof_router
from rank_router import rank_router

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(match_router)
app.include_router(prof_router)
app.include_router(rank_router)

# obviamente baixar o python e marcar a caixa "Add python to PATH"
# baixar os arquivos do projeto "ProjetoETECBackend"
# para criar no ambiente virtual, executar no powershell: py -m venv venv
# caso precise permitir a criacao de ambientes virtuais: (Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned)
# para ativar o ambiente virtual: .\venv\Scripts\activate
# para baixar os requerimentos: pip install -r requirements.txt
# para rodar o codigo, executar no terminal: uvicorn main:app --reload
# caso nao consiga baixar os requerimentos pelo comando pip install baixar: pip install fastapi uvicorn sqlalchemy passlib[bcrypt] python-jose[cryptography] python-dotenv python-multipart pyjwt pymysql
# ou tambem: pip install nicegui==3.10.0 annotated-types==0.7.0 anyio==4.9.0 bcrypt==4.3.0 cffi==1.17.1 click==8.1.8 colorama==0.4.6 cryptography==44.0.3 ecdsa==0.19.1 "fastapi>=0.128" greenlet==3.2.1 h11==0.16.0 idna==3.10 passlib==1.7.4 pyasn1==0.4.8 pycparser==2.22 "pydantic>=2.12" python-dotenv==1.1.0 python-jose==3.4.0 python-multipart==0.0.22 rsa==4.9.1 six==1.17.0 sniffio==1.3.1 SQLAlchemy==2.0.40 "typing-inspection>=0.4.2" "typing_extensions>=4.14.1" uvicorn==0.34.2 pyjwt pymysql
# para criar uma secret key, rodar: python -c "import secrets; print(secrets.token_hex(32))"

# para criar a database no MySQL mudar as informacoes no .env e colocar os seguintes comandos para visualizar os dados:
# CREATE DATABASE jogo_ETEC;
# USE jogo_ETEC;
# SHOW TABLES;
# SELECT id, nome, email, senha_hash, tipo FROM usuario;

# endpoint:
# dom.com/match/
# dom.com/auth/
# dom.com/admin/
# dom.com/prof/
# dom.com/rank/

# Rest APIs
# Get -> leitura/pegar
# Post -> enviar/criar
# Put/Patch -> editar
# Delete -> deletar
