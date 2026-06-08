import streamlit as st
import mysql.connector
from mysql.connector import Error
from datetime import datetime, time

st.set_page_config(page_title="Sistema de Gerenciamento de Eventos", layout="centered")
st.title("Sistema de Gerenciamento de Eventos")

def conectar_banco():
    try:
        return mysql.connector.connect(
            host='localhost',
            database='evento',
            user='root',       # Altere conforme o seu usuario local
            password='aluno'    # Altere conforme a sua senha local
        )
    except Error as e:
        st.error(f"Erro critico de conexao ao banco: {e}")
        return None

# Menu de Navegação na Barra Lateral
opcao = st.sidebar.selectbox(
    "Menu de Opcoes",
    [
        "1. Ver Painel de Vagas de Eventos",
        "2. Ver Agendas dos Participantes",
        "3. Cadastrar Novo Evento",
        "4. Cadastrar Nova Atividade",
        "5. Inscrever / Cadastrar em Evento",
        "6. Inscrever Participante em Atividade",
        "7. Cancelar Inscricao em Evento",
        "8. Cancelar Inscricao em Atividade",
        "9. Alterar Status do Evento"
    ]
)

# 1. VER PAINEL DE VAGAS DE EVENTOS
if "1." in opcao:
    st.header("Consultar Vagas de Evento")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("SELECT evento_id, titulo FROM evento")
        eventos = cursor.fetchall()
        
        if not eventos:
            st.info("Nenhum evento cadastrado.")
        else:
            nomes_eventos = [ev[1] for ev in eventos]
            escolha = st.selectbox("De qual evento deseja pesquisar as vagas? Selecione abaixo:", nomes_eventos)
            evento_id = eventos[nomes_eventos.index(escolha)][0]
            
            cursor.execute("SELECT * FROM view_vagas_eventos WHERE evento_id = %s", (evento_id,))
            colunas = [desc[0].lower() for desc in cursor.description]
            linha = cursor.fetchone()
            
            if linha:
                ev = dict(zip(colunas, linha))
                st.markdown("---")
                st.write(f"**Evento:** {ev.get('nome_evento') or ev.get('titulo')}")
                st.write(f"**Status:** {ev.get('status_evento') or ev.get('status') or 'Aberto'}")
                st.write(f"**Capacidade Maxima:** {ev.get('capacidade_max', 0)}")
                st.write(f"**Total de Inscritos:** {ev.get('total_inscritos', 0)}")
                st.write(f"**Vagas Restantes:** {ev.get('vagas_disponiveis', 0)}")
        cursor.close()
        conexao.close()

# 2. VER AGENDAS DOS PARTICIPANTES
elif "2." in opcao:
    st.header("Agenda dos Participantes")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("SELECT nome_participante, nome_evento, nome_atividade, horario_atividade FROM view_atividades_participante ORDER BY horario_atividade ASC")
        dados = cursor.fetchall()
        if not dados:
            st.info("Nenhum participante com atividades agendadas.")
        else:
            for (nome, evento, atividade, horario) in dados:
                horario_formatado = horario.strftime("%d/%m/%Y %H:%M") if isinstance(horario, datetime) else horario
                st.write(f"Participante: **{nome}** -> Evento: {evento} | Atividade: {atividade} ({horario_formatado})")
        cursor.close()
        conexao.close()

# 3. CADASTRAR NOVO EVENTO
elif "3." in opcao:
    st.header("Cadastrar Novo Evento")
    titulo = st.text_input("Titulo do Evento")
    
    col1, col2 = st.columns(2)
    with col1:
        d_ini = st.date_input("Data de Inicio")
        t_ini = st.time_input("Hora de Inicio", value=time(8, 0))
    with col2:
        d_fim = st.date_input("Data de Termino")
        t_fim = st.time_input("Hora de Termino", value=time(18, 0))
        
    local = st.text_input("Local / Auditorio")
    capacidade = st.number_input("Capacidade Maxima", min_value=1, step=1, value=50)
    
    if st.button("Salvar Evento"):
        data_inicio = datetime.combine(d_ini, t_ini)
        data_fim = datetime.combine(d_fim, t_fim)
        
        if data_fim <= data_inicio:
            st.error("Erro: A data de termino nao pode ser anterior ou igual a data de inicio.")
        else:
            conexao = conectar_banco()
            if conexao:
                cursor = conexao.cursor()
                try:
                    cursor.callproc('sp_criar_evento', [titulo, data_inicio.strftime("%Y-%m-%d %H:%M:%S"), data_fim.strftime("%Y-%m-%d %H:%M:%S"), local, capacidade])
                    conexao.commit()
                    st.success(f"Sucesso: O evento '{titulo}' foi criado via Stored Procedure!")
                except Error as e:
                    st.error(f"BLOQUEADO PELO BANCO: {e.msg}")
                cursor.close()
                conexao.close()

# 4. CADASTRAR NOVA ATIVIDADE
elif "4." in opcao:
    st.header("Cadastrar Nova Atividade")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("SELECT evento_id, titulo FROM evento")
        eventos = cursor.fetchall()
        
        if not eventos:
            st.info("Nenhum evento cadastrado. Crie um evento antes de adicionar atividades.")
        else:
            nomes_eventos = [ev[1] for ev in eventos]
            escolha = st.selectbox("De qual evento sera esta atividade?", nomes_eventos)
            evento_id = eventos[nomes_eventos.index(escolha)][0]
            
            titulo_at = st.text_input("Titulo da Atividade")
            tipo = st.text_input("Tipo (Ex: Palestra, Workshop, Minicurso)")
            
            col1, col2 = st.columns(2)
            with col1:
                d_at = st.date_input("Data da Atividade")
                t_at = st.time_input("Hora da Atividade")
            with col2:
                duracao_raw = st.time_input("Duracao da Atividade", value=time(2, 0))
                
            vaga_limite = st.number_input("Limite de Vagas", min_value=1, step=1, value=20)
            
            if st.button("Salvar Atividade"):
                data_hora = datetime.combine(d_at, t_at).strftime("%Y-%m-%d %H:%M:%S")
                duracao = duracao_raw.strftime("%H:%M:%S")
                
                try:
                    cursor.callproc('sp_criar_atividade', [evento_id, titulo_at, tipo, data_hora, duracao, vaga_limite])
                    conexao.commit()
                    st.success(f"Sucesso: A atividade '{titulo_at}' foi criada via Stored Procedure!")
                except Error as e:
                    st.error(f"BLOQUEADO PELO BANCO: {e.msg}")
        cursor.close()
        conexao.close()

# 5. INSCREVER / CADASTRAR EM EVENTO
elif "5." in opcao:
    st.header("Nova Inscricao em Evento")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("SELECT evento_id, titulo FROM evento WHERE status_evento = 'Aberto'")
        eventos = cursor.fetchall()
        
        if not eventos:
            st.info("Nenhum evento com inscricoes abertas no momento.")
        else:
            nomes_eventos = [ev[1] for ev in eventos]
            escolha_ev = st.selectbox("Selecione o Evento:", nomes_eventos)
            evento_id = eventos[nomes_eventos.index(escolha_ev)][0]
            
            tipo_part = st.radio("Identificacao do Participante", ["Selecionar participante ja existente", "Cadastrar novo participante agora"])
            
            if tipo_part == "Selecionar participante ja existente":
                cursor.execute("SELECT participante_id, nome, cpf FROM participante")
                participantes = cursor.fetchall()
                if not participantes:
                    st.warning("Nenhum participante cadastrado no sistema ainda.")
                else:
                    lista_p = [f"{p[1]} (CPF: {p[2]})" for p in participantes]
                    escolha_p = st.selectbox("Escolha o participante:", lista_p)
                    participante_id = participantes[lista_p.index(escolha_p)][0]
                    
                    if st.button("Confirmar Inscricao"):
                        try:
                            cursor.callproc('sp_inscrever_evento', [participante_id, evento_id])
                            conexao.commit()
                            st.success("Perfeito! Inscricao realizada com sucesso!")
                        except Error as e:
                            st.error(f"BLOQUEADO PELO BANCO: {e.msg}")
            else:
                with st.form("form_novo_p"):
                    nome_p = st.text_input("Nome Completo")
                    email_p = st.text_input("E-mail")
                    cpf_p = st.text_input("CPF (apenas numeros, 11 digitos)", max_chars=11)
                    data_nasc_p = st.date_input("Data de Nascimento", min_value=datetime(1900,1,1))
                    submetido = st.form_submit_button("Cadastrar e Inscrever no Evento")
                    
                    if submetido:
                        try:
                            cursor.execute(
                                "INSERT INTO participante (nome, email, cpf, data_nascimento) VALUES (%s, %s, %s, %s)",
                                (nome_p, email_p, cpf_p, data_nasc_p.strftime("%Y-%m-%d"))
                            )
                            conexao.commit()
                            novo_id = cursor.lastrowid
                            
                            cursor.callproc('sp_inscrever_evento', [novo_id, evento_id])
                            conexao.commit()
                            st.success("Participante cadastrado e inscrito no evento com sucesso!")
                        except Error as e:
                            st.error(f"Erro operacional: {e.msg}")
        cursor.close()
        conexao.close()

# 6. INSCREVER PARTICIPANTE EM ATIVIDADE
elif "6." in opcao:
    st.header("Inscrever em Atividade")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("""
            SELECT i.inscricao_id, p.nome, e.titulo 
            FROM inscricao i 
            JOIN participante p ON i.participante_id = p.participante_id
            JOIN evento e ON i.evento_id = e.evento_id
            WHERE i.status_pagamento = 'Confirmado'
        """)
        inscricoes = cursor.fetchall()
        
        if not inscricoes:
            st.info("Nao ha inscricoes ativas em eventos para vincular a atividades.")
        else:
            lista_ins = [f"Participante: {ins[1]} | Evento: {ins[2]}" for ins in inscricoes]
            escolha_ins = st.selectbox("Selecione a Inscricao do Participante:", lista_ins)
            inscricao_id = inscricoes[lista_ins.index(escolha_ins)][0]
            
            cursor.execute("SELECT atividade_id, titulo, tipo FROM atividade")
            atividades = cursor.fetchall()
            
            if not atividades:
                st.info("Nenhuma atividade cadastrada no sistema.")
            else:
                lista_at = [f"[{at[2]}] {at[1]}" for at in atividades]
                escolha_at = st.selectbox("Selecione a Atividade:", lista_at)
                atividade_id = atividades[lista_at.index(escolha_at)][0]
                
                if st.button("Confirmar Inscricao na Atividade"):
                    try:
                        cursor.callproc('sp_inscrever_atividade', [inscricao_id, atividade_id])
                        conexao.commit()
                        st.success("Sucesso: Participante incluido na atividade!")
                    except Error as e:
                        st.error(f"BLOQUEADO PELO BANCO: {e.msg}")
        cursor.close()
        conexao.close()

# 7. CANCELAR INSCRIÇÃO EM EVENTO
elif "7." in opcao:
    st.header("Cancelar Inscricao em Evento")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("""
            SELECT i.inscricao_id, p.nome, e.titulo 
            FROM inscricao i 
            JOIN participante p ON i.participante_id = p.participante_id
            JOIN evento e ON i.evento_id = e.evento_id
            WHERE i.status_pagamento = 'Confirmado'
        """)
        inscricoes = cursor.fetchall()
        
        if not inscricoes:
            st.info("Nenhuma inscricao ativa encontrada para cancelar.")
        else:
            lista_ins = [f"Participante: {ins[1]} | Evento: {ins[2]}" for ins in inscricoes]
            escolha = st.selectbox("Qual inscricao deseja cancelar? Selecione abaixo:", lista_ins)
            inscricao_id = inscricoes[lista_ins.index(escolha)][0]
            
            if st.button("Executar Cancelamento"):
                try:
                    cursor.callproc('sp_cancelar_inscricao', [inscricao_id])
                    conexao.commit()
                    st.success("Sucesso: Inscricao cancelada e atividades removidas pelo banco!")
                except Error as e:
                    st.error(f"Erro operacional: {e.msg}")
        cursor.close()
        conexao.close()

# 8. CANCELAR INSCRIÇÃO EM ATIVIDADE
elif "8." in opcao:
    st.header("Cancelar Inscricao em Atividade")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("""
            SELECT ia.inscricao_id, ia.atividade_id, p.nome, a.titulo 
            FROM inscricao_atividade ia
            JOIN inscricao i ON ia.inscricao_id = i.inscricao_id
            JOIN participante p ON i.participante_id = p.participante_id
            JOIN atividade a ON ia.atividade_id = a.atividade_id
        """)
        inscricoes_at = cursor.fetchall()
        
        if not inscricoes_at:
            st.info("Nenhuma inscricao em atividade encontrada para cancelar.")
        else:
            lista_ins_at = [f"Participante: {iat[2]} | Atividade: {iat[3]}" for iat in inscricoes_at]
            escolha = st.selectbox("Qual inscricao em atividade deseja cancelar?", lista_ins_at)
            inscricao_id = inscricoes_at[lista_ins_at.index(escolha)][0]
            atividade_id = inscricoes_at[lista_ins_at.index(escolha)][1]
            
            if st.button("Remover da Atividade"):
                try:
                    cursor.callproc('sp_cancelar_inscricao_atividade', [inscricao_id, atividade_id])
                    conexao.commit()
                    st.success("Sucesso: Inscricao na atividade cancelada com sucesso!")
                except Error as e:
                    st.error(f"Erro operacional: {e.msg}")
        cursor.close()
        conexao.close()

# 9. ALTERAR STATUS DO EVENTO
elif "9." in opcao:
    st.header("Alterar Status do Evento")
    conexao = conectar_banco()
    if conexao:
        cursor = conexao.cursor()
        cursor.execute("SELECT * FROM evento")
        colunas = [desc[0].lower() for desc in cursor.description]
        linhas = cursor.fetchall()
        eventos = [dict(zip(colunas, linha)) for linha in linhas]
        
        if not eventos:
            st.info("Nenhum evento cadastrado.")
        else:
            lista_ev = [f"{ev.get('titulo')} (Status: {ev.get('status_evento') or ev.get('status')})" for ev in eventos]
            escolha = st.selectbox("De qual evento sera trocado o status? Selecione abaixo:", lista_ev)
            evento_id = eventos[lista_ev.index(escolha)].get('evento_id')
            
            novo_status = st.selectbox("Selecione o novo status:", ["Aberto", "Fechado", "Concluido", "Cancelado"])
            
            if st.button("Atualizar Status"):
                try:
                    cursor.callproc('sp_alterar_status_evento', [evento_id, novo_status])
                    conexao.commit()
                    st.success(f"Sucesso: Status do evento atualizado para '{novo_status}'!")
                except Error as e:
                    st.error(f"Erro operacional: {e.msg}")
        cursor.close()
        conexao.close()