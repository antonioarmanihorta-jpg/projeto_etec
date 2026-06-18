from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from auth_router import auth_router
from admin_router import admin_router
from match_routes import match_router
from prof_router import prof_router
from rank_router import rank_router
from frontend_routes import frontend_router

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(match_router)
app.include_router(prof_router)
app.include_router(rank_router)
app.include_router(frontend_router)

# obviamente baixar o python e marcar a caixa "Add python to PATH"
# baixar os arquivos do projeto "ProjetoETECBackend"
# para criar no ambiente virtual, executar no powershell: py -m venv venv
# caso precise permitir a criacao de ambientes virtuais: (Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned)
# para ativar o ambiente virtual: .\venv\Scripts\activate
# para baixar os requerimentos: pip install -r requirements.txt
# para rodar o codigo, executar no terminal: uvicorn main:app --reload
# caso nao consiga baixar os requerimentos pelo comando pip install baixar: pip install fastapi uvicorn SQLAlchemy pymysql python-dotenv pyjwt requests nicegui==3.10.0
# para criar uma secret key, rodar: python -c "import secrets; print(secrets.token_hex(32))"
# C:\Users\Antonio\Downloads\projeto_etec-main\projeto_etec-main\backend\backend
# python backend/seed_db.py
# C:\Users\Antonio\Downloads\projeto_etec-main\projeto_etec-main\frontend
# ..\..\..\venv\Scripts\activate
# python -m src.main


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
