from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
import jwt
from datetime import datetime, timedelta

from models import Usuario, get_db

auth_router = APIRouter(prefix="/api/auth", tags=["Autenticação"])

SECRET_KEY = "chave_super_secreta_do_projeto_etec"
ALGORITHM = "HS256"

class LoginRequest(BaseModel):
    email: str
    senha: str

def criar_token(dados: dict):
    dados_copia = dados.copy()
    validade = datetime.utcnow() + timedelta(hours=2)
    dados_copia.update({"exp": validade})
    
    token = jwt.encode(dados_copia, SECRET_KEY, algorithm=ALGORITHM)
    return token

def get_usuario_logado(token: str, db: Session = Depends(get_db)):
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
    usuario = db.query(Usuario).filter(Usuario.email == credenciais.email).first()
    
    if not usuario or usuario.senha_hash != credenciais.senha:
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