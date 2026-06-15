import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Boolean, Enum, ForeignKey, TIMESTAMP, DECIMAL, SmallInteger, Text, CheckConstraint
from sqlalchemy.orm import declarative_base, sessionmaker

# puxa as variáveis do arquivo oculto .env pra não deixar a senha do banco exposta no código
load_dotenv()

# pegando as informações do banco, se ele não achar no .env ele usa esses valores padrão (root, jogo_ETEC...)
db_user = os.getenv("DB_USER", "root")
db_password = os.getenv("DB_PASSWORD", "")
db_host = os.getenv("DB_HOST", "localhost")
db_name = os.getenv("DB_NAME", "jogo_ETEC")

# cria a conexao do banco apontando pro meu MySQL local
# fiz essa checagem de senha pra não bugar caso o mysql não tenha senha configurada
if db_password:
    DATABASE_URL = f"mysql+pymysql://{db_user}:{db_password}@{db_host}/{db_name}"
else:
    DATABASE_URL = f"mysql+pymysql://{db_user}@{db_host}/{db_name}"
db = create_engine(DATABASE_URL)

# cria a base que o SQLAlchemy usa pra montar as tabelas
Base = declarative_base()

# abre a sessão pra conseguir conversar com o banco
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db)

# essa função eu chamo em todas as rotas pra pegar a conexão e fechar ela no final pra não travar o sistema
def get_db():
    banco = SessionLocal()
    try:
        yield banco
    finally:
        banco.close()

# abaixo ficam as tabelas do meu banco de dados (o SQLAlchemy cria elas a partir dessas classes)
class Usuario(Base):
    __tablename__ = 'usuario'
    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(60), nullable=False, unique=True)
    senha_hash = Column(String(255), nullable=False)
    tipo = Column(Enum('aluno', 'professor', 'coordenador', name='tipo_usuario_enum'), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)
    data_criacao = Column(TIMESTAMP, nullable=False)
    data_alteracao = Column(TIMESTAMP)
    data_exclusao = Column(TIMESTAMP, nullable=True)
    id_turma = Column(Integer, ForeignKey('turma.id'), nullable=True)
    ra = Column(String(20), nullable=True)

class Turma(Base):
    __tablename__ = 'turma'
    id = Column(Integer, primary_key=True)
    serie = Column(String(6))
    nome_turma = Column('turma', String(1)) # Renomeado no Python para evitar conflito com o nome da tabela
    qtde_aluno = Column(SmallInteger)
    semestre_letivo = Column(SmallInteger)
    ano_letivo = Column(Integer)
    ativo = Column(Boolean, nullable=False, default=True)
    data_criacao = Column(TIMESTAMP, nullable=False)
    data_alteracao = Column(TIMESTAMP)
    data_exclusao = Column(TIMESTAMP, nullable=True)
    media_acerto = Column(DECIMAL(5, 2))
    media_erro = Column(DECIMAL(5, 2))
    total_questao = Column(SmallInteger)

class Tema(Base):
    __tablename__ = 'tema'
    id = Column(Integer, primary_key=True)
    nome = Column(String(100))
    qtde_acerto = Column(Integer)
    qtde_erro = Column(Integer)
    qtde_resposta = Column(Integer)

class Questao(Base):
    __tablename__ = 'questao'
    id = Column(Integer, primary_key=True)
    id_tema = Column(Integer, ForeignKey('tema.id'))
    enunciado = Column(Text, nullable=False)
    tipo_questao = Column(Enum('multipla_escolha', 'associacao', name='tipo_questao_enum'), nullable=False)
    nivel_dificuldade = Column(SmallInteger, CheckConstraint('nivel_dificuldade BETWEEN 1 AND 3'), nullable=False)
    imagem_url = Column(String(500), nullable=True)
    descricao_imagem = Column(String(255), nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    criado_por = Column(Integer, ForeignKey('usuario.id'), nullable=False)
    dt_hora_criacao = Column(TIMESTAMP, nullable=False)
    dt_hora_atualizacao = Column(TIMESTAMP)

class Alternativa(Base):
    __tablename__ = 'alternativa'
    id = Column(Integer, primary_key=True)
    id_questao = Column(Integer, ForeignKey('questao.id'), nullable=False)
    texto = Column(Text, nullable=False)
    imagem_url = Column(String(500), nullable=True)
    descricao_imagem = Column(String(255), nullable=True)
    is_correta = Column(Boolean, nullable=False, default=False)

class Ajuda(Base):
    __tablename__ = 'ajuda'
    id = Column(Integer, primary_key=True)
    id_questao = Column(Integer, ForeignKey('questao.id'), nullable=False)
    tipo = Column(Enum('eliminar_alternativa', 'dica_textual', name='tipo_ajuda_enum'), nullable=False)
    conteudo = Column(Text, nullable=False)

class FeedbackQuestao(Base):
    __tablename__ = 'feedback_questao'
    id = Column(Integer, primary_key=True)
    id_questao = Column(Integer, ForeignKey('questao.id'), nullable=False)
    id_usuario = Column(Integer, ForeignKey('usuario.id'), nullable=False)
    mensagem = Column(Text, nullable=False)
    resolvido = Column(Boolean, nullable=False, default=False)
    data_reporte = Column(TIMESTAMP, nullable=False)

class Partida(Base):
    __tablename__ = 'partida'
    id = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, ForeignKey('usuario.id'), nullable=False)
    pontuacao = Column(Integer, nullable=False, default=0)
    total_questoes = Column(SmallInteger, nullable=False, default=10)
    condicao = Column(Enum('em_andamento', 'concluida', 'abandonada', name='condicao_partida_enum'), nullable=False, default='em_andamento')
    modo = Column(Enum('aleatorio', 'associacao', 'multipla_escolha', name='modo_partida_enum'), nullable=False, default='aleatorio')
    nivel_dificuldade_atual = Column(SmallInteger, nullable=False, default=1)
    iniciada_em = Column(TIMESTAMP, nullable=False)
    finalizada_em = Column(TIMESTAMP, nullable=True)

class Resposta(Base):
    __tablename__ = 'resposta'
    id = Column(Integer, primary_key=True)
    id_partida = Column(Integer, ForeignKey('partida.id'))
    id_questao = Column(Integer, ForeignKey('questao.id'))
    id_alternativa = Column(Integer, ForeignKey('alternativa.id'))
    correta = Column(Boolean)
    ajuda_usada = Column(Boolean)
    tempo_resposta = Column(TIMESTAMP)

class Tarefa(Base):
    __tablename__ = 'tarefa'
    id = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, ForeignKey('usuario.id'))
    titulo = Column(String(50))
    descricao = Column(Text)
    nota_maxima = Column(DECIMAL(5, 2))
    limite_tentativas = Column(SmallInteger)
    tempo_limite = Column(SmallInteger)
    data_entrega = Column(TIMESTAMP)
    disponibilidade = Column(Enum('ativo', 'inativo', name='disp_tarefa_enum'))
    data_criacao = Column(TIMESTAMP)
    data_alteracao = Column(TIMESTAMP)
    data_exclusao = Column(TIMESTAMP)

class TurmaTarefa(Base):
    __tablename__ = 'turma_tarefa'
    id_turma = Column(Integer, ForeignKey('turma.id'), primary_key=True)
    id_tarefa = Column(Integer, ForeignKey('tarefa.id'), primary_key=True)

class TarefaQuestao(Base):
    __tablename__ = 'tarefa_questao'
    id_tarefa = Column(Integer, ForeignKey('tarefa.id'), primary_key=True)
    id_questao = Column(Integer, ForeignKey('questao.id'), primary_key=True)

class RespostaTarefa(Base):
    __tablename__ = 'resposta_tarefa'
    id = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, ForeignKey('usuario.id'), nullable=False)
    id_tarefa = Column(Integer, ForeignKey('tarefa.id'), nullable=False)
    nota = Column(DECIMAL(5, 2))
    qtd_acerto = Column(SmallInteger, nullable=False)
    numero_tentativa = Column(SmallInteger, nullable=False)
    tempo_total = Column(SmallInteger, nullable=True)
    data_envio = Column(TIMESTAMP, nullable=False)
    status = Column(Enum('em_andamento', 'enviada', 'corrigida', name='status_resposta_tarefa_enum'), nullable=False, default='em_andamento')

# isso aqui garante que, se não existirem, as tabelas sejam criadas la no MySQL automaticamente
Base.metadata.create_all(db)

from datetime import datetime

# fiz essa função pra já inserir usuários padrão na primeira vez que rodar, assim fica mais facil testar
def criar_usuarios_teste():
    banco = SessionLocal()
    try:
        if banco.query(Usuario).count() == 0:
            print("Criando usuários de teste no banco de dados...")
            
            coord = Usuario(nome="Coordenador Ana", email="coord@cps.sp.gov.br", senha_hash="123456", tipo="coordenador", data_criacao=datetime.now())
            
            prof = Usuario(nome="Professor Carlos", email="prof@cps.sp.gov.br", senha_hash="123456", tipo="professor", data_criacao=datetime.now())
            
            aluno = Usuario(nome="Aluno João", email="joao@aluno.cps.sp.gov.br", senha_hash="123456", tipo="aluno", data_criacao=datetime.now())
            
            banco.add(coord)
            banco.add(prof)
            banco.add(aluno)
            banco.commit()
            
            print("Usuários de teste criados com sucesso!")
            print("Logins disponíveis: coord@cps.sp.gov.br, prof@cps.sp.gov.br, joao@aluno.cps.sp.gov.br (Senha: 123456)")
    finally:
        banco.close()

criar_usuarios_teste()
