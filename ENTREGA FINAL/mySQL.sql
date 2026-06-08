DROP DATABASE IF EXISTS evento;
CREATE DATABASE evento;
USE evento;

-- --------------------------------------------------------
-- Tabela: evento
-- 
CREATE TABLE evento (
    evento_id INT NOT NULL AUTO_INCREMENT,
    titulo VARCHAR(255) NOT NULL,
    data_inicio DATETIME NOT NULL,
    data_fim DATETIME NOT NULL,
    local VARCHAR(255) NOT NULL,
    capacidade_max INT NOT NULL,
    status_evento VARCHAR(20) NOT NULL DEFAULT 'Aberto',
    PRIMARY KEY (evento_id)
);

-- --------------------------------------------------------
-- Tabela: participante
-- 
CREATE TABLE participante (
    participante_id INT NOT NULL AUTO_INCREMENT,
    nome VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    cpf VARCHAR(11) NOT NULL,
    data_nascimento DATE NOT NULL,
    PRIMARY KEY (participante_id),
    CONSTRAINT unq_email UNIQUE (email),
    CONSTRAINT unq_cpf UNIQUE (cpf)
);

-- --------------------------------------------------------
-- Tabela: inscricao
-- 
CREATE TABLE inscricao(
    inscricao_id INT NOT NULL AUTO_INCREMENT,
    participante_id INT NOT NULL,
    evento_id INT NOT NULL,
    data_inscricao DATETIME NOT NULL,
    status_pagamento VARCHAR(45) NOT NULL DEFAULT 'Confirmado',
    PRIMARY KEY (inscricao_id),
    CONSTRAINT unq_participante_evento UNIQUE (participante_id, evento_id)
);

-- --------------------------------------------------------
-- Tabela: atividade
-- 
CREATE TABLE atividade (
    atividade_id INT NOT NULL AUTO_INCREMENT,
    evento_id INT NOT NULL,
    titulo VARCHAR(255) NOT NULL,
    tipo VARCHAR(45) NOT NULL,
    data_hora DATETIME NOT NULL,
    duracao TIME NOT NULL,
    vaga_limite INT NOT NULL,
    PRIMARY KEY (atividade_id)
);

-- --------------------------------------------------------
-- Tabela: inscricao_atividade
-- 
CREATE TABLE inscricao_atividade (
    inscricao_atividade_id INT NOT NULL AUTO_INCREMENT,
    atividade_id INT NOT NULL,
    inscricao_id INT NOT NULL,
    PRIMARY KEY (inscricao_atividade_id),
    CONSTRAINT unq_inscricao_atividade UNIQUE (atividade_id, inscricao_id)
);

-- --------------------------------------------------------
-- Restrições de Chaves Estrangeiras
-- 
ALTER TABLE inscricao
    ADD CONSTRAINT fk_inscricao_participante FOREIGN KEY (participante_id) REFERENCES participante (participante_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    ADD CONSTRAINT fk_inscricao_evento FOREIGN KEY (evento_id) REFERENCES evento (evento_id) ON UPDATE CASCADE ON DELETE RESTRICT;
    
ALTER TABLE atividade
    ADD CONSTRAINT fk_atividade_evento FOREIGN KEY (evento_id) REFERENCES evento (evento_id) ON UPDATE CASCADE ON DELETE RESTRICT;
    
ALTER TABLE inscricao_atividade
    ADD CONSTRAINT fk_ins_at_atividade FOREIGN KEY (atividade_id) REFERENCES atividade (atividade_id) ON UPDATE CASCADE ON DELETE CASCADE,
    ADD CONSTRAINT fk_ins_at_inscricao FOREIGN KEY (inscricao_id) REFERENCES inscricao (inscricao_id) ON UPDATE CASCADE ON DELETE CASCADE;

-- --------------------------------------------------------
-- REGRAS DE NEGOCIO
-- --------------------------------------------------------

-- --------------------------------------------------------
-- Views
-- 
-- Ocupação e vagas restantes nos eventos
CREATE VIEW view_vagas_eventos AS
SELECT 
    e.evento_id,
    e.titulo AS nome_evento,
    e.status_evento AS status_evento,
    e.capacidade_max,
    COUNT(i.inscricao_id) AS total_inscritos,
    CASE 
        WHEN e.status_evento = 'Cancelado' THEN 0
        ELSE (e.capacidade_max - COUNT(i.inscricao_id))
    END AS vagas_disponiveis
FROM evento e
LEFT JOIN inscricao i ON e.evento_id = i.evento_id AND i.status_pagamento <> 'Cancelado'
GROUP BY e.evento_id, e.titulo, e.status_evento, e.capacidade_max;

-- Agenda completa dos participantes
CREATE VIEW view_atividades_participante AS
SELECT 
    p.participante_id,
    p.nome AS nome_participante,
    e.titulo AS nome_evento,
    i.status_pagamento,
    a.titulo AS nome_atividade,
    a.data_hora AS horario_atividade
FROM participante p
INNER JOIN inscricao i ON p.participante_id = i.participante_id
INNER JOIN evento e ON i.evento_id = e.evento_id
INNER JOIN inscricao_atividade ia ON i.inscricao_id = ia.inscricao_id
INNER JOIN atividade a ON ia.atividade_id = a.atividade_id;

-- --------------------------------------------------------
-- Functions
-- 
DELIMITER $$

-- Vagas restantes no Evento
CREATE FUNCTION fn_vagas_evento(p_evento_id INT)
RETURNS INT
DETERMINISTIC
BEGIN
    DECLARE v_capacidade INT;
    DECLARE v_ocupadas INT;
    
    SELECT capacidade_max INTO v_capacidade FROM evento WHERE evento_id = p_evento_id;
    SELECT COUNT(*) INTO v_ocupadas FROM inscricao WHERE evento_id = p_evento_id AND status_pagamento <> 'Cancelado';
    
    RETURN (v_capacidade - v_ocupadas);
END$$

-- Vagas restantes nas Atividades
CREATE FUNCTION fn_vagas_atividade(p_atividade_id INT)
RETURNS INT
DETERMINISTIC
BEGIN
    DECLARE v_limite INT;
    DECLARE v_ocupadas INT;
    
    SELECT vaga_limite INTO v_limite FROM atividade WHERE atividade_id = p_atividade_id;
    SELECT COUNT(*) INTO v_ocupadas FROM inscricao_atividade WHERE atividade_id = p_atividade_id;
    
    RETURN (v_limite - v_ocupadas);
END$$

-- --------------------------------------------------------
-- Triggers
-- 
-- Garante que a atividade acontece dentro do período do evento
CREATE TRIGGER trg_validar_datas_atividade
BEFORE INSERT ON atividade
FOR EACH ROW
BEGIN
    DECLARE v_inicio DATETIME;
    DECLARE v_fim DATETIME;
    DECLARE v_status VARCHAR(20);
    
    SELECT data_inicio, data_fim, status_evento INTO v_inicio, v_fim, v_status 
    FROM evento WHERE evento_id = NEW.evento_id;
    
    IF v_status = 'Cancelado' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: Nao e permitido criar atividades em eventos cancelados.';
    END IF;
    
    IF NEW.data_hora < v_inicio OR NEW.data_hora > v_fim THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: A data da atividade esta fora do periodo do evento.';
    END IF;
END$$

-- Impede inscrever-se em atividade de um evento diferente do qual se inscreveu
CREATE TRIGGER trg_validar_evento_atividade
BEFORE INSERT ON inscricao_atividade
FOR EACH ROW
BEGIN
    DECLARE v_evento_inscricao INT;
    DECLARE v_evento_atividade INT;
    
    SELECT evento_id INTO v_evento_inscricao FROM inscricao WHERE inscricao_id = NEW.inscricao_id;
    SELECT evento_id INTO v_evento_atividade FROM atividade WHERE atividade_id = NEW.atividade_id;
    
    IF v_evento_inscricao <> v_evento_atividade THEN
        SIGNAL SQLSTATE '45000' 
        SET MESSAGE_TEXT = 'Regra de Negocio: Esta atividade pertence a outro evento.';
    END IF;
END$$

-- --------------------------------------------------------
-- Procedures
-- 
-- Inscrição em evento com validação das vagas
CREATE PROCEDURE sp_inscrever_evento(IN p_participante_id INT, IN p_evento_id INT)
BEGIN
    DECLARE v_vagas_restantes INT;
    DECLARE v_status_evento VARCHAR(20);
    
    START TRANSACTION;
    
    SELECT status_evento INTO v_status_evento FROM evento WHERE evento_id = p_evento_id;
    
    IF v_status_evento <> 'Aberto' THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: Inscricoes bloqueadas. O evento nao esta com status Aberto!';
    ELSE
        SET v_vagas_restantes = fn_vagas_evento(p_evento_id);
        IF v_vagas_restantes <= 0 THEN
            ROLLBACK;
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: Inscricao recusada. Evento Lotado!';
        ELSE
            INSERT INTO inscricao (participante_id, evento_id, data_inscricao, status_pagamento)
            VALUES (p_participante_id, p_evento_id, NOW(), 'Confirmado');
            COMMIT;
        END IF;
    END IF;
END$$

-- Criar nova atividade vinculada em um evento
CREATE PROCEDURE sp_criar_atividade(
    IN p_evento_id INT,
    IN p_titulo VARCHAR(255),
    IN p_tipo VARCHAR(45),
    IN p_data_hora DATETIME,
    IN p_duracao TIME,
    IN p_vaga_limite INT
)
BEGIN
    START TRANSACTION;
    
    IF p_vaga_limite <= 0 THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: O limite de vagas da atividade deve ser maior que zero.';
    ELSE
        INSERT INTO atividade (evento_id, titulo, tipo, data_hora, duracao, vaga_limite)
        VALUES (p_evento_id, p_titulo, p_tipo, p_data_hora, p_duracao, p_vaga_limite);
        COMMIT;
    END IF;
END$$

-- Inscrição em atividade com validação de status e vagas
CREATE PROCEDURE sp_inscrever_atividade(IN p_inscricao_id INT, IN p_atividade_id INT)
BEGIN
    DECLARE v_vagas_restantes INT;
    DECLARE v_status_inscricao VARCHAR(45);
    DECLARE v_status_evento VARCHAR(20);
    
    START TRANSACTION;
    
    SELECT status_pagamento INTO v_status_inscricao FROM inscricao WHERE inscricao_id = p_inscricao_id;
    
    SELECT e.status_evento INTO v_status_evento 
    FROM atividade a INNER JOIN evento e ON a.evento_id = e.evento_id
    WHERE a.atividade_id = p_atividade_id;
    
    IF v_status_inscricao = 'Cancelado' THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: A inscricao base do participante esta cancelada.';
    ELSEIF v_status_evento <> 'Aberto' THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: O evento ja foi fechado, concluido ou cancelado.';
    ELSE
        SET v_vagas_restantes = fn_vagas_atividade(p_atividade_id);
        IF v_vagas_restantes <= 0 THEN
            ROLLBACK;
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: Esta atividade ja atingiu o limite de vagas!';
        ELSE
            INSERT INTO inscricao_atividade (inscricao_id, atividade_id) VALUES (p_inscricao_id, p_atividade_id);
            COMMIT;
        END IF;
    END IF;
END$$

-- Cancelamento de inscrição e limpeza nas atividades relacionadas
CREATE PROCEDURE sp_cancelar_inscricao(
    IN p_inscricao_id INT
)
BEGIN
    START TRANSACTION;
    
    UPDATE inscricao 
    SET status_pagamento = 'Cancelado' 
    WHERE inscricao_id = p_inscricao_id;
    
    DELETE FROM inscricao_atividade 
    WHERE inscricao_id = p_inscricao_id;
    
    COMMIT;
END$$

-- Cancelar inscricao em uma atividade especifica
CREATE PROCEDURE sp_cancelar_inscricao_atividade(
    IN p_inscricao_id INT,
    IN p_atividade_id INT
)
BEGIN
    START TRANSACTION;
    
    DELETE FROM inscricao_atividade 
    WHERE inscricao_id = p_inscricao_id AND atividade_id = p_atividade_id;
    
    COMMIT;
END$$

-- Cadastrar novo evento
CREATE PROCEDURE sp_criar_evento(
    IN p_titulo VARCHAR(255),
    IN p_data_inicio DATETIME,
    IN p_data_fim DATETIME,
    IN p_local VARCHAR(255),
    IN p_capacidade INT
)
BEGIN
    START TRANSACTION;
    
    IF p_data_fim <= p_data_inicio THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: A data de termino nao pode ser anterior ou igual a data de inicio.';
    ELSEIF p_capacidade <= 0 THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: A capacidade do evento deve ser maior que zero.';
    ELSE
        INSERT INTO evento (titulo, data_inicio, data_fim, local, capacidade_max, status_evento) 
        VALUES (p_titulo, p_data_inicio, p_data_fim, p_local, p_capacidade, 'Aberto');
        COMMIT;
    END IF;
END$$

-- Modificar o status do evento
CREATE PROCEDURE sp_alterar_status_evento(IN p_evento_id INT, IN p_novo_status VARCHAR(20))
BEGIN
    START TRANSACTION;
    
    UPDATE evento SET status_evento = p_novo_status WHERE evento_id = p_evento_id;
    
    IF p_novo_status = 'Cancelado' THEN
        UPDATE inscricao SET status_pagamento = 'Cancelado' WHERE evento_id = p_evento_id;
        DELETE FROM inscricao_atividade WHERE inscricao_id IN (SELECT inscricao_id FROM inscricao WHERE evento_id = p_evento_id);
    END IF;
    
    COMMIT;
END$$

DELIMITER ;