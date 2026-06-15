import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

print("🔍 A procurar e a ler o ficheiro .env...")

# 1. Carrega o ficheiro .env
load_dotenv()

# 2. Puxa as variáveis
host = os.getenv("DB_HOST")
user = os.getenv("DB_USER")
senha = os.getenv("DB_PASSWORD") or "" # O 'or ""' evita erros se a senha estiver vazia
name = os.getenv("DB_NAME")

# TESTE: Vamos ver se ele achou os dados!
print(f"Valores encontrados -> Host: {host} | User: {user} | Banco: {name}")

# Se o host for None, paramos por aqui porque ele não achou o .env
if host is None:
    print("❌ ERRO FATAL: O Python NÃO encontrou o seu arquivo .env! Verifique se ele está na mesma pasta.")
else:
    # 3. Monta a URL
    if senha:
        URL_BANCO = f"mysql+pymysql://{user}:{senha}@{host}/{name}"
    else:
        URL_BANCO = f"mysql+pymysql://{user}@{host}/{name}"

    # 4. Tenta conectar
    try:
        motor = create_engine(URL_BANCO)
        with motor.connect() as conexao:
            print("\n✅ SUCESSO ABSOLUTO! O .env foi lido e a ligação ao MySQL foi feita!")
    except Exception as erro:
        print("\n❌ ERRO NA LIGAÇÃO: ", erro)