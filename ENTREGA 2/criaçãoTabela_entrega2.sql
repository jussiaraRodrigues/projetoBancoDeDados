DROP DATABASE IF EXISTS evento;
CREATE DATABASE evento;

USE evento;

CREATE TABLE IF NOT EXISTS `evento` (
`evento_id` INT NOT NULL AUTO_INCREMENT,
`titulo` VARCHAR(255) NOT NULL,
`data_inicio` DATETIME DEFAULT NULL,
`data_fim` DATETIME DEFAULT NULL,
`local` VARCHAR(255) NOT NULL,
`capacidade_max` INT,
PRIMARY KEY (`evento_id`)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela `participante`
--
CREATE TABLE IF NOT EXISTS `participante` (
`participante_id` INT NOT NULL AUTO_INCREMENT,
`nome` VARCHAR(255) NOT NULL,
`email` VARCHAR(45) DEFAULT NULL,
`cpf` VARCHAR(14) DEFAULT NULL,
`data_nascimento` DATE NOT NULL,
PRIMARY KEY (`participante_id`),
UNIQUE KEY `email`(`email`,`cpf`)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela `inscricao`
--
CREATE TABLE IF NOT EXISTS `inscricao` (
`inscricao_id` INT NOT NULL AUTO_INCREMENT,
`participante_id` INT NOT NULL,
`evento_id` INT NOT NULL,
`data_inscricao` DATETIME NOT NULL,
`status_pagamento` VARCHAR(45) DEFAULT NULL,
PRIMARY KEY (`inscricao_id`),
KEY `idx_fk_participante_id`(`participante_id`),
KEY `idx_fk_evento`(`evento_id`)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela `atividade`
--
CREATE TABLE IF NOT EXISTS `atividade` (
`atividade_id` INT NOT NULL AUTO_INCREMENT,
`evento_id` INT NOT NULL,
`titulo` VARCHAR(255) NOT NULL,
`tipo` VARCHAR(45) NOT NULL,
`data_hora` DATETIME NOT NULL,
`duracao` TIME NOT NULL,
`vaga_limite` INT DEFAULT NULL,
PRIMARY KEY (`atividade_id`),
KEY `idx_fx_evento_id`(`evento_id`)
);

-- --------------------------------------------------------
--
-- Estrutura da tabela `inscricao_atividade`
--
CREATE TABLE IF NOT EXISTS `inscricao_atividade` (
`inscricao_atividade_id` INT NOT NULL AUTO_INCREMENT,
`atividade_id` INT NOT NULL,
`inscricao_id` INT NOT NULL,
PRIMARY KEY (`inscricao_atividade_id`),
KEY `idx_fx_atividade_id`(`atividade_id`),
KEY `idx_fx_inscricao_id`(`inscricao_id`)
);

--
-- Restrições para as tabelas dumpadas
--

--
-- Restrições para a tabela `inscricao`
--
ALTER TABLE `inscricao`
	ADD CONSTRAINT `fk_inscricao_participante` FOREIGN KEY (`participante_id`) REFERENCES `participante` (`participante_id`) ON UPDATE CASCADE,
    ADD CONSTRAINT `fk_inscricao_evento` FOREIGN KEY (`evento_id`) REFERENCES `evento` (`evento_id`) ON UPDATE CASCADE;
    
--
-- Restrições para a tabela `atividade`
--
ALTER TABLE `atividade`
    ADD CONSTRAINT `fk_atividade_evento` FOREIGN KEY (`evento_id`) REFERENCES `evento` (`evento_id`) ON UPDATE CASCADE;

--
-- Restrições para a tabela `inscricao_atividade`
--
ALTER TABLE `inscricao_atividade`
    ADD CONSTRAINT `fk_inscricao_atividade_atividade` FOREIGN KEY (`atividade_id`) REFERENCES `atividade` (`atividade_id`) ON UPDATE CASCADE,
	ADD CONSTRAINT `fk_inscricao_atividade_inscricao` FOREIGN KEY (`inscricao_id`) REFERENCES `inscricao` (`inscricao_id`) ON UPDATE CASCADE;