from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models import Usuario, Partida, get_db
from auth_router import get_usuario_logado

prof_router = APIRouter(prefix="/api/prof", tags=["Professor / Gestão Acadêmica"])

@prof_router.get("/alunos/{id}/historico")
def ver_historico_aluno(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    # isso aqui trava a rota pra garantir que outro aluno não bisbilhote as notas e erros do amigo
    if usuario_logado.tipo not in ["professor", "coordenador"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
        
    # procuro quem é o abençoado que o professor clicou pra ver
    aluno = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'aluno').first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
        
    # e por fim devolvo todas as partidas dele ordenadas pela data (.desc() = das mais recentes pras mais antigas)
    partidas = db.query(Partida).filter(Partida.id_usuario == id).order_by(Partida.iniciada_em.desc()).all()
    
    return {
        "aluno": aluno.nome,
        "ra": aluno.ra,
        "total_partidas_jogadas": len(partidas),
        "historico_partidas": partidas
    }