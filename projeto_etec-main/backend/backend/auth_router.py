from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session
import jwt
from datetime import datetime, timedelta, timezone

from models import Usuario, get_db

auth_router = APIRouter(prefix="/api/auth", tags=["Autenticação"])

SECRET_KEY = "chave_super_secreta_do_projeto_etec"
ALGORITHM = "HS256"
security = HTTPBearer()

class LoginRequest(BaseModel):
    email: str
    senha: str = None
    password: str = None

def criar_token(dados: dict):
    dados_copia = dados.copy()
    validade = datetime.now(timezone.utc) + timedelta(days=7)
    dados_copia.update({"exp": validade})
    
    token = jwt.encode(dados_copia, SECRET_KEY, algorithm=ALGORITHM)
    return token

def get_usuario_logado(credenciais: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credenciais.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email_usuario = payload.get("sub")
        
        usuario = db.query(Usuario).filter(Usuario.email == email_usuario).first()
        if usuario is None or usuario.ativo == False:
            raise HTTPException(status_code=401, detail="Usuário inativo ou não encontrado")
            
        return usuario
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirou! Faça login novamente.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido!")

@auth_router.post("/login")
def login(credenciais: LoginRequest, db: Session = Depends(get_db)):
    senha_enviada = credenciais.senha or credenciais.password
    usuario = db.query(Usuario).filter(Usuario.email == credenciais.email).first()
    
    if not usuario or usuario.senha_hash != senha_enviada:
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")
        
    if usuario.ativo == False:
         raise HTTPException(status_code=401, detail="Esta conta está desativada")

    token = criar_token(dados={"sub": usuario.email, "tipo": usuario.tipo})
    
    return {
        "mensagem": "Login realizado com sucesso", 
        "access_token": token,
        "tipo_usuario": usuario.tipo
    }

@auth_router.post("/logout")
def logout():
    return {"mensagem": "Logout com sucesso. O Frontend deve apagar o Token armazenado."}

@auth_router.get("/me")
def me(usuario_logado: Usuario = Depends(get_usuario_logado)):
    return {
        "id": usuario_logado.id,
        "email": usuario_logado.email,
        "nome": usuario_logado.nome,
        "tipo": usuario_logado.tipo,
        "user_type": usuario_logado.tipo,
        "id_turma": usuario_logado.id_turma
    }