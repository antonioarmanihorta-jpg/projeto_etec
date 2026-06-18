from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List
from sqlalchemy.orm import Session
from datetime import datetime

from models import Partida, Questao, Resposta, Ajuda, FeedbackQuestao, Usuario, Tarefa, RespostaTarefa, Alternativa, get_db
from auth_router import get_usuario_logado

match_router = APIRouter(prefix="/api", tags=["Partidas (O Jogo)"])

# esses schemas eu criei pro fastapi saber exatamente o formato de dados que ele vai receber lá do front
class IniciarPartidaRequest(BaseModel):
    modo: str
    dificuldade: int = 1
    total_questoes: int = 30

# Schema super simples para você cadastrar perguntas facilmente pelo /docs
class AdicionarQuestaoSimplesRequest(BaseModel):
    enunciado: str
    nivel_dificuldade: int = 1
    tipo_questao: str = "multipla_escolha" "associacao"
    alternativa_1: str
    alternativa_2: str
    alternativa_3: str
    alternativa_4: str
    alternativa_correta: int  # Coloque 1, 2, 3 ou 4 para dizer qual é a certa!

class ResponderRequest(BaseModel):
    id_questao: int
    id_alternativa: int
    ajuda_usada: bool = False

class ReportarRequest(BaseModel):
    mensagem: str

class RespostaTarefaItem(BaseModel):
    id_questao: int
    id_alternativa: int

class ResponderTarefaRequest(BaseModel):
    respostas: List[RespostaTarefaItem]
    numero_tentativa: int


# -------------------------------------------------------------
# ROTA NOVA: Adicionar perguntas pelo /docs de forma simplificada
# -------------------------------------------------------------
@match_router.post("/questoes/adicionar-facil", tags=["Testes e Setup"])
def adicionar_questao_facil(dados: AdicionarQuestaoSimplesRequest, db: Session = Depends(get_db)):
    # 1. Cria a pergunta
    nova_questao = Questao(
        enunciado=dados.enunciado,
        nivel_dificuldade=dados.nivel_dificuldade,
        tipo_questao=dados.tipo_questao,
        ativo=True,
        criado_por=1,
        dt_hora_criacao=datetime.now()
    )
    db.add(nova_questao)
    db.commit()
    db.refresh(nova_questao)
    
    # 2. Cria as 4 alternativas e marca a correta
    textos_alternativas = [dados.alternativa_1, dados.alternativa_2, dados.alternativa_3, dados.alternativa_4]
    
    for indice, texto in enumerate(textos_alternativas, start=1):
        nova_alt = Alternativa(
            id_questao=nova_questao.id,
            texto=texto,
            is_correta=(indice == dados.alternativa_correta)
        )
        db.add(nova_alt)
        
    db.commit()
    return {"mensagem": "Uhu! Questão e alternativas adicionadas com sucesso!", "id_questao_gerado": nova_questao.id}


# rota pra quando o aluno clica em iniciar o jogo
@match_router.post("/partidas/iniciar")
def iniciar_partida(dados: IniciarPartidaRequest, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    nova_partida = Partida(
        id_usuario=usuario_logado.id,
        pontuacao=0,
        total_questoes=dados.total_questoes,
        condicao='em_andamento',
        modo=dados.modo,
        nivel_dificuldade_atual=dados.dificuldade, 
        iniciada_em=datetime.now()
    )
    db.add(nova_partida)
    db.commit()
    db.refresh(nova_partida)
    
    return {"mensagem": "Partida iniciada!", "id_partida": nova_partida.id, "modo": nova_partida.modo}


# rota que busca qual é a próxima pergunta que vai aparecer pra ele
@match_router.get("/partidas/{id}/pergunta")
def proxima_pergunta(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    partida = db.query(Partida).filter(Partida.id == id, Partida.id_usuario == usuario_logado.id).first()
    if not partida or partida.condicao != 'em_andamento':
        raise HTTPException(status_code=400, detail="Partida não encontrada ou já encerrada.")

    # pego as que ele já respondeu pra não repetir pergunta
    respostas_anteriores = db.query(Resposta).filter(Resposta.id_partida == id).all()
    ids_respondidas = [resp.id_questao for resp in respostas_anteriores]
        
    if len(ids_respondidas) >= partida.total_questoes:
        return {"mensagem": "Você já respondeu o limite de questões. Encerre a partida!"}

    # busco uma pergunta no banco batendo com a dificuldade atual dele
    query_questao = db.query(Questao).filter(
        Questao.nivel_dificuldade == partida.nivel_dificuldade_atual,
        Questao.id.not_in(ids_respondidas),
        Questao.ativo == True
    )
    
    if partida.modo != 'aleatorio':
        query_questao = query_questao.filter(Questao.tipo_questao == partida.modo)
        
    proxima_questao = query_questao.first()
    if not proxima_questao:
        return {"mensagem": "Puxa, não achamos uma pergunta compatível. Encerre a partida ou tente pular."}

    # CORREÇÃO: Puxar as alternativas da pergunta no banco pra mandar também pro front
    alternativas = db.query(Alternativa).filter(Alternativa.id_questao == proxima_questao.id).all()

    return {
        "id": proxima_questao.id,
        "enunciado": getattr(proxima_questao, 'enunciado', 'Pergunta sem texto'),
        "nivel_dificuldade": proxima_questao.nivel_dificuldade,
        "alternativas": [{"id": alt.id, "texto": alt.texto} for alt in alternativas]
    }


# aqui o aluno manda a resposta que ele clicou avalia se ta certa
@match_router.post("/partidas/{id}/responder")
def responder_pergunta(id: int, dados: ResponderRequest, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    partida = db.query(Partida).filter(Partida.id == id, Partida.id_usuario == usuario_logado.id).first()
    
    if not partida or partida.condicao != 'em_andamento':
        raise HTTPException(status_code=400, detail="Partida não encontrada ou já encerrada.")

    alternativa_banco = db.query(Alternativa).filter(Alternativa.id == dados.id_alternativa).first()
    
    if not alternativa_banco:
        raise HTTPException(status_code=404, detail="Alternativa não encontrada.")
        
    acertou = alternativa_banco.is_correta

    # gravo a resposta no banco pro histórico dele
    nova_resposta = Resposta(
        id_partida=id, id_questao=dados.id_questao, id_alternativa=dados.id_alternativa,
        correta=acertou, ajuda_usada=dados.ajuda_usada, tempo_resposta=datetime.now()
    )
    db.add(nova_resposta)
    
    todas_respostas = db.query(Resposta).filter(Resposta.id_partida == id).order_by(Resposta.id.desc()).all()
    todas_respostas.insert(0, nova_resposta)
    
    # aqui é a minha lógica pra subir a dificuldade: 3 acertos seguidos ele sobe de nivel
    acertos_seguidos = 0
    for r in todas_respostas:
        if r.correta: 
            acertos_seguidos += 1
        else: 
            break
            
    if acertou:
        partida.pontuacao += 10
        if acertos_seguidos >= 3 and partida.nivel_dificuldade_atual < 3:
            partida.nivel_dificuldade_atual += 1
    else:
        # se errar, eu diminuo o nivel dele
        if partida.nivel_dificuldade_atual > 1:
            partida.nivel_dificuldade_atual -= 1
            
    db.commit()
    return {
        "acertou": acertou, "nova_pontuacao": partida.pontuacao, "nivel_atual": partida.nivel_dificuldade_atual
    }


# botão de dica da pergunta
@match_router.get("/partidas/{id}/ajuda")
def pedir_ajuda(id: int, id_questao: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    ajudas = db.query(Ajuda).filter(Ajuda.id_questao == id_questao).all()
    if not ajudas: return {"mensagem": "O professor não colocou ajudas para esta questão."}
    return ajudas


# se a pergunta tiver erro no enunciado, o aluno clica pra mandar um aviso
@match_router.post("/questoes/{id_questao}/reportar")
def reportar_erro(id_questao: int, dados: ReportarRequest, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    novo_report = FeedbackQuestao(
        id_questao=id_questao,
        id_usuario=usuario_logado.id,
        mensagem=dados.mensagem,
        data_reporte=datetime.now()
    )
    db.add(novo_report)
    db.commit()
    return {"mensagem": "Obrigado! Seu reporte foi enviado ao professor com sucesso."}


# finaliza o game e salva o status de concluido
@match_router.post("/partidas/{id}/encerrar")
def encerrar_partida(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    partida = db.query(Partida).filter(Partida.id == id, Partida.id_usuario == usuario_logado.id).first()
    
    if not partida:
        raise HTTPException(status_code=404, detail="Partida não encontrada.")
        
    partida.condicao = 'concluida'
    partida.finalizada_em = datetime.now()
    db.commit()
    return {"mensagem": "Partida encerrada!", "pontuacao_final": partida.pontuacao}

# puxa tudo que o aluno já jogou na vida pra mostrar num grafico ou tela
@match_router.get("/partidas/me/historico")
def meu_historico_partidas(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    if usuario_logado.tipo != 'aluno':
        raise HTTPException(status_code=403, detail="Apenas alunos tem histórico de partidas.")
        
    # pego as partidas só desse aluno logado
    partidas = db.query(Partida).filter(Partida.id_usuario == usuario_logado.id).all()
    
    # pego as respostas tambem pra saber os acertos no geral dele
    todas_respostas = db.query(Resposta).join(Partida).filter(Partida.id_usuario == usuario_logado.id).all()
    
    total_respondidas = len(todas_respostas)
    total_acertos = 0
    
    # Conta quantos acertos ele teve na vida
    for r in todas_respostas:
        if r.correta:
            total_acertos += 1
            
    # Calcula a porcentagem geral
    porcentagem = 0
    if total_respondidas > 0:
        porcentagem = (total_acertos / total_respondidas) * 100
        
    # Podemos devolver uma lista com os detalhes de cada partida, se o frontend quiser mostrar
    historico = []
    for p in partidas:
        historico.append({"id": p.id, "pontuacao": p.pontuacao, "status": p.condicao})
        
    return {"porcentagem_acertos_vida": round(porcentagem, 2), "total_partidas": len(partidas), "historico": historico}

@match_router.get("/tarefas")
def listar_tarefas(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    if usuario_logado.tipo != 'aluno':
        raise HTTPException(status_code=403, detail="Apenas alunos podem ver as tarefas.")
        
    # Lista as tarefas ativas de forma simples usando a sua modelagem
    tarefas = db.query(Tarefa).filter(Tarefa.disponibilidade == 'ativo').all()
    return tarefas

@match_router.post("/tarefas/{id_tarefa}/responder")
def responder_tarefa(id_tarefa: int, dados: ResponderTarefaRequest, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    if usuario_logado.tipo != 'aluno':
        raise HTTPException(status_code=403, detail="Apenas alunos podem responder tarefas.")
        
    tarefa = db.query(Tarefa).filter(Tarefa.id == id_tarefa).first()
    if not tarefa:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
        
    qtd_acerto = 0
    for resp in dados.respostas:
        alternativa = db.query(Alternativa).filter(Alternativa.id == resp.id_alternativa).first()
        if alternativa and alternativa.is_correta:
            qtd_acerto += 1
            
    total_questoes = len(dados.respostas) if dados.respostas else 1
    nota_final = (qtd_acerto / total_questoes) * float(tarefa.nota_maxima or 10.0)

    nova_resposta = RespostaTarefa(
        id_usuario=usuario_logado.id,
        id_tarefa=id_tarefa,
        nota=nota_final,
        qtd_acerto=qtd_acerto,
        numero_tentativa=dados.numero_tentativa,
        data_envio=datetime.now(),
        status='enviada'
    )
    db.add(nova_resposta)
    db.commit()
    return {"mensagem": "Tarefa enviada com sucesso!", "nota": nota_final, "acertos": qtd_acerto}
