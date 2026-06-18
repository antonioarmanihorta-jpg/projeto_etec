from models import get_db, Questao, Alternativa
from datetime import datetime

# Aqui estão as mesmas perguntas que estavam engessadas no seu frontend
perguntas_teste = [
    {
        'enunciado': 'Qual equipamento é mais adequado para separar líquidos imiscíveis?', 
        'opcoes': ['Funil de separação', 'Balança', 'Microscópio', 'Pipeta'], 
        'correta': 1 # A opção 1 ('Funil de separação') é a correta
    },
    {
        'enunciado': 'Qual é a função do condensador em um processo de destilação?', 
        'opcoes': ['Resfriar e condensar os vapores', 'Aumentar a temperatura da mistura', 'Separar os componentes por densidade', 'Medir a pressão do sistema'], 
        'correta': 1
    },
    {
        'enunciado': 'Qual equipamento é utilizado para medir a massa de um objeto?', 
        'opcoes': ['Balança', 'Microscópio', 'Pipeta', 'Funil de separação'], 
        'correta': 1
    },
    {
        'enunciado': 'Qual é a função de um microscópio?', 
        'opcoes': ['Aumentar a imagem de objetos pequenos', 'Separar líquidos imiscíveis', 'Medir a massa de um objeto', 'Resfriar vapores'], 
        'correta': 1
    },
    {
        'enunciado': 'Qual equipamento é utilizado para transferir líquidos em pequenas quantidades?', 
        'opcoes': ['Pipeta', 'Balança', 'Funil de separação', 'Microscópio'], 
        'correta': 1
    },
]

def inserir_dados():
    db = next(get_db())
    print("Iniciando injeção de perguntas no banco de dados...")
    
    for p in perguntas_teste:
        # 1. Inserir a Pergunta (Questao)
        nova_questao = Questao(
            enunciado=p['enunciado'], 
            nivel_dificuldade=1, 
            tipo_questao='multipla_escolha', 
            ativo=True,
            criado_por=1,
            dt_hora_criacao=datetime.now()
        )
        db.add(nova_questao)
        db.commit()
        db.refresh(nova_questao)
        
        # 2. Inserir as Alternativas da Pergunta
        for index, opcao in enumerate(p['opcoes'], start=1):
            nova_alt = Alternativa(id_questao=nova_questao.id, texto=opcao, is_correta=(index == p['correta']))
            db.add(nova_alt)
            
    db.commit()
    print("✅ Sucesso! Banco de dados populado. Pode fechar isso e jogar!")

if __name__ == "__main__":
    inserir_dados()