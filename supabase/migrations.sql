-- =============================================
-- SaaS Professores — Migrations Supabase
-- Execute no SQL Editor do Supabase
-- =============================================

-- Extensão para UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── Tabela de Usuários/Professores ────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone TEXT UNIQUE NOT NULL,             -- ex: 5511999999999
    name TEXT,
    plan TEXT NOT NULL DEFAULT 'free'       -- free | essencial | pro | escola
        CHECK (plan IN ('free', 'essencial', 'pro', 'escola')),
    slides_used_month INTEGER NOT NULL DEFAULT 0,
    month_reference TEXT,                   -- ex: '2025-01' para controle mensal
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ── Tabela de Conversas (estado da máquina de estados) ────────────────
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'idle',
    context JSONB DEFAULT '{}',
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id)                         -- 1 conversa ativa por professor
);

-- ── Tabela de Histórico de Slides ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS slide_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    level TEXT NOT NULL,
    slides_count INTEGER DEFAULT 0,
    colors TEXT,
    template_style TEXT DEFAULT 'profissional',
    user_template_url TEXT,
    pptx_url TEXT,
    pdf_url TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'done', 'error')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ── Tabela de Templates do Usuário ────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_url TEXT NOT NULL,
    thumbnail_url TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ── Índices ───────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_users_phone ON users(phone);
CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_slide_requests_user ON slide_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_slide_requests_status ON slide_requests(status);

-- ── Função: incrementar slides usados no mês ──────────────────────────
CREATE OR REPLACE FUNCTION increment_slides_used(p_user_id UUID)
RETURNS VOID AS $$
DECLARE
    current_month TEXT := TO_CHAR(NOW(), 'YYYY-MM');
BEGIN
    -- Reseta o contador se for um novo mês
    UPDATE users
    SET
        slides_used_month = CASE
            WHEN month_reference != current_month THEN 1
            ELSE slides_used_month + 1
        END,
        month_reference = current_month,
        updated_at = NOW()
    WHERE id = p_user_id;
END;
$$ LANGUAGE plpgsql;

-- ── Trigger: atualiza updated_at automaticamente ──────────────────────
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trigger_conversations_updated_at
    BEFORE UPDATE ON conversations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ── Row Level Security (RLS) ──────────────────────────────────────────
-- Usamos a service_role key no backend, então desabilitamos RLS por ora.
-- Em produção com autenticação de usuários, habilite e configure as policies.
ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE conversations DISABLE ROW LEVEL SECURITY;
ALTER TABLE slide_requests DISABLE ROW LEVEL SECURITY;
ALTER TABLE user_templates DISABLE ROW LEVEL SECURITY;
