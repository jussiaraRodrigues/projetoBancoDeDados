DROP DATABASE IF EXISTS evento;
CREATE DATABASE evento;

USE evento;

CREATE TABLE IF NOT EXISTS evento (
evento_id INT NOT NULL AUTO_INCREMENT,
titulo VARCHAR(255) NOT NULL,
data_inicio DATETIME DEFAULT NULL,
data_fim DATETIME DEFAULT NULL,
local VARCHAR(255) NOT NULL,
capacidade_max INT,
PRIMARY KEY (evento_id)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela participante
--
CREATE TABLE IF NOT EXISTS participante (
participante_id INT NOT NULL AUTO_INCREMENT,
nome VARCHAR(255) NOT NULL,
email VARCHAR(45) DEFAULT NULL,
cpf VARCHAR(14) DEFAULT NULL,
data_nascimento DATE NOT NULL,
PRIMARY KEY (participante_id),
UNIQUE KEY email ( email, cpf)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela inscricao
--
CREATE TABLE IF NOT EXISTS inscricao (
inscricao_id INT NOT NULL AUTO_INCREMENT,
participante_id INT NOT NULL,
evento_id INT NOT NULL,
data_inscricao DATETIME NOT NULL,
status_pagamento VARCHAR(45) DEFAULT NULL,
PRIMARY KEY (inscricao_id),
KEY idx_fk_participante_id (participante_id),
KEY idx_fk_evento (evento_id)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela atividade
--
CREATE TABLE IF NOT EXISTS atividade (
atividade_id INT NOT NULL AUTO_INCREMENT,
evento_id INT NOT NULL,
titulo VARCHAR(255) NOT NULL,
tipo VARCHAR(45) NOT NULL,
data_hora DATETIME NOT NULL,
duracao TIME NOT NULL,
vaga_limite INT DEFAULT NULL,
PRIMARY KEY (atividade_id),
KEY idx_fx_evento_id (evento_id)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela inscricao_atividade
--
CREATE TABLE IF NOT EXISTS inscricao_atividade (
inscricao_atividade_id INT NOT NULL AUTO_INCREMENT,
atividade_id INT NOT NULL,
inscricao_id INT NOT NULL,
PRIMARY KEY (inscricao_atividade_id),
KEY idx_fx_atividade_id (atividade_id),
KEY idx_fx_inscricao_id (inscricao_id)
);

--
-- Restrições para as tabelas dumpadas
--

--
-- Restrições para a tabela inscricao
--
ALTER TABLE inscricao
	ADD CONSTRAINT fk_inscricao_participante FOREIGN KEY (participante_id) REFERENCES participante (participante_id) ON UPDATE CASCADE,
    ADD CONSTRAINT fk_inscricao_evento FOREIGN KEY (evento_id) REFERENCES evento (evento_id) ON UPDATE CASCADE;
    
 -- --------------------------------------------------------   
--
-- Restrições para a tabela atividade
--
ALTER TABLE atividade
    ADD CONSTRAINT fk_atividade_evento FOREIGN KEY (evento_id) REFERENCES evento (evento_id) ON UPDATE CASCADE;
    
-- --------------------------------------------------------
--
-- Restrições para a tabela inscricao_atividade
--
ALTER TABLE inscricao_atividade
    ADD CONSTRAINT fk_inscricao_atividade_atividade FOREIGN KEY (atividade_id) REFERENCES atividade (atividade_id) ON UPDATE CASCADE,
	ADD CONSTRAINT fk_inscricao_atividade_inscricao FOREIGN KEY (inscricao_id) REFERENCES inscricao (inscricao_id) ON UPDATE CASCADE;
    
--
-- Implementação das regras de negócio
--

--
-- Views
--

--
-- Visualização da quantidade de vagas no evento
--
CREATE VIEW view_vagas_eventos AS
SELECT 
    e.evento_id,
    e.titulo AS nome_evento,
    e.capacidade_max,
    COUNT(i.inscricao_id) AS total_inscritos,
    (e.capacidade_max - COUNT(i.inscricao_id)) AS vagas_disponiveis
FROM evento e
LEFT JOIN inscricao i ON e.evento_id = i.evento_id AND (i.status_pagamento <> 'Cancelado' OR i.status_pagamento IS NULL)
GROUP BY e.evento_id, e.titulo, e.capacidade_max;

-- --------------------------------------------------------
--
-- Visualização das atividades do participante
--
CREATE VIEW view_atividades_participante AS
SELECT 
    p.participante_id,
    p.nome AS nome_participante,
    e.titulo AS nome_evento,
    i.status_pagamento,
    a.titulo AS nome_atividade,
    a.data_hora,
    a.duracao
FROM participante p
INNER JOIN inscricao i ON p.participante_id = i.participante_id
INNER JOIN evento e ON i.evento_id = e.evento_id
INNER JOIN inscricao_atividade ia ON i.inscricao_id = ia.inscricao_id
INNER JOIN atividade a ON ia.atividade_id = a.atividade_id;

-- --------------------------------------------------------
--
-- Function
--

--
-- Função da quantidade de vagas restantes em uma atividade
--

DELIMITER $$

CREATE FUNCTION fn_vagas_atividade(p_atividade_id INT)
RETURNS INT
DETERMINISTIC
BEGIN
    DECLARE v_limite INT;
    DECLARE v_ocupadas INT;
    DECLARE v_restantes INT;

    SELECT vaga_limite INTO v_limite 
    FROM atividade 
    WHERE atividade_id = p_atividade_id;

    SELECT COUNT(*) INTO v_ocupadas 
    FROM inscricao_atividade 
    WHERE atividade_id = p_atividade_id;

    SET v_restantes = v_limite - v_ocupadas;

    RETURN v_restantes;
END$$

DELIMITER ;

-- --------------------------------------------------------
--
-- Procedures
--

--
-- Procedure para fazer inscrição sem ultrapassar as vagas do evento
--
DELIMITER $$

CREATE PROCEDURE sp_inscricao(
    IN p_participante_id INT, 
    IN p_evento_id INT
)
BEGIN
    DECLARE quantidade_atual INT;
    DECLARE limite_maximo INT;

    SELECT COUNT(*) INTO quantidade_atual 
    FROM inscricao 
    WHERE evento_id = p_evento_id;

    SELECT capacidade_max INTO limite_maximo 
    FROM evento 
    WHERE evento_id = p_evento_id;

    IF quantidade_atual < limite_maximo THEN
        INSERT INTO inscricao (participante_id, evento_id, data_inscricao, status_pagamento)
        VALUES (p_participante_id, p_evento_id, NOW(), 'Pendente');
    END IF;
END$$

DELIMITER ;

-- --------------------------------------------------------
--
-- Procedure para fazer inscrição sem ultrapassar as vagas da atividade
--
DELIMITER $$

CREATE PROCEDURE sp_inscricao_atividade(
    IN p_inscricao_id INT, 
    IN p_atividade_id INT
)
BEGIN
    DECLARE quantidade_atual INT;
    DECLARE limite_maximo INT;

    SELECT COUNT(*) INTO quantidade_atual 
    FROM inscricao_atividade
    WHERE atividade_id = p_atividade_id;

    SELECT vaga_limite INTO limite_maximo 
    FROM atividade 
    WHERE atividade_id = p_atividade_id;

    IF quantidade_atual < limite_maximo THEN
        INSERT INTO inscricao_atividade (inscricao_id, atividade_id)
        VALUES (p_inscricao_id, p_atividade_id, NOW(), 'Pendente');
    END IF;
END$$

DELIMITER ;