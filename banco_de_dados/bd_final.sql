CREATE SCHEMA jogo_ETEC;
use jogo_ETEC ;
SET FOREIGN_KEY_CHECKS = 1 ;
SET SQL_SAFE_UPDATES = 0 ;
SELECT @@default_storage_engine ;
-- ---------------------------------------------------------------------------------------------------
-- Tabela Usuário (Base para Alunos, Professores e Coordenadores)
CREATE TABLE Usuario (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(50) NOT NULL UNIQUE,
    senha VARCHAR(255) NOT NULL,
    situacao ENUM('Ativo', 'Inativo') DEFAULT 'Ativo',
    tipo ENUM('Aluno', 'Professor', 'Coordenador') NOT NULL,
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_alteracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    data_exclusao TIMESTAMP NULL DEFAULT NULL
);

-- Tabela Turma
CREATE TABLE Turma (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_professor INT,
    serie VARCHAR(6) NOT NULL,
    turma VARCHAR(1) NOT NULL,
    qtde_aluno SMALLINT DEFAULT 0,
    semestre_letivo TINYINT,
    ano_letivo YEAR NOT NULL,
    status ENUM('Ativo', 'Inativo') DEFAULT 'Ativo',
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_alteracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    data_exclusao TIMESTAMP NULL DEFAULT NULL,
    media_acerto DECIMAL(5,2) DEFAULT 0.00,
    media_erro DECIMAL(5,2) DEFAULT 0.00,
    total_questao SMALLINT DEFAULT 0,
    FOREIGN KEY (id_professor) REFERENCES Usuario(id) ON DELETE SET NULL
);

-- Tabela Aluno (Especialização/Herança da tabela Usuário)
CREATE TABLE Aluno (
    id_aluno INT PRIMARY KEY,
    id_turma INT,
    ra INT NOT NULL, 
    FOREIGN KEY (id_aluno) REFERENCES Usuario(id) ON DELETE CASCADE,
    FOREIGN KEY (id_turma) REFERENCES Turma(id) ON DELETE SET NULL
);

-- Tabela Tema
CREATE TABLE Tema (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(100) NOT NULL,
    qntd_acerto INT DEFAULT 0,
    qntd_erro INT DEFAULT 0,
    qntd_resposta INT DEFAULT 0
);

-- Tabela Resposta_Multipla_Escolha (Alternativas)
CREATE TABLE Resposta_Multipla_Escolha (
    id INT PRIMARY KEY AUTO_INCREMENT,
    resposta VARCHAR(200) NOT NULL,
    explicacao TEXT,
    dica_textual VARCHAR(400)
);

-- Tabela Pergunta_Multipla_Escolha
CREATE TABLE Pergunta_Multipla_Escolha (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_tema INT,
    enunciado TEXT NOT NULL,
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_alteracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    data_exclusao TIMESTAMP NULL DEFAULT NULL,
    Resposta_Multipla_Escolha_id INT,
    FOREIGN KEY (id_tema) REFERENCES Tema(id) ON DELETE SET NULL,
    FOREIGN KEY (Resposta_Multipla_Escolha_id) REFERENCES Resposta_Multipla_Escolha(id) ON DELETE SET NULL
);

-- Tabela Resposta_Associacao
CREATE TABLE Resposta_Associacao (
    id INT PRIMARY KEY AUTO_INCREMENT,
    resposta VARCHAR(200) NOT NULL,
    explicacao TEXT,
    dica_textual VARCHAR(400)
);

-- Tabela Pergunta_Associacao
CREATE TABLE Pergunta_Associacao (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_tema INT,
    id_resposta INT,
    texto_esquerda VARCHAR(100) NOT NULL,
    texto_direita VARCHAR(100) NOT NULL,
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_alteracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    data_exclusao TIMESTAMP NULL DEFAULT NULL,
    situacao ENUM('Ativo', 'Inativo') DEFAULT 'Ativo',
    FOREIGN KEY (id_tema) REFERENCES Tema(id) ON DELETE SET NULL,
    FOREIGN KEY (id_resposta) REFERENCES Resposta_Associacao(id) ON DELETE SET NULL
);

-- Tabela Tarefa
CREATE TABLE Tarefa (
    id INT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(50) NOT NULL,
    descricao TEXT,
    nota_maxima DECIMAL(5,2) DEFAULT 10.00,
    limite_tentativas TINYINT DEFAULT 1,
    tempo_limite SMALLINT, 
    data_entrega TIMESTAMP NULL,
    status ENUM('Pendente', 'Concluida') DEFAULT 'Pendente',
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_alteracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    data_exclusao TIMESTAMP NULL DEFAULT NULL
);

-- Tabela Associativa: Turma_Tarefa
CREATE TABLE Turma_Tarefa (
    id_turma INT,
    id_tarefa INT,
    PRIMARY KEY (id_turma, id_tarefa),
    FOREIGN KEY (id_turma) REFERENCES Turma(id) ON DELETE CASCADE,
    FOREIGN KEY (id_tarefa) REFERENCES Tarefa(id) ON DELETE CASCADE
);

-- Tabela Resposta_Tarefa 
CREATE TABLE Resposta_Tarefa (
    id_aluno INT,
    id_tarefa INT,
    nota DECIMAL(5,2) DEFAULT 0.00,
    qntd_acerto TINYINT DEFAULT 0,
    numero_tentativa TINYINT DEFAULT 1,
    tempo_total SMALLINT,
    data_envio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Avaliando', 'Corrigido') DEFAULT 'Avaliando',
    PRIMARY KEY (id_aluno, id_tarefa, numero_tentativa),
    FOREIGN KEY (id_aluno) REFERENCES Aluno(id_aluno) ON DELETE CASCADE,
    FOREIGN KEY (id_tarefa) REFERENCES Tarefa(id) ON DELETE CASCADE
);

-- Tabela Partida
CREATE TABLE Partida (
    id INT PRIMARY KEY AUTO_INCREMENT, 
    id_aluno INT NOT NULL,             
    id_turma_aluno INT,                
    id_multipla_escolha INT,
    id_associacao INT,
    pontuacao INT DEFAULT 0,
    tempo SMALLINT,
    quantidade_pergunta TINYINT DEFAULT 0,
    dificuldade ENUM('Facil', 'Medio', 'Dificil') NOT NULL,
    data TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    tipo ENUM('aleatoria', 'filtrada') NOT NULL,
    FOREIGN KEY (id_aluno) REFERENCES Aluno(id_aluno) ON DELETE CASCADE,
    FOREIGN KEY (id_turma_aluno) REFERENCES Turma(id) ON DELETE SET NULL,
    FOREIGN KEY (id_multipla_escolha) REFERENCES Pergunta_Multipla_Escolha(id) ON DELETE SET NULL,
    FOREIGN KEY (id_associacao) REFERENCES Pergunta_Associacao(id) ON DELETE SET NULL
);

-- Tabela Tema_Partida
CREATE TABLE Tema_Partida (
    id_partida INT,
    id_aluno_partida INT,
    id_turma_aluno INT,
    id_tema INT,
    PRIMARY KEY (id_partida, id_tema),
    FOREIGN KEY (id_partida) REFERENCES Partida(id) ON DELETE CASCADE,
    FOREIGN KEY (id_aluno_partida) REFERENCES Aluno(id_aluno) ON DELETE CASCADE,
    FOREIGN KEY (id_turma_aluno) REFERENCES Turma(id) ON DELETE SET NULL,
    FOREIGN KEY (id_tema) REFERENCES Tema(id) ON DELETE CASCADE
);

-- Tabela Ranking
CREATE TABLE Ranking (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_aluno INT NOT NULL,
    id_turma_aluno INT, 
    posicao SMALLINT,
    pontuacao_total INT DEFAULT 0,
    total_acerto INT DEFAULT 0,
    total_erro INT DEFAULT 0,
    total_questao SMALLINT DEFAULT 0,
    FOREIGN KEY (id_aluno) REFERENCES Aluno(id_aluno) ON DELETE CASCADE,
    FOREIGN KEY (id_turma_aluno) REFERENCES Turma(id) ON DELETE SET NULL
);
-- -----------------------------------------------------------------------------------------------------
SHOW TABLES;

-- Adicionando os campos de imagem na tabela de Múltipla Escolha
ALTER TABLE Pergunta_Multipla_Escolha 
ADD COLUMN caminho_imagem VARCHAR(255) NULL,
ADD COLUMN referencia_imagem VARCHAR(255) NULL;

-- Adicionando os campos de imagem na tabela de Associação
ALTER TABLE Pergunta_Associacao 
ADD COLUMN caminho_imagem VARCHAR(255) NULL,
ADD COLUMN referencia_imagem VARCHAR(255) NULL;

-- Adicionando os campos de imagem na tabela de Resposta de Múltipla Escolha
ALTER TABLE Resposta_Multipla_Escolha 
ADD COLUMN caminho_imagem VARCHAR(255) NULL,
ADD COLUMN referencia_imagem VARCHAR(255) NULL;

-- Adicionando os campos de imagem na tabela de Resposta de Associação
ALTER TABLE Resposta_Associacao 
ADD COLUMN caminho_imagem VARCHAR(255) NULL,
ADD COLUMN referencia_imagem VARCHAR(255) NULL;