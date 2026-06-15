from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from models import Usuario, Partida, get_db
from auth_router import get_usuario_logado

rank_router = APIRouter(prefix="/api/ranks", tags=["Ranks e Placar (Global)"])

# eu montei essa função pra fazer os calculos pesados de soma de ponto e reuso na rota de rank global e rank de turma
def calcular_ranking(db: Session, id_turma=None):
    query = db.query(
        Usuario.id,
        Usuario.nome,
        func.sum(Partida.pontuacao).label('pontuacao_total')
    ).join(Partida, Usuario.id == Partida.id_usuario)\
     .filter(Partida.condicao == 'concluida', Usuario.tipo == 'aluno', Usuario.ativo == True)
    
    # se eu tiver passando o id da turma ali na frente, ele só inclui na soma os alunos daquela sala específica
    if id_turma is not None:
        query = query.filter(Usuario.id_turma == id_turma)
        
    # ele agrupa por aluno e ordena do cara q tem mais ponto pro q tem menos
    ranking_banco = query.group_by(Usuario.id).order_by(func.sum(Partida.pontuacao).desc()).all()
    
    # aqui eu uso list comprehension pra formatar do jeito q o front quer consumir
    return [
        {
            "posicao": posicao + 1,
            "id_aluno": linha.id,
            "nome": linha.nome,
            "pontuacao_total": linha.pontuacao_total or 0
        }
        for posicao, linha in enumerate(ranking_banco)
    ]

@rank_router.get("/geral")
def ranking_geral(db: Session = Depends(get_db)):
    # pega o rank do banco inteiro mas na hora de retornar eu mostro só o Top 10 ([:10])
    ranking_completo = calcular_ranking(db)
    return ranking_completo[:10]

@rank_router.get("/turma/{turma_id}")
def ranking_turma(turma_id: int, db: Session = Depends(get_db)):
    return calcular_ranking(db, id_turma=turma_id)

@rank_router.get("/me")
def minha_posicao_rank(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    if usuario_logado.tipo != 'aluno':
        raise HTTPException(status_code=403, detail="Apenas alunos podem ver sua própria posição")
        
    rank_geral_completo = calcular_ranking(db)
    rank_turma_completo = calcular_ranking(db, id_turma=usuario_logado.id_turma) if usuario_logado.id_turma else []
     
    posicao_geral = None
    minha_pontuacao = 0
    
    # faço um for simples vasculhando a lista pra achar em qual posição no rank o cara q ta logado se encontra
    for aluno in rank_geral_completo:
        if aluno["id_aluno"] == usuario_logado.id:
            posicao_geral = aluno["posicao"]
            minha_pontuacao = aluno["pontuacao_total"]
            break
            
    posicao_turma = None
    for aluno in rank_turma_completo:
        if aluno["id_aluno"] == usuario_logado.id:
            posicao_turma = aluno["posicao"]
            break

    return {
        "aluno": usuario_logado.nome,
        "pontuacao_total": minha_pontuacao,
        "posicao_geral": posicao_geral if posicao_geral else "Sem partidas concluídas",
        "posicao_turma": posicao_turma if posicao_turma else "Sem partidas ou sem turma"
    }