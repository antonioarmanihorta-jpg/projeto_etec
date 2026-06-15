from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime

from models import Turma, Usuario, Questao, Alternativa, Tarefa, FeedbackQuestao, TarefaQuestao, TurmaTarefa, get_db
from auth_router import get_usuario_logado

admin_router = APIRouter(prefix="/api/admin", tags=["Coordenador / Administração"])

# criei esses esquemas (schemas) pro pydantic saber o que esperar quando enviarem dados pro backend (ex: ao criar turma)
class TurmaCreate(BaseModel):
    serie: str
    nome_turma: str
    qtde_aluno: int
    semestre_letivo: int
    ano_letivo: int

class UsuarioCreate(BaseModel):
    nome: str
    email: str
    senha: str
    id_turma: int = None
    ra: str = None

class AlternativaCreate(BaseModel):
    texto: str
    is_correta: bool

class QuestaoCreate(BaseModel):
    id_tema: int
    enunciado: str
    tipo_questao: str  # 'multipla_escolha' ou 'associacao'
    nivel_dificuldade: int
    alternativas: list[AlternativaCreate]  # O frontend enviará uma lista com as 4 alternativas aqui

class TarefaCreate(BaseModel):
    titulo: str
    descricao: str
    nota_maxima: float
    limite_tentativas: int
    tempo_limite: int
    data_entrega: datetime
    ids_questoes: list[int]
    ids_turmas: list[int]

# criei essa função bem simples pra travar a rota se quem tiver acessando não for coordenador
def verificar_coordenador(usuario: Usuario):
    if usuario.tipo != "coordenador":
        raise HTTPException(status_code=403, detail="Acesso negado")

# como as questoes também podem ser mexidas pelo professor, eu fiz essa aqui que aceita os dois
def verificar_coord_ou_prof(usuario: Usuario):
    if usuario.tipo != "coordenador" and usuario.tipo != "professor":
        raise HTTPException(status_code=403, detail="Acesso negado. Apenas professores e coordenadores.")

@admin_router.get("/turmas")
def listar_turmas(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    turmas = db.query(Turma).filter(Turma.ativo == True).all()
    return turmas

@admin_router.post("/turmas")
def cadastrar_turma(turma_dados: TurmaCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    nova_turma = Turma(
        serie=turma_dados.serie,
        nome_turma=turma_dados.nome_turma,
        qtde_aluno=turma_dados.qtde_aluno,
        semestre_letivo=turma_dados.semestre_letivo,
        ano_letivo=turma_dados.ano_letivo,
        data_criacao=datetime.now()
    )
    db.add(nova_turma)
    db.commit()
    db.refresh(nova_turma)
    return {"mensagem": "Turma cadastrada com sucesso", "turma": nova_turma}

@admin_router.put("/turmas/{id}")
def editar_turma(id: int, turma_dados: TurmaCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    turma = db.query(Turma).filter(Turma.id == id, Turma.ativo == True).first()
    if not turma:
        raise HTTPException(status_code=404, detail="Turma não encontrada")
        
    turma.serie = turma_dados.serie
    turma.nome_turma = turma_dados.nome_turma
    turma.qtde_aluno = turma_dados.qtde_aluno
    turma.semestre_letivo = turma_dados.semestre_letivo
    turma.ano_letivo = turma_dados.ano_letivo
    turma.data_alteracao = datetime.now()
    
    db.commit()
    return {"mensagem": "Turma editada com sucesso"}

@admin_router.delete("/turmas/{id}")
def deletar_turma(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    turma = db.query(Turma).filter(Turma.id == id).first()
    if not turma:
        raise HTTPException(status_code=404, detail="Turma não encontrada")
        
    turma.ativo = False
    turma.data_exclusao = datetime.now()
    db.commit()
    return {"mensagem": "Turma removida (Soft delete)"}

@admin_router.get("/alunos")
def listar_alunos(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    alunos = db.query(Usuario).filter(Usuario.tipo == 'aluno', Usuario.ativo == True).all()
    return alunos

@admin_router.post("/alunos")
def cadastrar_aluno(aluno_dados: UsuarioCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    if not aluno_dados.email.endswith("@aluno.cps.sp.gov.br"):
        raise HTTPException(status_code=400, detail="O email do aluno deve obrigatoriamente terminar com @aluno.cps.sp.gov.br")
        
    novo_aluno = Usuario(
        nome=aluno_dados.nome,
        email=aluno_dados.email,
        senha_hash=aluno_dados.senha,
        tipo='aluno',
        id_turma=aluno_dados.id_turma,
        ra=aluno_dados.ra,
        data_criacao=datetime.now()
    )
    db.add(novo_aluno)
    db.commit()
    return {"mensagem": "Aluno cadastrado com sucesso"}

@admin_router.put("/alunos/{id}")
def editar_aluno(id: int, aluno_dados: UsuarioCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    if not aluno_dados.email.endswith("@aluno.cps.sp.gov.br"):
        raise HTTPException(status_code=400, detail="O email do aluno deve obrigatoriamente terminar com @aluno.cps.sp.gov.br")
        
    aluno = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'aluno').first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
        
    aluno.nome = aluno_dados.nome
    aluno.email = aluno_dados.email
    aluno.id_turma = aluno_dados.id_turma
    aluno.ra = aluno_dados.ra
    aluno.data_alteracao = datetime.now()
    db.commit()
    return {"mensagem": "Aluno editado com sucesso"}

@admin_router.delete("/alunos/{id}")
def deletar_aluno(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    aluno = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'aluno').first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
        
    # soft delete: em vez de dar drop de verdade e perder o histórico dele, eu só marco inativo
    aluno.ativo = False
    aluno.data_exclusao = datetime.now()
    db.commit()
    return {"mensagem": "Aluno removido (Soft delete) com sucesso"}

@admin_router.get("/professores")
def listar_profs(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    return db.query(Usuario).filter(Usuario.tipo == 'professor', Usuario.ativo == True).all()

@admin_router.post("/professores")
def cadastrar_prof(prof_dados: UsuarioCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    if not prof_dados.email.endswith("@cps.sp.gov.br") or prof_dados.email.endswith("@aluno.cps.sp.gov.br"):
        raise HTTPException(status_code=400, detail="O email institucional do professor deve terminar apenas com @cps.sp.gov.br")
        
    novo_prof = Usuario(
        nome=prof_dados.nome, email=prof_dados.email, senha_hash=prof_dados.senha,
        tipo='professor', data_criacao=datetime.now()
    )
    db.add(novo_prof)
    db.commit()
    return {"mensagem": "Professor cadastrado com sucesso"}

@admin_router.put("/professores/{id}")
def editar_prof(id: int, prof_dados: UsuarioCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    prof = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'professor').first()
    if not prof: raise HTTPException(status_code=404, detail="Professor não encontrado")

    prof.nome = prof_dados.nome
    prof.email = prof_dados.email
    prof.data_alteracao = datetime.now()
    db.commit()
    return {"mensagem": "Professor editado com sucesso"}

@admin_router.delete("/professores/{id}")
def deletar_prof(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coordenador(usuario_logado)
    prof = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'professor').first()
    if not prof: raise HTTPException(status_code=404, detail="Professor não encontrado")
    prof.ativo = False
    prof.data_exclusao = datetime.now()
    db.commit()
    return {"mensagem": "Professor removido (Soft delete) com sucesso"}


### ------------- QUESTOES ------------- ###

@admin_router.get("/questoes")
def ver_todas_questoes(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    return db.query(Questao).all()

@admin_router.post("/questoes")
def criar_questao(dados: QuestaoCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    
    # proteção rapida pro cara n mandar um tipo de questão bizarro q vai quebrar meu banco
    if dados.tipo_questao not in ['multipla_escolha', 'associacao']:
        raise HTTPException(status_code=400, detail="Tipo de questão inválido. Use 'multipla_escolha' ou 'associacao'.")
        
    nova_questao = Questao(
        id_tema=dados.id_tema, enunciado=dados.enunciado, tipo_questao=dados.tipo_questao,
        nivel_dificuldade=dados.nivel_dificuldade, criado_por=usuario_logado.id,
        dt_hora_criacao=datetime.now(), ativo=True
    )
    db.add(nova_questao)
    db.commit()
    db.refresh(nova_questao) # O banco gera o ID e preenche em nova_questao.id
    
    # aqui uso um for pra salvar todas as alternativas daquela mesma questão juntas
    for alt in dados.alternativas:
        nova_alternativa = Alternativa(
            id_questao=nova_questao.id,
            texto=alt.texto,
            is_correta=alt.is_correta
        )
        db.add(nova_alternativa)
        
    db.commit()
    
    return {"mensagem": "Questão criada com sucesso"}

@admin_router.put("/questoes/{id}")
def editar_questao(id: int, dados: QuestaoCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    
    if dados.tipo_questao not in ['multipla_escolha', 'associacao']:
        raise HTTPException(status_code=400, detail="Tipo de questão inválido. Use 'multipla_escolha' ou 'associacao'.")
        
    questao = db.query(Questao).filter(Questao.id == id).first()
    if not questao: raise HTTPException(status_code=404, detail="Questão não encontrada")
    
    questao.id_tema = dados.id_tema
    questao.enunciado = dados.enunciado
    questao.tipo_questao = dados.tipo_questao
    questao.nivel_dificuldade = dados.nivel_dificuldade
    questao.dt_hora_atualizacao = datetime.now()
    
    # na edição das alternativas eu achei mais facil apagar as antigas de uma vez e cadastrar essas novas que vieram
    db.query(Alternativa).filter(Alternativa.id_questao == id).delete()
    
    for alt in dados.alternativas:
        nova_alternativa = Alternativa(id_questao=id, texto=alt.texto, is_correta=alt.is_correta)
        db.add(nova_alternativa)
        
    db.commit()
    return {"mensagem": "Questão atualizada com sucesso"}

@admin_router.delete("/questoes/{id}")
def deletar_questao(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    questao = db.query(Questao).filter(Questao.id == id).first()
    if not questao: raise HTTPException(status_code=404, detail="Questão não encontrada")
    
    questao.ativo = False # uso o soft delete pra manter os logs
    questao.dt_hora_atualizacao = datetime.now()
    db.commit()
    return {"mensagem": f"Questão deletada pelo usuário ID {usuario_logado.id}"}

@admin_router.get("/questoes/reportadas")
def ver_questoes_reportadas(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    # rota pra puxar os bugs que os alunos mandarem no meio da partida
    reports = db.query(FeedbackQuestao).all()
    return reports

### ------------- TAREFAS ------------- ###

@admin_router.get("/tarefas")
def ver_todas_tarefas(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    
    # se for coordenador ele olha a tarefa de geral
    if usuario_logado.tipo == "coordenador":
        return db.query(Tarefa).all()
        
    # mas se for só professor eu trago apenas as que pertencem a ele pro painel não virar bagunça
    return db.query(Tarefa).filter(Tarefa.id_usuario == usuario_logado.id).all()

@admin_router.post("/tarefas")
def criar_tarefa(dados: TarefaCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    
    # Validação simples: a tarefa deve ter entre 1 e 100 questões
    if len(dados.ids_questoes) < 1 or len(dados.ids_questoes) > 100:
        raise HTTPException(status_code=400, detail="A tarefa deve ter entre 1 e 100 questões.")
        
    nova_tarefa = Tarefa(
        id_usuario=usuario_logado.id, titulo=dados.titulo, descricao=dados.descricao,
        nota_maxima=dados.nota_maxima, limite_tentativas=dados.limite_tentativas,
        tempo_limite=dados.tempo_limite, data_entrega=dados.data_entrega,
        disponibilidade='ativo', data_criacao=datetime.now()
    )
    db.add(nova_tarefa)
    db.commit()
    db.refresh(nova_tarefa)
    
    # faço um forzinho rapido pra ir cadastrando as questoes que pertencem a essa tarefa
    for id_questao in dados.ids_questoes:
        vinculo_questao = TarefaQuestao(id_tarefa=nova_tarefa.id, id_questao=id_questao)
        db.add(vinculo_questao)
        
    # e outro for pra ligar essa tarefa a quais turmas vao poder ver
    for id_turma in dados.ids_turmas:
        vinculo_turma = TurmaTarefa(id_tarefa=nova_tarefa.id, id_turma=id_turma)
        db.add(vinculo_turma)
        
    db.commit()
    return {"mensagem": "Tarefa criada com sucesso"}

@admin_router.put("/tarefas/{id}")
def editar_tarefa(id: int, dados: TarefaCreate, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    tarefa = db.query(Tarefa).filter(Tarefa.id == id).first()
    if not tarefa: raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    
    # barrando caso o professor queira mexer na tarefa do coleguinha kkk
    if usuario_logado.tipo == "professor" and tarefa.id_usuario != usuario_logado.id:
        raise HTTPException(status_code=403, detail="Você só pode editar as suas próprias tarefas.")
    
    tarefa.titulo = dados.titulo
    tarefa.descricao = dados.descricao
    tarefa.nota_maxima = dados.nota_maxima
    tarefa.limite_tentativas = dados.limite_tentativas
    tarefa.tempo_limite = dados.tempo_limite
    tarefa.data_alteracao = datetime.now()
    db.commit()
    return {"mensagem": "Tarefa atualizada com sucesso"}

@admin_router.delete("/tarefas/{id}")
def deletar_tarefa(id: int, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    verificar_coord_ou_prof(usuario_logado)
    tarefa = db.query(Tarefa).filter(Tarefa.id == id).first()
    
    if not tarefa: 
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    
    if usuario_logado.tipo == "professor" and tarefa.id_usuario != usuario_logado.id:
        raise HTTPException(status_code=403, detail="Você só pode remover as suas próprias tarefas.")
    
    tarefa.disponibilidade = 'inativo'
    tarefa.data_exclusao = datetime.now()
    db.commit()
    return {"mensagem": "Tarefa removida com sucesso (inativada)"}