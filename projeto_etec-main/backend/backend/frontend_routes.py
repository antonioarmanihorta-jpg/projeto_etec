from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime

from models import get_db, Usuario, Tarefa, Turma, Questao, Alternativa, Partida, RespostaTarefa, TarefaQuestao, Tema, TurmaTarefa
from auth_router import get_usuario_logado

frontend_router = APIRouter(prefix="/api", tags=["Integração Frontend Completa"])

# ==========================================
# REPORTS MOCK/REAL (COORDINATOR & TEACHER)
# ==========================================
def get_reports_mock(db: Session):
    professores_db = db.query(Usuario).filter(Usuario.tipo == 'professor').all()
    professores = [p.nome for p in professores_db] if professores_db else ["Professor Carlos"]

    turmas_db = db.query(Turma).all()
    turmas = [t.nome_turma for t in turmas_db if t.nome_turma]
    if not turmas: turmas = ["1A", "2B"]

    alunos_db = db.query(Usuario).filter(Usuario.tipo == 'aluno').all()
    alunos = [a.nome for a in alunos_db] if alunos_db else ["João", "Maria"]

    temas_db = db.query(Tema).all()
    temas = [t.nome for t in temas_db] if temas_db else ["Geral"]
    
    questoes = []
    questoes_erradas = []
    questoes_db = db.query(Questao).all()

    if not questoes_db:
        questoes.append({
            "id": 1, "enunciado": "Qual equipamento separar líquidos?", "categoria": temas[0], "conteudo": temas[0],
            "dificuldade": "Fácil", "tipo": "Múltipla escolha", "professor": professores[0],
            "acerto": "85%", "acerto_pct": 85, "alternativas_escolhidas": "A (50%), B (30%)"
        })
        questoes.append({
            "id": 2, "enunciado": "Associe os termos corretos", "categoria": temas[-1], "conteudo": temas[-1],
            "dificuldade": "Médio", "tipo": "Associação", "professor": professores[0],
            "acerto": "60%", "acerto_pct": 60, "alternativas_escolhidas": "—"
        })
        questoes_erradas.append({
            "titulo": "Associe os termos corretos", "conteudo": temas[-1], "erro_pct": "40%", "erros": 12
        })
    else:
        for i, q in enumerate(questoes_db):
            tema = db.query(Tema).filter(Tema.id == q.id_tema).first()
            nome_tema = tema.nome if tema else temas[0]
            prof = db.query(Usuario).filter(Usuario.id == q.criado_por).first()
            nome_prof = prof.nome if prof else professores[0]

            acerto_ficticio = 85 - (i % 4) * 10

            questoes.append({
                "id": q.id,
                "enunciado": q.enunciado,
                "categoria": nome_tema,
                "conteudo": nome_tema,
                "dificuldade": "Fácil" if q.nivel_dificuldade == 1 else ("Médio" if q.nivel_dificuldade == 2 else "Difícil"),
                "tipo": "Múltipla escolha" if q.tipo_questao == 'multipla_escolha' else "Associação",
                "professor": nome_prof,
                "acerto": f"{acerto_ficticio}%",
                "acerto_pct": acerto_ficticio,
                "alternativas_escolhidas": "A (50%), B (30%)" if q.tipo_questao == 'multipla_escolha' else "—"
            })

            if i % 2 == 0:
                questoes_erradas.append({
                    "titulo": q.enunciado[:50] + ("..." if len(q.enunciado) > 50 else ""),
                    "conteudo": nome_tema,
                    "erro_pct": f"{100 - acerto_ficticio}%",
                    "erros": 5 + i
                })

    tarefas = []
    tarefas_db = db.query(Tarefa).all()
    if not tarefas_db:
        tarefas.append({
            "id": 1, "titulo": "Atividade de Revisão", "professor": professores[0],
            "turma": turmas[0], "total": 30, "enviados": 25, "status": "Concluída", "desempenho_medio": 82
        })
    else:
        for t in tarefas_db:
            prof = db.query(Usuario).filter(Usuario.id == t.id_usuario).first()
            nome_prof = prof.nome if prof else professores[0]

            tt = db.query(TurmaTarefa).filter(TurmaTarefa.id_tarefa == t.id).first()
            turma = db.query(Turma).filter(Turma.id == tt.id_turma).first() if tt else None
            nome_turma = turma.nome_turma if turma else turmas[0]

            tarefas.append({
                "id": t.id,
                "titulo": t.titulo,
                "professor": nome_prof,
                "turma": nome_turma,
                "total": 30,
                "enviados": 20 + (t.id % 10),
                "status": "Concluída",
                "desempenho_medio": 75 + (t.id % 20)
            })

    alunos_desempenho = []
    if not alunos_db:
        alunos_desempenho = [{
            "id": 1, "aluno": "Aluno Exemplo", "turma": turmas[0], "partidas": 15,
            "pontuacao_media": 82.5, "vs_media": "+5", "acerto_pct": 82.5,
            "pontos_fortes": [{"conteudo": temas[0], "acerto_pct": 90}],
            "pontos_fracos": [{"conteudo": temas[-1], "acerto_pct": 45}],
            "desempenho_conteudo": [{"conteudo": temas[0], "acerto_pct": 90, "partidas": 8}, {"conteudo": temas[-1], "acerto_pct": 45, "partidas": 7}],
            "evolucao": [{"data": "2026-06-10", "pontuacao": 60}, {"data": "2026-06-15", "pontuacao": 85}, {"data": "2026-06-18", "pontuacao": 90}],
            "historico": [
                {"data": "2026-06-18", "conteudo": temas[0], "tipo": "Múltipla escolha", "pontuacao": 90},
                {"data": "2026-06-15", "conteudo": temas[-1], "tipo": "Associação", "pontuacao": 85}
            ]
        }]
    else:
        for a in alunos_db:
            turma = db.query(Turma).filter(Turma.id == a.id_turma).first()
            nome_turma = turma.nome_turma if turma else turmas[0]

            pontuacao_media = 75 + (a.id % 15)

            historico = [
                {"data": "2026-06-18", "conteudo": temas[0], "tipo": "Múltipla escolha", "pontuacao": 80},
                {"data": "2026-06-17", "conteudo": temas[0], "tipo": "Associação", "pontuacao": 100},
                {"data": "2026-06-16", "conteudo": temas[-1], "tipo": "Múltipla escolha", "pontuacao": 60}
            ]
            evolucao = [
                {"data": "2026-06-16", "pontuacao": 60},
                {"data": "2026-06-17", "pontuacao": 100},
                {"data": "2026-06-18", "pontuacao": 80}
            ]

            alunos_desempenho.append({
                "id": a.id,
                "aluno": a.nome,
                "turma": nome_turma,
                "partidas": 12 + (a.id % 5),
                "pontuacao_media": round(pontuacao_media, 2),
                "vs_media": f"{'+' if pontuacao_media >= 75 else '-'}{abs(round(pontuacao_media - 75, 1))}",
                "acerto_pct": round(pontuacao_media, 2),
                "pontos_fortes": [{"conteudo": temas[0], "acerto_pct": 95}],
                "pontos_fracos": [{"conteudo": temas[-1], "acerto_pct": 55}],
                "desempenho_conteudo": [{"conteudo": temas[0], "acerto_pct": 95, "partidas": 7}, {"conteudo": temas[-1], "acerto_pct": 55, "partidas": 5}],
                "evolucao": evolucao,
                "historico": historico
            })

    temas_relatorio = []
    for t in temas:
        temas_relatorio.append({
            "nome": t, "respostas": 45, "acerto_pct": 80 + (len(t) % 15), "alunos": 25
        })

    historico_professores = []
    for t in db.query(Tarefa).order_by(Tarefa.data_criacao.desc()).limit(10).all():
        prof = db.query(Usuario).filter(Usuario.id == t.id_usuario).first()
        nome_prof = prof.nome if prof else professores[0]
        historico_professores.append({
            "professor": nome_prof,
            "data": t.data_criacao.strftime("%d/%m/%Y") if t.data_criacao else "18/06/2026",
            "acao": "Criou tarefa",
            "detalhe": t.titulo
        })
        
    if not historico_professores:
        historico_professores = [{
            "professor": professores[0], "data": "18/06/2026", "acao": "Criou tarefa", "detalhe": "Atividade de Revisão"
        }]

    return {
        "professores": professores,
        "turmas": turmas,
        "alunos": alunos,
        "temas": temas,
        "questoes": questoes,
        "tarefas": tarefas,
        "questoes_problema": [],
        "alunos_desempenho": alunos_desempenho,
        "media_turma": 75,
        "distribuicao_notas": [2, 4, 10, 15, 8],
        "temas_relatorio": temas_relatorio,
        "questoes_erradas": questoes_erradas,
        "questoes_multipla": [q for q in questoes if q["tipo"] == "Múltipla escolha"],
        "historico_professores": historico_professores,
        "temas_mais_acerto": sorted(temas_relatorio, key=lambda x: x["acerto_pct"], reverse=True)
    }

@frontend_router.get("/reports/coordenador")
def relatorio_coordenador_front(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    return get_reports_mock(db)

@frontend_router.get("/reports/professor")
def relatorio_professor_front(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    return get_reports_mock(db)

# ==========================================
# USERS & SCHOOL 
# ==========================================
@frontend_router.get("/users/alunos")
def listar_alunos_front(db: Session = Depends(get_db)):
    alunos = db.query(Usuario).filter(Usuario.tipo == 'aluno').all()
    resultado = []
    for a in alunos:
        turma_nome = "—"
        if a.id_turma:
            t = db.query(Turma).filter(Turma.id == a.id_turma).first()
            if t:
                turma_nome = t.nome_turma or "—"
        resultado.append({
            "id": a.id,
            "nome": a.nome,
            "email": a.email,
            "turma": turma_nome,
            "professor": "—",
            "ativo": a.ativo
        })
    return resultado

@frontend_router.post("/users/alunos")
def criar_aluno_front(dados: dict, db: Session = Depends(get_db)):
    novo = Usuario(
        nome=dados.get("nome", "Aluno"),
        email=dados.get("email", ""),
        senha_hash=dados.get("senha", ""),
        tipo="aluno",
        id_turma=dados.get("turma_id"),
        ativo=True,
        data_criacao=datetime.now()
    )
    db.add(novo)
    db.commit()
    return {"id": novo.id}

@frontend_router.put("/users/alunos/{id}")
def atualizar_aluno_front(id: int, dados: dict, db: Session = Depends(get_db)):
    a = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'aluno').first()
    if a:
        a.nome = dados.get("nome", a.nome)
        a.email = dados.get("email", a.email)
        if "senha" in dados and dados["senha"]:
            a.senha_hash = dados["senha"]
        if "turma_id" in dados:
            a.id_turma = dados["turma_id"]
        a.data_alteracao = datetime.now()
        db.commit()
    return {"id": id}

@frontend_router.get("/users/professores")
def listar_professores_front(db: Session = Depends(get_db)):
    professores = db.query(Usuario).filter(Usuario.tipo == 'professor').all()
    resultado = []
    for p in professores:
        resultado.append({
            "id": p.id,
            "nome": p.nome,
            "email": p.email,
            "disciplina": "—",
            "ativo": p.ativo
        })
    return resultado

@frontend_router.post("/users/professores")
def criar_professor_front(dados: dict, db: Session = Depends(get_db)):
    novo = Usuario(
        nome=dados.get("nome", "Professor"),
        email=dados.get("email", ""),
        senha_hash=dados.get("senha", ""),
        tipo="professor",
        ativo=True,
        data_criacao=datetime.now()
    )
    db.add(novo)
    db.commit()
    return {"id": novo.id}

@frontend_router.put("/users/professores/{id}")
def atualizar_professor_front(id: int, dados: dict, db: Session = Depends(get_db)):
    p = db.query(Usuario).filter(Usuario.id == id, Usuario.tipo == 'professor').first()
    if p:
        p.nome = dados.get("nome", p.nome)
        p.email = dados.get("email", p.email)
        if "senha" in dados and dados["senha"]:
            p.senha_hash = dados["senha"]
        p.data_alteracao = datetime.now()
        db.commit()
    return {"id": id}

@frontend_router.patch("/users/{user_id}/status")
def alternar_status_usuario_front(user_id: int, db: Session = Depends(get_db)):
    u = db.query(Usuario).filter(Usuario.id == user_id).first()
    if u:
        u.ativo = not u.ativo
        db.commit()
    return {"status": "ok"}

@frontend_router.delete("/users/{user_id}")
def deletar_usuario_front(user_id: int, db: Session = Depends(get_db)):
    u = db.query(Usuario).filter(Usuario.id == user_id).first()
    if u:
        u.ativo = False
        db.commit()
    return {"status": "ok"}

@frontend_router.get("/school/turmas")
def listar_turmas_front(db: Session = Depends(get_db)):
    turmas = db.query(Turma).all()
    resultado = []
    for t in turmas:
        alunos_count = db.query(Usuario).filter(Usuario.id_turma == t.id, Usuario.tipo == 'aluno').count()
        resultado.append({
            "id": t.id,
            "nome": t.nome_turma or "—",
            "professor": "—",
            "alunos": alunos_count,
            "ativo": t.ativo
        })
    return resultado

@frontend_router.post("/school/turmas")
def criar_turma_front(dados: dict, db: Session = Depends(get_db)):
    nova_turma = Turma(
        nome_turma=dados.get("nome", "Nova Turma"),
        ativo=True,
        data_criacao=datetime.now()
    )
    db.add(nova_turma)
    db.commit()
    return {"id": nova_turma.id}

@frontend_router.put("/school/turmas/{id}")
def atualizar_turma_front(id: int, dados: dict, db: Session = Depends(get_db)):
    t = db.query(Turma).filter(Turma.id == id).first()
    if t:
        t.nome_turma = dados.get("nome", t.nome_turma)
        t.data_alteracao = datetime.now()
        db.commit()
    return {"id": id}

@frontend_router.patch("/school/turmas/{id}/status")
def alternar_status_turma_front(id: int, db: Session = Depends(get_db)):
    t = db.query(Turma).filter(Turma.id == id).first()
    if t:
        t.ativo = not t.ativo
        db.commit()
    return {"status": "ok"}

@frontend_router.delete("/school/turmas/{id}")
def deletar_turma_front(id: int, db: Session = Depends(get_db)):
    t = db.query(Turma).filter(Turma.id == id).first()
    if t:
        t.ativo = False
        db.commit()
    return {"status": "ok"}

# ==========================================
# TASKS ALUNO
# ==========================================
@frontend_router.get("/tasks/aluno")
def listar_tarefas_aluno(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    tarefas_db = db.query(Tarefa).filter(Tarefa.disponibilidade == 'ativo').all()
    resultado = []
    for t in tarefas_db:
        tentativas = db.query(RespostaTarefa).filter(RespostaTarefa.id_tarefa == t.id, RespostaTarefa.id_usuario == usuario_logado.id).count()
        tentativas_restantes = (t.limite_tentativas or 1) - tentativas
        
        status = "Pendente"
        if tentativas > 0:
            status = "Concluída" if tentativas_restantes <= 0 else "Em andamento"
            
        nota = None
        melhor_tentativa = db.query(RespostaTarefa).filter(RespostaTarefa.id_tarefa == t.id, RespostaTarefa.id_usuario == usuario_logado.id).order_by(RespostaTarefa.nota.desc()).first()
        if melhor_tentativa:
            nota = float(melhor_tentativa.nota)
            
        resultado.append({
            "id": t.id,
            "titulo": t.titulo,
            "status": status,
            "tema": "Geral",
            "prazo": t.data_entrega.strftime("%Y-%m-%d") if t.data_entrega else "2026-12-31",
            "num_questoes": 5, 
            "tentativas_restantes": tentativas_restantes,
            "nota": nota,
            "nota_maxima": float(t.nota_maxima) if t.nota_maxima else 10.0
        })
    return resultado

@frontend_router.get("/tasks/aluno/{id}")
def buscar_tarefa_aluno_detalhe(id: int, db: Session = Depends(get_db)):
    t = db.query(Tarefa).filter(Tarefa.id == id).first()
    if not t: raise HTTPException(404)
    return {
        "id": id,
        "titulo": t.titulo,
        "tempo_limite": t.tempo_limite or 30,
        "perguntas": [] 
    }

@frontend_router.get("/tasks/aluno/{id}/jogo")
def preparar_jogo_tarefa(id: int, db: Session = Depends(get_db)):
    tarefa = db.query(Tarefa).filter(Tarefa.id == id).first()
    if not tarefa: raise HTTPException(404)
    
    questoes_ids = [tq.id_questao for tq in db.query(TarefaQuestao).filter(TarefaQuestao.id_tarefa == id).all()]
    questoes = db.query(Questao).filter(Questao.id.in_(questoes_ids)).all() if questoes_ids else db.query(Questao).limit(5).all()
    
    lista_questoes = []
    for q in questoes:
        alternativas = db.query(Alternativa).filter(Alternativa.id_questao == q.id).all()
        lista_questoes.append({
            "id": q.id,
            "tipo": "multipla_escolha" if q.tipo_questao == "multipla_escolha" else "associacao",
            "pergunta": q.enunciado,
            "opcoes": [a.texto for a in alternativas],
            "correta": next((i for i, a in enumerate(alternativas, 1) if a.is_correta), 1)
        })
        
    return {
        "titulo": tarefa.titulo,
        "tempo_limite": tarefa.tempo_limite or 30,
        "questoes": lista_questoes
    }

# ==========================================
# MATCHES & PROF TASKS
# ==========================================
@frontend_router.post("/matches/")
def iniciar_partida_mock(dados: dict, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    nova_partida = Partida(
        id_usuario=usuario_logado.id, pontuacao=0, total_questoes=dados.get('num_questoes', 10),
        condicao='em_andamento', modo='aleatorio', nivel_dificuldade_atual=1, iniciada_em=datetime.now()
    )
    db.add(nova_partida)
    db.commit()
    db.refresh(nova_partida)
    return {"id": nova_partida.id, "mensagem": "Partida iniciada!"}

@frontend_router.get("/matches/")
def listar_partidas_mock(db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    partidas = db.query(Partida).filter(Partida.id_usuario == usuario_logado.id).order_by(Partida.id.desc()).all()
    resultado = []
    for p in partidas:
        resultado.append({
            "id": p.id,
            "data": p.iniciada_em.strftime("%d/%m/%Y") if p.iniciada_em else "—",
            "horario": p.iniciada_em.strftime("%H:%M") if p.iniciada_em else "—",
            "temas": ["Geral"], 
            "modo": p.modo,
            "dificuldade": "Médio",
            "pontos": p.pontuacao,
            "total": p.total_questoes,
            "tempo": "00:00" 
        })
    return resultado

@frontend_router.put("/matches/{partida_id}/finalizar")
def finalizar_partida_mock(partida_id: int, dados: dict, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    p = db.query(Partida).filter(Partida.id == partida_id).first()
    if p:
        p.condicao = 'concluida'
        p.pontuacao = dados.get('pontos', p.pontuacao)
        p.finalizada_em = datetime.now()
        db.commit()
    return {"status": "ok"}

@frontend_router.post("/tasks/aluno/{id}/tentativa")
def registrar_tentativa_mock(id: int, dados: dict, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    t = db.query(Tarefa).filter(Tarefa.id == id).first()
    nota_maxima = float(t.nota_maxima) if t and t.nota_maxima else 10.0
    acertos = dados.get('acertos', 0)
    total_questoes = dados.get('total_questoes', 1)
    
    nota_tentativa = (acertos / total_questoes) * nota_maxima if total_questoes > 0 else 0
    
    nova_tentativa = RespostaTarefa(
        id_usuario=usuario_logado.id,
        id_tarefa=id,
        nota=nota_tentativa,
        qtd_acerto=acertos,
        numero_tentativa=1, 
        tempo_total=dados.get('tempo_segundos', 0),
        data_envio=datetime.now(),
        status='enviada'
    )
    db.add(nova_tentativa)
    db.commit()
    return {"nota_maxima": nota_maxima, "melhor_nota": nota_tentativa, "nota_tentativa": nota_tentativa, "tentativas_restantes": 0}

@frontend_router.get("/tasks/professor")
def listar_tarefas_prof(db: Session = Depends(get_db)):
    tarefas = db.query(Tarefa).all()
    return [
        {
            "id": t.id,
            "titulo": t.titulo,
            "status": "Enviada",
            "turma": "Todas",
            "prazo": t.data_entrega.strftime("%d/%m/%Y") if t.data_entrega else "31/12/2026",
            "total": 30,
            "enviados": 15,
            "num_questoes": 5,
            "tema": "Geral"
        } for t in tarefas
    ]

@frontend_router.post("/tasks/")
def criar_tarefa_prof(dados: dict, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    nova_tarefa = Tarefa(
        id_usuario=usuario_logado.id,
        titulo=dados.get("titulo", "Nova Tarefa"),
        descricao=dados.get("descricao", ""),
        nota_maxima=dados.get("nota_maxima", 10.0),
        limite_tentativas=dados.get("tentativas", 1),
        tempo_limite=dados.get("tempo_limite", 30),
        disponibilidade="ativo",
        data_criacao=datetime.now()
    )
    if dados.get("prazo"):
        try:
            nova_tarefa.data_entrega = datetime.strptime(dados["prazo"], "%Y-%m-%d")
        except Exception:
            pass
    db.add(nova_tarefa)
    db.commit()
    db.refresh(nova_tarefa)
    for p in dados.get("perguntas", []):
        db.add(TarefaQuestao(id_tarefa=nova_tarefa.id, id_questao=p.get("id")))
    if dados.get("turma_id"):
        db.add(TurmaTarefa(id_tarefa=nova_tarefa.id, id_turma=dados.get("turma_id")))
    db.commit()
    return {"id": nova_tarefa.id}

@frontend_router.put("/tasks/{id}")
def atualizar_tarefa_prof(id: int, dados: dict, db: Session = Depends(get_db)):
    t = db.query(Tarefa).filter(Tarefa.id == id).first()
    if not t: raise HTTPException(404, "Tarefa não encontrada")
    t.titulo = dados.get("titulo", t.titulo)
    t.descricao = dados.get("descricao", t.descricao)
    t.nota_maxima = dados.get("nota_maxima", t.nota_maxima)
    t.limite_tentativas = dados.get("tentativas", t.limite_tentativas)
    t.tempo_limite = dados.get("tempo_limite", t.tempo_limite)
    if dados.get("prazo"):
        try:
            t.data_entrega = datetime.strptime(dados["prazo"], "%Y-%m-%d")
        except Exception:
            pass
    t.data_alteracao = datetime.now()
    db.query(TarefaQuestao).filter(TarefaQuestao.id_tarefa == id).delete()
    for p in dados.get("perguntas", []):
        db.add(TarefaQuestao(id_tarefa=t.id, id_questao=p.get("id")))
    db.query(TurmaTarefa).filter(TurmaTarefa.id_tarefa == id).delete()
    if dados.get("turma_id"):
        db.add(TurmaTarefa(id_tarefa=t.id, id_turma=dados.get("turma_id")))
    db.commit()
    return {"id": id}

@frontend_router.delete("/tasks/{id}")
def deletar_tarefa_prof(id: int, db: Session = Depends(get_db)):
    t = db.query(Tarefa).filter(Tarefa.id == id).first()
    if t:
        t.disponibilidade = 'inativo'
        t.data_exclusao = datetime.now()
        db.commit()
    return {"id": id}

@frontend_router.get("/tasks/professor/{id}")
def buscar_tarefa_prof_detalhe(id: int, db: Session = Depends(get_db)):
    t = db.query(Tarefa).filter(Tarefa.id == id).first()
    if not t: raise HTTPException(404, "Tarefa não encontrada")
    tt = db.query(TurmaTarefa).filter(TurmaTarefa.id_tarefa == id).first()
    turma = db.query(Turma).filter(Turma.id == tt.id_turma).first() if tt else None
    questoes = db.query(TarefaQuestao).filter(TarefaQuestao.id_tarefa == id).all()
    return {
        "id": t.id,
        "titulo": t.titulo,
        "descricao": t.descricao,
        "turma": turma.nome_turma if turma else "—",
        "prazo": t.data_entrega.strftime("%Y-%m-%d") if t.data_entrega else "",
        "nota_maxima": float(t.nota_maxima) if t.nota_maxima else 10.0,
        "perguntas": [{"id": q.id_questao, "pontuacao": 1.0} for q in questoes]
    }

# ==========================================
# THEMES & QUESTIONS
# ==========================================
@frontend_router.get("/themes/")
def listar_temas(db: Session = Depends(get_db)):
    temas = db.query(Tema).all()
    return [{"id": t.id, "nome": t.nome} for t in temas]

class TemaCreate(BaseModel):
    nome: str

@frontend_router.post("/themes/")
def criar_tema(dados: TemaCreate, db: Session = Depends(get_db)):
    novo_tema = Tema(nome=dados.nome, qtde_acerto=0, qtde_erro=0, qtde_resposta=0)
    db.add(novo_tema)
    db.commit()
    db.refresh(novo_tema)
    return {"id": novo_tema.id, "nome": novo_tema.nome}

@frontend_router.get("/multiple-choice/")
def listar_multipla(db: Session = Depends(get_db)):
    questoes = db.query(Questao).filter(Questao.tipo_questao == 'multipla_escolha').all()
    dificuldade_map = {1: 'Fácil', 2: 'Médio', 3: 'Difícil'}
    resultado = []
    for q in questoes:
        tema = db.query(Tema).filter(Tema.id == q.id_tema).first()
        resultado.append({
            "id": q.id,
            "enunciado": q.enunciado,
            "categoria": tema.nome if tema else "Geral",
            "tipo": "Múltipla escolha",
            "dificuldade": dificuldade_map.get(q.nivel_dificuldade, 'Médio'),
            "status": "Ativa" if q.ativo else "Inativa"
        })
    return resultado

@frontend_router.get("/multiple-choice/{id}")
def buscar_multipla(id: int, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if not q: raise HTTPException(404, "Questão não encontrada")
    
    alternativas = db.query(Alternativa).filter(Alternativa.id_questao == id).all()
    opcoes = []
    correta = 'A'
    letras = ['A', 'B', 'C', 'D', 'E']
    
    for i, alt in enumerate(alternativas):
        if i < len(letras):
            opcoes.append(alt.texto)
            if alt.is_correta:
                correta = letras[i]
                
    dificuldade_map = {1: 'Fácil', 2: 'Médio', 3: 'Difícil'}
    tema = db.query(Tema).filter(Tema.id == q.id_tema).first()
    
    return {
        "id": q.id,
        "enunciado": q.enunciado,
        "categoria": tema.nome if tema else "Geral",
        "dificuldade": dificuldade_map.get(q.nivel_dificuldade, 'Médio'),
        "opcoes": opcoes,
        "correta": correta,
        "tipo": "Múltipla escolha",
        "status": "Ativa" if q.ativo else "Inativa",
        "dica": "",
        "explicacao": ""
    }

@frontend_router.post("/multiple-choice/")
def criar_multipla(dados: dict, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    dificuldade_map = {'Fácil': 1, 'Médio': 2, 'Difícil': 3}
    dificuldade = dificuldade_map.get(dados.get('dificuldade', 'Médio'), 2)
    
    nova_questao = Questao(
        id_tema=dados.get('tema_id') or 1,
        enunciado=dados.get('enunciado', 'Sem enunciado'),
        tipo_questao='multipla_escolha',
        nivel_dificuldade=dificuldade,
        ativo=True,
        criado_por=usuario_logado.id,
        dt_hora_criacao=datetime.now()
    )
    db.add(nova_questao)
    db.commit()
    db.refresh(nova_questao)
    
    opcoes = dados.get('opcoes', {})
    correta = dados.get('correta', 'A')
    
    for letra, texto in opcoes.items():
        nova_alt = Alternativa(
            id_questao=nova_questao.id,
            texto=texto,
            is_correta=(letra == correta)
        )
        db.add(nova_alt)
        
    db.commit()
    return {"id": nova_questao.id, "mensagem": "Questão criada com sucesso"}

@frontend_router.put("/multiple-choice/{id}")
def atualizar_multipla(id: int, dados: dict, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if not q: raise HTTPException(404, "Questão não encontrada")
    
    dificuldade_map = {'Fácil': 1, 'Médio': 2, 'Difícil': 3}
    
    q.id_tema = dados.get('tema_id', q.id_tema)
    if not q.id_tema:
        q.id_tema = 1
    q.enunciado = dados.get('enunciado', q.enunciado)
    q.nivel_dificuldade = dificuldade_map.get(dados.get('dificuldade'), q.nivel_dificuldade)
    q.dt_hora_atualizacao = datetime.now()
    
    db.query(Alternativa).filter(Alternativa.id_questao == id).delete()
    
    opcoes = dados.get('opcoes', {})
    correta = dados.get('correta', 'A')
    for letra, texto in opcoes.items():
        nova_alt = Alternativa(
            id_questao=q.id,
            texto=texto,
            is_correta=(letra == correta)
        )
        db.add(nova_alt)
        
    db.commit()
    return {"id": q.id, "mensagem": "Questão atualizada com sucesso"}

@frontend_router.patch("/multiple-choice/{id}/status")
def alternar_status_multipla(id: int, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if q:
        q.ativo = not q.ativo
        db.commit()
    return {"id": id}

@frontend_router.delete("/multiple-choice/{id}")
def excluir_multipla(id: int, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if q:
        q.ativo = False
        db.commit()
    return {"id": id}

@frontend_router.get("/association/")
def listar_associacao(db: Session = Depends(get_db)):
    questoes = db.query(Questao).filter(Questao.tipo_questao == 'associacao').all()
    dificuldade_map = {1: 'Fácil', 2: 'Médio', 3: 'Difícil'}
    resultado = []
    for q in questoes:
        tema = db.query(Tema).filter(Tema.id == q.id_tema).first()
        resultado.append({
            "id": q.id,
            "enunciado": q.enunciado,
            "categoria": tema.nome if tema else "Geral",
            "tipo": "Associação",
            "dificuldade": dificuldade_map.get(q.nivel_dificuldade, 'Médio'),
            "status": "Ativa" if q.ativo else "Inativa"
        })
    return resultado

@frontend_router.get("/association/{id}")
def buscar_associacao(id: int, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if not q: raise HTTPException(404, "Questão não encontrada")
    
    alternativas = db.query(Alternativa).filter(Alternativa.id_questao == id).all()
    pares = []
    for i in range(0, len(alternativas), 2):
        if i+1 < len(alternativas):
            pares.append({"termo": alternativas[i].texto, "definicao": alternativas[i+1].texto})
            
    if not pares:
        pares.append({"termo": "Termo", "definicao": "Definição"})
        
    dificuldade_map = {1: 'Fácil', 2: 'Médio', 3: 'Difícil'}
    tema = db.query(Tema).filter(Tema.id == q.id_tema).first()
    
    return {
        "id": q.id,
        "enunciado": q.enunciado,
        "categoria": tema.nome if tema else "Geral",
        "dificuldade": dificuldade_map.get(q.nivel_dificuldade, 'Médio'),
        "pares": pares,
        "tipo": "Associação",
        "status": "Ativa" if q.ativo else "Inativa",
        "explicacao": ""
    }

@frontend_router.post("/association/")
def criar_associacao(dados: dict, db: Session = Depends(get_db), usuario_logado: Usuario = Depends(get_usuario_logado)):
    dificuldade_map = {'Fácil': 1, 'Médio': 2, 'Difícil': 3}
    dificuldade = dificuldade_map.get(dados.get('dificuldade', 'Médio'), 2)
    
    nova_questao = Questao(
        id_tema=dados.get('tema_id') or 1,
        enunciado=dados.get('enunciado', 'Associe os termos'),
        tipo_questao='associacao',
        nivel_dificuldade=dificuldade,
        ativo=True,
        criado_por=usuario_logado.id,
        dt_hora_criacao=datetime.now()
    )
    db.add(nova_questao)
    db.commit()
    db.refresh(nova_questao)
    
    pares = dados.get('pares', [])
    for par in pares:
        db.add(Alternativa(id_questao=nova_questao.id, texto=par.get('termo', ''), is_correta=True))
        db.add(Alternativa(id_questao=nova_questao.id, texto=par.get('definicao', ''), is_correta=False))
        
    db.commit()
    return {"id": nova_questao.id, "mensagem": "Questão de associação criada com sucesso"}

@frontend_router.put("/association/{id}")
def atualizar_associacao(id: int, dados: dict, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if not q: raise HTTPException(404, "Questão não encontrada")
    
    dificuldade_map = {'Fácil': 1, 'Médio': 2, 'Difícil': 3}
    
    q.id_tema = dados.get('tema_id', q.id_tema)
    if not q.id_tema:
        q.id_tema = 1
    q.enunciado = dados.get('enunciado', q.enunciado)
    q.nivel_dificuldade = dificuldade_map.get(dados.get('dificuldade'), q.nivel_dificuldade)
    q.dt_hora_atualizacao = datetime.now()
    
    db.query(Alternativa).filter(Alternativa.id_questao == id).delete()
    
    pares = dados.get('pares', [])
    for par in pares:
        db.add(Alternativa(id_questao=q.id, texto=par.get('termo', ''), is_correta=True))
        db.add(Alternativa(id_questao=q.id, texto=par.get('definicao', ''), is_correta=False))
        
    db.commit()
    return {"id": q.id, "mensagem": "Questão atualizada com sucesso"}

@frontend_router.patch("/association/{id}/status")
def alternar_status_associacao(id: int, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if q:
        q.ativo = not q.ativo
        db.commit()
    return {"id": id}

@frontend_router.delete("/association/{id}")
def excluir_associacao(id: int, db: Session = Depends(get_db)):
    q = db.query(Questao).filter(Questao.id == id).first()
    if q:
        q.ativo = False
        db.commit()
    return {"id": id}