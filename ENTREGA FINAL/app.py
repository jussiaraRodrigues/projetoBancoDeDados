import mysql.connector
from mysql.connector import Error
from datetime import datetime

def conectar_banco():
    try:
        return mysql.connector.connect(
            host='localhost',
            database='evento',
            user='root',       # Altere conforme o seu usuario local
            password='aluno'    # Altere conforme a sua senha local
        )
    except Error as e:
        print(f"Erro critico de conexao ao banco: {e}")
        return None

def ver_vagas(cursor):
    print("\n=== CONSULTAR VAGAS DE EVENTO ===")
    cursor.execute("SELECT evento_id, titulo FROM evento")
    eventos = cursor.fetchall()
    
    if not eventos:
        print("Nenhum evento cadastrado.")
        return
        
    print("Lista de Eventos Cadastrados:")
    for i, (id_ev, titulo) in enumerate(eventos, start=1):
        print(f"{i}. {titulo}")
        
    try:
        escolha = int(input("\nDe qual evento deseja pesquisar as vagas? Escolha o numero correspondente: "))
        if not (1 <= escolha <= len(eventos)):
            print("Opcao invalida.")
            return
        evento_id = eventos[escolha - 1][0]
        
        cursor.execute("SELECT * FROM view_vagas_eventos WHERE evento_id = %s", (evento_id,))
        colunas = [desc[0].lower() for desc in cursor.description]
        linha = cursor.fetchone()
        
        if linha:
            ev = dict(zip(colunas, linha))
            titulo = ev.get('nome_evento') or ev.get('titulo')
            status = ev.get('status_evento') or ev.get('status') or 'Aberto'
            cap = ev.get('capacidade_max', 0)
            inscritos = ev.get('total_inscritos', 0)
            livres = ev.get('vagas_disponiveis', cap)
            
            print("\n--- Resultado da Pesquisa ---")
            print(f"Evento: {titulo}")
            print(f"Status: {status}")
            print(f"Capacidade Maxima: {cap}")
            print(f"Total de Inscritos: {inscritos}")
            print(f"Vagas Restantes: {livres}")
        else:
            print("Erro ao buscar dados de vagas para este evento.")
            
    except ValueError:
        print("Entrada invalida. Digite um numero valido.")

def ver_agenda(cursor):
    print("\n=== AGENDA DOS PARTICIPANTES ===")
    cursor.execute("SELECT nome_participante, nome_evento, nome_atividade, horario_atividade FROM view_atividades_participante ORDER BY horario_atividade ASC")
    dados = cursor.fetchall()
    if not dados:
        print("Nenhum participante com atividades agendadas.")
        return
    for (nome, evento, atividade, horario) in dados:
        horario_formatado = horario.strftime("%d/%m/%Y %H:%M") if isinstance(horario, datetime) else horario
        print(f"Participante: {nome} -> Evento: {evento} | Atividade: {atividade} ({horario_formatado})")

def criar_evento(cursor, conexao):
    print("\n=== CADASTRAR NOVO EVENTO ===")
    titulo = input("Titulo do Evento: ")
    data_inicio_raw = input("Data/Hora de Inicio (Ex: 10/09/2026 08:00): ")
    data_fim_raw = input("Data/Hora de Fim (Ex: 11/09/2026 18:00): ")
    
    try:
        dt_ini = datetime.strptime(data_inicio_raw, "%d/%m/%Y %H:%M")
        data_inicio = dt_ini.strftime("%Y-%m-%d %H:%M:%S")
        
        dt_fim = datetime.strptime(data_fim_raw, "%d/%m/%Y %H:%M")
        data_fim = dt_fim.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        print("Erro: Formato de data invalido! Use o padrao DIA/MES/ANO HORA:MINUTO.")
        return

    local = input("Local/Auditorio: ")
    try:
        capacidade = int(input("Capacidade Maxima de Participantes: "))
    except ValueError:
        print("Erro: A capacidade deve ser um numero inteiro.")
        return

    try:
        cursor.callproc('sp_criar_evento', [titulo, data_inicio, data_fim, local, capacidade])
        conexao.commit()
        print(f"Sucesso: O evento '{titulo}' foi criado via Stored Procedure!")
    except Error as e:
        print(f"BLOQUEADO PELO BANCO: {e.msg}")

def criar_atividade(cursor, conexao):
    print("\n=== CADASTRAR NOVA ATIVIDADE ===")
    cursor.execute("SELECT evento_id, titulo FROM evento")
    eventos = cursor.fetchall()
    
    if not eventos:
        print("Nenhum evento cadastrado. Crie um evento antes de adicionar atividades.")
        return
        
    print("Lista de Eventos Cadastrados:")
    for i, (id_ev, titulo) in enumerate(eventos, start=1):
        print(f"{i}. {titulo}")
        
    try:
        escolha = int(input("\nDe qual evento sera esta atividade? Escolha o numero correspondente: "))
        if not (1 <= escolha <= len(eventos)):
            print("Opcao invalida.")
            return
        evento_id = eventos[escolha - 1][0]
    except ValueError:
        print("Entrada invalida.")
        return

    titulo = input("Titulo da Atividade: ")
    tipo = input("Tipo (Ex: Palestra, Workshop, Minicurso): ")
    data_hora_raw = input("Data/Hora da Atividade (Ex: 10/09/2026 14:30): ")
    duracao_raw = input("Duracao da Atividade (Ex: 02:00): ")
    
    try:
        dt_at = datetime.strptime(data_hora_raw, "%d/%m/%Y %H:%M")
        data_hora = dt_at.strftime("%Y-%m-%d %H:%M:%S")
        
        dt_dur = datetime.strptime(duracao_raw, "%H:%M")
        duracao = dt_dur.strftime("%H:%M:%S")
    except ValueError:
        print("Erro: Formato de data ou duracao invalido.")
        return

    try:
        vaga_limite = int(input("Limite de Vagas para esta Atividade: "))
    except ValueError:
        print("Erro: O limite de vagas deve ser um numero inteiro.")
        return

    try:
        cursor.callproc('sp_criar_atividade', [evento_id, titulo, tipo, data_hora, duracao, vaga_limite])
        conexao.commit()
        print(f"Sucesso: A atividade '{titulo}' foi criada via Stored Procedure!")
    except Error as e:
        print(f"BLOQUEADO PELO BANCO: {e.msg}")

def selecionar_evento(cursor):
    cursor.execute("SELECT evento_id, titulo FROM evento WHERE status_evento = 'Aberto'")
    eventos = cursor.fetchall()
    
    if not eventos:
        print("Nenhum evento com inscricoes abertas no momento.")
        return None
        
    print("\n--- Selecione o Evento ---")
    for i, (id_ev, titulo) in enumerate(eventos, start=1):
        print(f"{i}. {titulo}")
        
    try:
        opcao = int(input("Escolha o numero do evento: "))
        if 1 <= opcao <= len(eventos):
            return eventos[opcao - 1][0]
        print("Opcao invalida!")
    except ValueError:
        print("Digite um numero valido.")
    return None

def selecionar_ou_cadastrar_participante(cursor, conexao):
    print("\n--- Identificacao do Participante ---")
    print("1. Selecionar participante ja existente")
    print("2. Cadastrar novo participante agora")
    opcao = input("Escolha uma opcao (1-2): ")
    
    if opcao == '1':
        cursor.execute("SELECT participante_id, nome, cpf FROM participante")
        participantes = cursor.fetchall()
        if not participantes:
            print("Nenhum participante cadastrado no sistema ainda. Vamos cadastrar um novo.")
        else:
            print("\n--- Lista de Participantes ---")
            for i, (id_p, nome, cpf) in enumerate(participantes, start=1):
                print(f"{i}. {nome} (CPF: {cpf})")
            try:
                escolha = int(input("Escolha o numero do participante: "))
                if 1 <= escolha <= len(participantes):
                    return participantes[escolha - 1][0]
            except ValueError:
                pass
            print("Selecao invalida.")
            return None

    print("\n--- Novo Cadastro de Participante ---")
    nome = input("Nome Completo: ")
    email = input("E-mail: ")
    cpf = input("CPF (apenas numeros, 11 digitos): ")
    data_nasc_raw = input("Data de Nascimento (Ex: 12/05/2004): ")
    try:
        dt_nasc = datetime.strptime(data_nasc_raw, "%d/%m/%Y")
        data_nasc = dt_nasc.strftime("%Y-%m-%d")
    except ValueError:
        print("Erro: Formato de data de nascimento invalido! Use o padrao DIA/MES/ANO.")
        return None
    
    try:
        cursor.execute(
            "INSERT INTO participante (nome, email, cpf, data_nascimento) VALUES (%s, %s, %s, %s)",
            (nome, email, cpf, data_nasc)
        )
        conexao.commit()
        print("Participante cadastrado no banco com sucesso!")
        return cursor.lastrowid 
    except Error as e:
        print(f"Erro ao cadastrar participante: {e.msg}")
        return None

def inscrever_evento(cursor, conexao):
    print("\n=== NOVA INSCRIÇÃO EM EVENTO ===")
    evento_id = selecionar_evento(cursor)
    if not evento_id:
        return
        
    participante_id = selecionar_ou_cadastrar_participante(cursor, conexao)
    if not participante_id:
        return
        
    try:
        cursor.callproc('sp_inscrever_evento', [participante_id, evento_id])
        conexao.commit()
        print("Perfeito! Inscricao realizada com sucesso!")
    except Error as e:
        print(f"BLOQUEADO PELO BANCO: {e.msg}")

def inscrever_atividade(cursor, conexao):
    print("\n=== INSCREVER EM ATIVIDADE ===")
    cursor.execute("""
        SELECT i.inscricao_id, p.nome, e.titulo 
        FROM inscricao i 
        JOIN participante p ON i.participante_id = p.participante_id
        JOIN evento e ON i.evento_id = e.evento_id
        WHERE i.status_pagamento = 'Confirmado'
    """)
    inscricoes = cursor.fetchall()
    
    if not inscricoes:
        print("Nao ha inscricoes ativas em eventos para vincular a atividades.")
        return
        
    print("\n--- Selecione a Inscricao do Participante ---")
    for i, (id_ins, nome, evento) in enumerate(inscricoes, start=1):
        print(f"{i}. {nome} no evento '{evento}'")
        
    try:
        escolha_ins = int(input("Escolha o numero correspondente: "))
        if not (1 <= escolha_ins <= len(inscricoes)):
            print("Opcao invalida.")
            return
        inscricao_id = inscricoes[escolha_ins - 1][0]
    except ValueError:
        print("Entrada invalida.")
        return

    cursor.execute("SELECT atividade_id, titulo, tipo FROM atividade")
    atividades = cursor.fetchall()
    
    if not atividades:
        print("Nenhuma atividade cadastrada no sistema.")
        return
        
    print("\n--- Selecione a Atividade ---")
    for i, (id_at, titulo, tipo) in enumerate(atividades, start=1):
        print(f"{i}. [{tipo}] {titulo}")
        
    try:
        escolha_at = int(input("Escolha o numero da atividade: "))
        if not (1 <= escolha_at <= len(atividades)):
            print("Opcao invalida.")
            return
        atividade_id = atividades[escolha_at - 1][0]
    except ValueError:
        print("Entrada invalida.")
        return

    try:
        cursor.callproc('sp_inscrever_atividade', [inscricao_id, atividade_id])
        conexao.commit()
        print("Sucesso: Participante incluido na atividade!")
    except Error as e:
        print(f"BLOQUEADO PELO BANCO: {e.msg}")

def cancelar_inscricao(cursor, conexao):
    print("\n=== CANCELAR INSCRIÇÃO EM EVENTO ===")
    cursor.execute("""
        SELECT i.inscricao_id, p.nome, e.titulo 
        FROM inscricao i 
        JOIN participante p ON i.participante_id = p.participante_id
        JOIN evento e ON i.evento_id = e.evento_id
        WHERE i.status_pagamento = 'Confirmado'
    """)
    inscricoes = cursor.fetchall()
    
    if not inscricoes:
        print("Nenhuma inscricao ativa encontrada para cancelar.")
        return
        
    print("Lista de Inscricoes Ativas:")
    for i, (id_ins, nome, evento) in enumerate(inscricoes, start=1):
        print(f"{i}. Participante: {nome} | Evento: {evento}")
        
    try:
        escolha = int(input("\nQual inscricao deseja cancelar? Escolha o numero correspondente: "))
        if not (1 <= escolha <= len(inscricoes)):
            print("Opcao invalida.")
            return
        inscricao_id = inscricoes[escolha - 1][0]
    except ValueError:
        print("Entrada invalida.")
        return

    try:
        cursor.callproc('sp_cancelar_inscricao', [inscricao_id])
        conexao.commit()
        print("Sucesso: Inscricao cancelada e atividades vinculadas removidas pelo banco!")
    except Error as e:
        print(f"Erro operacional: {e.msg}")

def cancelar_inscricao_atividade(cursor, conexao):
    print("\n=== CANCELAR INSCRIÇÃO EM ATIVIDADE ===")
    cursor.execute("""
        SELECT ia.inscricao_id, ia.atividade_id, p.nome, a.titulo 
        FROM inscricao_atividade ia
        JOIN inscricao i ON ia.inscricao_id = i.inscricao_id
        JOIN participante p ON i.participante_id = p.participante_id
        JOIN atividade a ON ia.atividade_id = a.atividade_id
    """)
    inscricoes_at = cursor.fetchall()

    if not inscricoes_at:
        print("Nenhuma inscricao em atividade encontrada para cancelar.")
        return

    print("Lista de Inscricoes em Atividades:")
    for i, (id_ins, id_at, nome, atividade) in enumerate(inscricoes_at, start=1):
        print(f"{i}. Participante: {nome} | Atividade: {atividade}")

    try:
        escolha = int(input("\nQual inscricao em atividade deseja cancelar? Escolha o numero correspondente: "))
        if not (1 <= escolha <= len(inscricoes_at)):
            print("Opcao invalida.")
            return
        inscricao_id = inscricoes_at[escolha - 1][0]
        atividade_id = inscricoes_at[escolha - 1][1]
    except ValueError:
        print("Entrada invalida.")
        return

    try:
        cursor.callproc('sp_cancelar_inscricao_atividade', [inscricao_id, atividade_id])
        conexao.commit()
        print("Sucesso: Inscricao na atividade cancelada com sucesso!")
    except Error as e:
        print(f"Erro operacional: {e.msg}")

def alterar_status(cursor, conexao):
    print("\n=== ALTERAR STATUS DO EVENTO ===")
    cursor.execute("SELECT * FROM evento")
    colunas = [desc[0].lower() for desc in cursor.description]
    linhas = cursor.fetchall()
    eventos = [dict(zip(colunas, linha)) for linha in linhas]
    
    if not eventos:
        print("Nenhum evento cadastrado.")
        return
        
    print("Lista de Eventos Cadastrados:")
    for i, ev in enumerate(eventos, start=1):
        titulo = ev.get('titulo')
        status = ev.get('status_evento') or ev.get('status') or 'Aberto'
        print(f"{i}. {titulo} (Status Atual: {status})")
        
    try:
        escolha = int(input("\nDe qual evento sera trocado o status? Escolha o numero correspondente: "))
        if not (1 <= escolha <= len(eventos)):
            print("Opcao invalida.")
            return
        evento_id = eventos[escolha - 1].get('evento_id')
    except ValueError:
        print("Entrada invalida.")
        return
        
    print("Novos Estados possiveis: 1. Aberto | 2. Fechado | 3. Concluido | 4. Cancelado")
    op_status = input("Escolha o numero do novo status: ")
    status_map = {'1': 'Aberto', '2': 'Fechado', '3': 'Concluido', '4': 'Cancelado'}
    
    if op_status not in status_map:
        print("Status invalido.")
        return
        
    novo_status = status_map[op_status]
    try:
        cursor.callproc('sp_alterar_status_evento', [evento_id, novo_status])
        conexao.commit()
        print(f"Sucesso: Status do evento updated para '{novo_status}'!")
    except Error as e:
        print(f"Erro operacional: {e.msg}")

def menu():
    conexao = conectar_banco()
    if not conexao:
        return
    cursor = conexao.cursor()

    while True:
        print("\n" + "="*45)
        print("      SISTEMA DE GERENCIAMENTO DE EVENTOS")
        print("="*45)
        print("1. Ver Painel de Vagas de Eventos")
        print("2. Ver Agendas dos Participantes")
        print("3. Cadastrar Novo Evento")
        print("4. Cadastrar Nova Atividade")
        print("5. Inscrever / Cadastrar em Evento")
        print("6. Inscrever Participante em Atividade")
        print("7. Cancelar Inscricao em Evento")
        print("8. Cancelar Inscricao em Atividade")
        print("9. Alterar Status do Evento")
        print("10. Sair")
        
        opcao = input("Escolha uma opcao (1-10): ")
        
        if opcao == '1': ver_vagas(cursor)
        elif opcao == '2': ver_agenda(cursor)
        elif opcao == '3': criar_evento(cursor, conexao)
        elif opcao == '4': criar_atividade(cursor, conexao)
        elif opcao == '5': inscrever_evento(cursor, conexao)
        elif opcao == '6': inscrever_atividade(cursor, conexao)
        elif opcao == '7': cancelar_inscricao(cursor, conexao)
        elif opcao == '8': cancelar_inscricao_atividade(cursor, conexao)
        elif opcao == '9': alterar_status(cursor, conexao)
        elif opcao == '10':
            print("Encerrando o sistema...")
            break
        else:
            print("Opcao invalida!")

    cursor.close()
    conexao.close()

if __name__ == "__main__":
    menu()