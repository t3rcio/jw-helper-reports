-- Inicialização automática do banco 'relatorios'
-- Tabela principal exigida pela especificação + colunas complementares

CREATE TABLE IF NOT EXISTS relatorios (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    mes VARCHAR(30) NOT NULL,
    ano VARCHAR(4) NOT NULL,
    saiu_no_campo BOOLEAN NOT NULL DEFAULT FALSE,
    horas VARCHAR(10) NOT NULL DEFAULT '00:00',
    estudos INTEGER NOT NULL DEFAULT 0,
    modalidade VARCHAR(60) NOT NULL DEFAULT 'Publicador',
    observacoes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_relatorios_mes_ano ON relatorios (mes, ano);
CREATE INDEX IF NOT EXISTS idx_relatorios_nome ON relatorios (nome);
CREATE INDEX IF NOT EXISTS idx_relatorios_modalidade ON relatorios (modalidade);

CREATE TABLE IF NOT EXISTS admins (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    receive_reports BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS email_logs (
    id SERIAL PRIMARY KEY,
    mes VARCHAR(30) NOT NULL,
    ano VARCHAR(4) NOT NULL,
    recipients TEXT NOT NULL,
    status VARCHAR(30) NOT NULL,
    detail TEXT,
    trigger_type VARCHAR(30) NOT NULL DEFAULT 'manual',
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
