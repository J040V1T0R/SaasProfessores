import { useState } from "react";

const phases = [
  {
    id: "infra",
    phase: "Fase 0",
    title: "Infraestrutura Base",
    timeline: "Dias 1–3",
    color: "#6366f1",
    description: "Levantar o ambiente onde tudo vai rodar. Sem isso, nada funciona.",
    tasks: [
      {
        title: "VPS + Docker Setup",
        tool: "Claude Code",
        details: "Provisionar VPS (Hetzner ou Contabo, ~€7/mês). Instalar Docker + Docker Compose. Configurar domínio e SSL com Caddy/Traefik.",
        command: "Claude Code: 'Configure um servidor Ubuntu 24 com Docker Compose, Caddy como reverse proxy com SSL automático, e crie a estrutura de diretórios para o projeto'"
      },
      {
        title: "n8n Self-hosted",
        tool: "Claude Code + Docker",
        details: "Deploy do n8n via Docker Compose com PostgreSQL como backend (não SQLite). Configurar webhook URL pública para receber mensagens do WhatsApp.",
        command: "Claude Code: 'Crie um docker-compose.yml com n8n + PostgreSQL, configure variáveis de ambiente, exposição via Caddy na rota /n8n'"
      },
      {
        title: "Banco de dados (Supabase ou PostgreSQL)",
        tool: "Claude Code",
        details: "Schema inicial: tabela de usuários (telefone, plano, créditos, data_criação), tabela de gerações (tipo, input, output, custo_ia, timestamp), tabela de assinaturas (status, stripe_id, próx_cobrança).",
        command: "Claude Code: 'Crie as migrations SQL para o schema do SaaS de professor com as tabelas users, generations, subscriptions'"
      },
      {
        title: "Storage (S3-compatible)",
        tool: "Claude Code",
        details: "Configurar MinIO self-hosted ou Cloudflare R2 (free tier generoso) para armazenar PPTXs e PDFs gerados. Os arquivos precisam de URL pública temporária para enviar via WhatsApp.",
        command: "Claude Code: 'Configure Cloudflare R2 bucket com presigned URLs para servir arquivos temporários'"
      }
    ]
  },
  {
    id: "whatsapp",
    phase: "Fase 1",
    title: "WhatsApp Business API",
    timeline: "Dias 3–7",
    color: "#22c55e",
    description: "Conectar o WhatsApp ao n8n. Essa é a espinha dorsal do produto.",
    tasks: [
      {
        title: "Meta Business Account + WhatsApp API",
        tool: "Manual (Meta Business Suite)",
        details: "Criar conta no Meta Business Suite. Solicitar acesso à WhatsApp Business API (Cloud API). Criar app no Meta Developers. Configurar número de telefone de negócio. Gerar token permanente.",
        command: "Acesse: business.facebook.com → Criar conta → developers.facebook.com → Criar app → Adicionar WhatsApp product"
      },
      {
        title: "Webhook no n8n",
        tool: "n8n",
        details: "Criar workflow no n8n: Webhook trigger → recebe mensagens do WhatsApp. Configurar verify token no Meta. O webhook recebe JSON com: número do remetente, tipo de mensagem (texto/áudio/imagem), conteúdo. Esse é o 'ouvido' do sistema.",
        command: "n8n: Webhook node → URL = https://seudominio.com/webhook/whatsapp → Configure no Meta como callback URL"
      },
      {
        title: "Node de resposta WhatsApp",
        tool: "n8n",
        details: "Configurar WhatsApp Business Cloud node no n8n para enviar mensagens de volta. Testar: receber 'oi' → responder 'Olá professor! Mande o tema da aula que eu crio os slides pra você'. Mensagens de serviço (resposta ao professor) são GRATUITAS na janela de 24h.",
        command: "n8n: WhatsApp Business Cloud node → Send Message → usar phone_number_id e token configurados"
      },
      {
        title: "Fluxo de conversa (state machine)",
        tool: "Claude Code + n8n",
        details: "Implementar máquina de estados no n8n: NOVO_USUARIO → ONBOARDING → AGUARDANDO_PEDIDO → PROCESSANDO → ENTREGA. Guardar estado no banco. Cada mensagem recebida consulta o estado atual do usuário e redireciona para o sub-workflow correto.",
        command: "Claude Code: 'Crie um módulo de state machine em Node.js que gerencia o estado da conversa do usuário, integrado com PostgreSQL'"
      }
    ]
  },
  {
    id: "core",
    phase: "Fase 2",
    title: "Motor de Geração de Slides",
    timeline: "Dias 7–14",
    color: "#f59e0b",
    description: "O cérebro do produto. Onde o professor manda o tema e recebe o PPTX.",
    tasks: [
      {
        title: "Pipeline de geração com LLM",
        tool: "Claude Code + API Anthropic/OpenAI",
        details: "Criar o pipeline: 1) Professor manda 'Fotossíntese, 7º ano, 10 slides'. 2) LLM gera JSON estruturado com: título de cada slide, conteúdo, notas do professor, tipo de layout. 3) System prompt calibrado com BNCC, nível de linguagem por série, pedagogia. Usar GPT-4o-mini ($0.15/1M input) ou Claude Haiku para custo baixo.",
        command: "Claude Code: 'Crie o system prompt pedagógico e o pipeline que recebe tema+série+nº slides e retorna JSON estruturado com conteúdo de cada slide'"
      },
      {
        title: "Geração de PPTX com PptxGenJS",
        tool: "Claude Code",
        details: "Converter o JSON do LLM em PPTX real usando PptxGenJS (Node.js). Aplicar templates visuais bonitos com paletas de cores por disciplina (verde para bio, azul para geo, etc). Cada slide com layout variado: título, conteúdo com ícones, grid de conceitos, timeline, comparação. NUNCA slides genéricos de bullets.",
        command: "Claude Code: 'Crie o módulo pptx-generator.js que recebe o JSON estruturado e gera um PPTX profissional usando PptxGenJS com layouts variados e paleta por disciplina'"
      },
      {
        title: "Opção Canva (premium)",
        tool: "Canva MCP API",
        details: "Para slides premium: usar a API do Canva para criar designs a partir de templates profissionais. O Canva MCP permite criar, autofill e exportar designs. Fluxo: LLM gera conteúdo → Canva API cria apresentação a partir de template → exporta como PDF/PPTX → envia ao professor. Isso pode ser o diferencial do plano pago.",
        command: "Canva MCP: create-design → autofill com conteúdo do LLM → export-design como PPTX"
      },
      {
        title: "Opção Gamma (alternativa)",
        tool: "Gamma MCP API",
        details: "Gamma gera apresentações completas com IA e design moderno. Fluxo: mandar o conteúdo estruturado pro Gamma via MCP → Gamma gera apresentação → exportar. Pode ser mais rápido que PptxGenJS para MVP, mas cria dependência de serviço externo.",
        command: "Gamma MCP: generate → passa tema + conteúdo → recebe apresentação completa"
      },
      {
        title: "Banco de dados BNCC",
        tool: "Claude Code",
        details: "Criar dataset estruturado com habilidades da BNCC por disciplina e ano/série. Quando o professor pede 'Fotossíntese, 7º ano', o sistema mapeia automaticamente para EF07CI04 (habilidade BNCC) e inclui no plano de aula. Isso é o MOAT do produto — concorrentes genéricos não têm isso.",
        command: "Claude Code: 'Crie o scraper/parser da BNCC e estruture em JSON/SQL por disciplina, ano, habilidade, descrição'"
      },
      {
        title: "Upload + Link de download",
        tool: "Claude Code",
        details: "Após gerar o PPTX: salvar no R2/MinIO → gerar presigned URL (expira em 24h) → enviar via WhatsApp como mensagem com link + preview dos 2 primeiros slides como imagem. O professor clica e baixa.",
        command: "Claude Code: 'Crie o módulo de upload para R2 com geração de presigned URL e conversão do PPTX em thumbnails dos slides'"
      }
    ]
  },
  {
    id: "expand",
    phase: "Fase 3",
    title: "Features Adicionais",
    timeline: "Dias 14–21",
    color: "#ec4899",
    description: "Expandir para provas, planos de aula e correção. Cada feature é um upsell.",
    tasks: [
      {
        title: "Gerador de provas/exercícios",
        tool: "Claude Code + LLM",
        details: "Professor manda: 'prova de 10 questões sobre fotossíntese, 7º ano, 5 objetivas e 5 discursivas'. LLM gera questões + gabarito. Output: PDF formatado com cabeçalho da escola (se configurado). Segundo PDF com gabarito e explicações.",
        command: "Claude Code: 'Crie o pipeline de geração de provas com LLM, gerando PDF via ReportLab com questões + gabarito separado'"
      },
      {
        title: "Gerador de planos de aula",
        tool: "Claude Code + LLM",
        details: "Professor manda: 'plano de aula, fotossíntese, 7º ano, 2 aulas de 50min'. LLM gera plano completo alinhado à BNCC: objetivos, competências, metodologia, atividades, avaliação, recursos. Output: PDF ou DOCX.",
        command: "Claude Code: 'Crie o template de plano de aula e o pipeline que gera o documento formatado com todos os campos pedagógicos'"
      },
      {
        title: "Correção de provas por foto",
        tool: "Claude Code + Vision API",
        details: "Professor tira foto das provas respondidas → manda no WhatsApp → Vision API lê as respostas → compara com gabarito → retorna correção com nota e feedback. Feature premium de alto valor percebido.",
        command: "Claude Code: 'Crie o pipeline de correção: receber imagem via WhatsApp → OCR com Vision API → comparar com gabarito no banco → gerar relatório'"
      }
    ]
  },
  {
    id: "monetize",
    phase: "Fase 4",
    title: "Monetização",
    timeline: "Dias 21–30",
    color: "#14b8a6",
    description: "Cobrar. Sem receita, não é negócio — é projeto.",
    tasks: [
      {
        title: "Sistema de créditos/planos",
        tool: "Claude Code + n8n",
        details: "Freemium: 5 gerações grátis/mês (slides, provas ou planos). Plano Pro: R$29,90/mês = ilimitado. Plano Escola: R$19,90/professor/mês (mínimo 10). Controlar créditos no banco: cada geração debita 1 crédito. Quando zera → mensagem: 'Seus créditos acabaram! Assine o Pro por R$29,90/mês'.",
        command: "Claude Code: 'Crie o módulo de controle de créditos com lógica de planos, debitar crédito por geração, e mensagens de upsell quando créditos zeram'"
      },
      {
        title: "Pagamento via Asaas ou Stripe",
        tool: "Claude Code + n8n",
        details: "Integrar Asaas (brasileiro, suporta Pix + cartão + boleto) ou Stripe. Fluxo: professor diz 'quero assinar' → bot envia link de pagamento Pix → webhook de confirmação → ativa plano no banco → 'Pronto! Agora é ilimitado'. n8n gerencia os webhooks de pagamento.",
        command: "Claude Code: 'Integre Asaas API no n8n: criar assinatura, gerar link de pagamento Pix, webhook de confirmação, ativar plano no banco'"
      },
      {
        title: "Trial automático",
        tool: "n8n",
        details: "Primeiro contato: 'Bem-vindo! Você tem 5 materiais grátis pra experimentar. Me mande o tema da sua aula!' Após usar 5: 'Gostou? Assine o Pro por menos de R$1/dia e tenha materiais ilimitados!' Sequência de 3 mensagens de nutrição espaçadas em 3, 7 e 14 dias para quem não converteu.",
        command: "n8n: Workflow de nutrição com delay nodes → enviar mensagens de follow-up → parar se converteu"
      }
    ]
  },
  {
    id: "growth",
    phase: "Fase 5",
    title: "Crescimento",
    timeline: "Mês 2–3",
    color: "#8b5cf6",
    description: "Escalar via viralidade orgânica em grupos de professores.",
    tasks: [
      {
        title: "Programa de indicação",
        tool: "Claude Code + n8n",
        details: "Professor indica colega → ambos ganham 5 créditos extras. Fluxo: 'Indique um colega! Mande o número dele que eu envio um convite e vocês dois ganham 5 materiais grátis.' Rastrear indicações no banco.",
        command: "Claude Code: 'Crie o sistema de referral: gerar código único por professor, rastrear indicações, creditar bônus para indicador e indicado'"
      },
      {
        title: "Bot em grupos de Facebook/WhatsApp",
        tool: "Manual + conteúdo",
        details: "Criar conteúdo educacional (dicas de aula, templates) e postar em grupos de professores no Facebook. Não vender diretamente — mostrar o resultado ('Fiz esse slide em 30 segundos, quer experimentar?'). Link direto pro WhatsApp do bot.",
        command: "Estratégia manual: postar 3-5x por semana em grupos de professores mostrando resultados reais do produto"
      },
      {
        title: "Landing page mínima",
        tool: "Claude Code",
        details: "Uma página simples com: o que faz, como funciona (3 passos), depoimentos, preço, botão 'Começar agora no WhatsApp' (link wa.me/seuNumero). Hospedar no mesmo VPS com Caddy.",
        command: "Claude Code: 'Crie uma landing page responsiva em HTML/Tailwind com CTA direto para o WhatsApp do bot'"
      },
      {
        title: "Analytics e dashboard",
        tool: "Claude Code + n8n",
        details: "Dashboard simples para VOCÊ (não pro cliente): total de usuários, gerações por dia, taxa de conversão free→pago, MRR, churn. Pode ser um Notion database alimentado via n8n, ou um mini dashboard em React.",
        command: "Claude Code: 'Crie um dashboard admin com métricas do SaaS: usuários, gerações, MRR, churn, alimentado via API do banco'"
      }
    ]
  }
];

const techStack = [
  { name: "n8n (self-hosted)", role: "Orquestrador central de todos os workflows", category: "Core" },
  { name: "WhatsApp Cloud API", role: "Canal de comunicação com professores", category: "Core" },
  { name: "Claude Code", role: "Dev principal — escreve todo o código", category: "Core" },
  { name: "Claude API / GPT-4o-mini", role: "Geração de conteúdo pedagógico", category: "IA" },
  { name: "Canva MCP", role: "Slides premium com templates profissionais", category: "IA" },
  { name: "Gamma MCP", role: "Alternativa para geração rápida de apresentações", category: "IA" },
  { name: "PptxGenJS", role: "Geração de PPTX programática (fallback/free tier)", category: "IA" },
  { name: "ReportLab / WeasyPrint", role: "Geração de PDFs (provas, planos)", category: "IA" },
  { name: "PostgreSQL", role: "Banco de dados principal", category: "Infra" },
  { name: "Cloudflare R2", role: "Storage de arquivos (PPTXs, PDFs)", category: "Infra" },
  { name: "Docker + Caddy", role: "Containerização + reverse proxy + SSL", category: "Infra" },
  { name: "Asaas", role: "Pagamentos (Pix, cartão, boleto)", category: "Negócio" },
  { name: "Hetzner VPS", role: "Servidor (~€7/mês)", category: "Infra" },
];

const categoryColors = { Core: "#22c55e", IA: "#f59e0b", Infra: "#6366f1", "Negócio": "#ec4899" };

export default function App() {
  const [expandedPhase, setExpandedPhase] = useState("whatsapp");

  return (
    <div style={{
      fontFamily: "'DM Sans', sans-serif",
      background: "linear-gradient(160deg, #0a0a14 0%, #111122 50%, #0a0a14 100%)",
      color: "#e2e8f0",
      minHeight: "100vh",
      padding: "28px 20px"
    }}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />

      <div style={{ maxWidth: 880, margin: "0 auto" }}>
        {/* Header */}
        <div style={{ marginBottom: 28 }}>
          <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: 4, color: "#22c55e", textTransform: "uppercase", marginBottom: 8 }}>
            Plano de Execução Completo
          </div>
          <h1 style={{ fontSize: 24, fontWeight: 800, margin: 0, color: "#f1f5f9" }}>
            SaaS Professor via WhatsApp
          </h1>
          <p style={{ fontSize: 13, color: "#64748b", marginTop: 6, lineHeight: 1.5 }}>
            Do zero ao produto cobrando em 30 dias. Claude Code + n8n + WhatsApp API.
          </p>
        </div>

        {/* Tech Stack */}
        <div style={{
          background: "rgba(255,255,255,0.02)", border: "1.5px solid rgba(255,255,255,0.06)",
          borderRadius: 14, padding: 20, marginBottom: 24
        }}>
          <div style={{ fontSize: 12, fontWeight: 700, color: "#94a3b8", letterSpacing: 1, textTransform: "uppercase", marginBottom: 14 }}>
            Stack Tecnológico
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {techStack.map((t, i) => (
              <div key={i} style={{
                padding: "8px 14px", borderRadius: 8,
                background: `${categoryColors[t.category]}08`,
                border: `1px solid ${categoryColors[t.category]}20`,
                flex: "1 1 calc(50% - 4px)", minWidth: 200
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 2 }}>
                  <span style={{ fontSize: 13, fontWeight: 700, color: "#e2e8f0" }}>{t.name}</span>
                  <span style={{
                    fontSize: 9, fontWeight: 700, padding: "2px 8px", borderRadius: 10,
                    background: `${categoryColors[t.category]}15`, color: categoryColors[t.category],
                    textTransform: "uppercase", letterSpacing: 1
                  }}>{t.category}</span>
                </div>
                <div style={{ fontSize: 11, color: "#64748b" }}>{t.role}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Architecture */}
        <div style={{
          background: "rgba(34,197,94,0.04)", border: "1.5px solid rgba(34,197,94,0.12)",
          borderRadius: 14, padding: 20, marginBottom: 24
        }}>
          <div style={{ fontSize: 12, fontWeight: 700, color: "#22c55e", letterSpacing: 1, textTransform: "uppercase", marginBottom: 12 }}>
            Fluxo de Dados Principal
          </div>
          <div style={{
            fontFamily: "'JetBrains Mono', monospace", fontSize: 12, color: "#94a3b8",
            lineHeight: 2.2, padding: "8px 12px", background: "rgba(0,0,0,0.3)", borderRadius: 10
          }}>
            <span style={{ color: "#22c55e" }}>Professor</span> manda msg no WhatsApp<br/>
            → <span style={{ color: "#6366f1" }}>Meta API</span> envia webhook para <span style={{ color: "#f59e0b" }}>n8n</span><br/>
            → n8n identifica estado do usuário no <span style={{ color: "#6366f1" }}>PostgreSQL</span><br/>
            → n8n chama <span style={{ color: "#f59e0b" }}>Claude/GPT</span> com prompt pedagógico + BNCC<br/>
            → LLM retorna JSON estruturado dos slides<br/>
            → n8n chama <span style={{ color: "#f59e0b" }}>PptxGenJS</span> ou <span style={{ color: "#ec4899" }}>Canva MCP</span> para gerar PPTX<br/>
            → PPTX salvo no <span style={{ color: "#6366f1" }}>Cloudflare R2</span> com presigned URL<br/>
            → n8n envia link + preview via <span style={{ color: "#22c55e" }}>WhatsApp</span><br/>
            → <span style={{ color: "#22c55e" }}>Professor</span> baixa e usa na aula ✓
          </div>
        </div>

        {/* Phases */}
        {phases.map((phase) => (
          <div key={phase.id} style={{
            background: "rgba(255,255,255,0.02)", border: "1.5px solid rgba(255,255,255,0.06)",
            borderRadius: 14, marginBottom: 10, overflow: "hidden"
          }}>
            <div
              onClick={() => setExpandedPhase(expandedPhase === phase.id ? null : phase.id)}
              style={{
                padding: "16px 20px", cursor: "pointer",
                display: "flex", justifyContent: "space-between", alignItems: "center"
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{
                  padding: "4px 10px", borderRadius: 6, fontSize: 11, fontWeight: 700,
                  background: `${phase.color}15`, color: phase.color, letterSpacing: 1
                }}>
                  {phase.phase}
                </div>
                <div>
                  <div style={{ fontSize: 15, fontWeight: 700, color: "#e2e8f0" }}>{phase.title}</div>
                  <div style={{ fontSize: 11, color: "#64748b" }}>{phase.timeline}</div>
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 12, color: "#64748b", fontFamily: "'JetBrains Mono', monospace" }}>
                  {phase.tasks.length} tarefas
                </span>
                <span style={{
                  fontSize: 18, color: "#64748b",
                  transform: expandedPhase === phase.id ? "rotate(180deg)" : "none",
                  transition: "transform 0.2s"
                }}>▾</span>
              </div>
            </div>

            {expandedPhase === phase.id && (
              <div style={{ padding: "0 20px 20px" }}>
                <div style={{ fontSize: 13, color: "#94a3b8", marginBottom: 16, lineHeight: 1.6 }}>
                  {phase.description}
                </div>
                {phase.tasks.map((task, i) => (
                  <div key={i} style={{
                    padding: 16, borderRadius: 10, marginBottom: 10,
                    background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.05)"
                  }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 8 }}>
                      <div style={{ fontSize: 14, fontWeight: 700, color: "#e2e8f0" }}>{task.title}</div>
                      <span style={{
                        fontSize: 10, fontWeight: 600, padding: "3px 10px", borderRadius: 10,
                        background: `${phase.color}12`, color: phase.color, whiteSpace: "nowrap"
                      }}>{task.tool}</span>
                    </div>
                    <div style={{ fontSize: 13, color: "#94a3b8", lineHeight: 1.7, marginBottom: 10 }}>
                      {task.details}
                    </div>
                    <div style={{
                      padding: "8px 12px", borderRadius: 8, background: "rgba(0,0,0,0.25)",
                      fontFamily: "'JetBrains Mono', monospace", fontSize: 11, color: "#64748b",
                      lineHeight: 1.5, wordBreak: "break-word"
                    }}>
                      💻 {task.command}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}

        {/* Cost estimate */}
        <div style={{
          background: "rgba(255,255,255,0.02)", border: "1.5px solid rgba(255,255,255,0.06)",
          borderRadius: 14, padding: 24, marginTop: 20, marginBottom: 20
        }}>
          <div style={{ fontSize: 12, fontWeight: 700, color: "#f59e0b", letterSpacing: 1, textTransform: "uppercase", marginBottom: 16 }}>
            💰 Custo Mensal de Operação (estimado)
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr auto", gap: 4 }}>
            {[
              ["Hetzner VPS (CX22)", "~R$ 45/mês"],
              ["Cloudflare R2 (free tier)", "R$ 0"],
              ["n8n self-hosted", "R$ 0"],
              ["Meta WhatsApp API (service msgs)", "~R$ 0"],
              ["Domínio", "~R$ 50/ano"],
              ["Asaas (gateway)", "2,49% por transação"],
              ["API LLM (GPT-4o-mini)", "~R$ 0,07/geração"],
              ["Canva API (se usar)", "Verificar plano"],
              ["TOTAL fixo mensal", "~R$ 50-80"]
            ].map(([item, cost], i) => (
              <React.Fragment key={i}>
                <div style={{
                  padding: "8px 0", fontSize: 13,
                  color: i === 8 ? "#f59e0b" : "#94a3b8",
                  fontWeight: i === 8 ? 700 : 400,
                  borderBottom: i < 8 ? "1px solid rgba(255,255,255,0.03)" : "none"
                }}>{item}</div>
                <div style={{
                  padding: "8px 0", fontSize: 13, textAlign: "right",
                  fontFamily: "'JetBrains Mono', monospace",
                  color: i === 8 ? "#f59e0b" : "#e2e8f0",
                  fontWeight: i === 8 ? 700 : 600,
                  borderBottom: i < 8 ? "1px solid rgba(255,255,255,0.03)" : "none"
                }}>{cost}</div>
              </React.Fragment>
            ))}
          </div>
          <div style={{ fontSize: 11, color: "#475569", marginTop: 12 }}>
            * Custo variável é praticamente só LLM (~R$0,07/geração). Com 1.000 usuários fazendo 40 gerações/mês = ~R$2.800/mês em IA. Contra R$29.900/mês de receita = margem de ~90%.
          </div>
        </div>

        {/* Key tips */}
        <div style={{
          background: "rgba(99,102,241,0.04)", border: "1.5px solid rgba(99,102,241,0.12)",
          borderRadius: 14, padding: 24
        }}>
          <div style={{ fontSize: 12, fontWeight: 700, color: "#818cf8", letterSpacing: 1, textTransform: "uppercase", marginBottom: 14 }}>
            Dicas de Execução com Claude Code
          </div>
          {[
            "Comece pelo fluxo completo mais simples: WhatsApp → n8n → LLM → PPTX → WhatsApp. Sem login, sem dashboard, sem planos. Só o core funcionando.",
            "Cada 'Fase' é um sprint. Não pule fases. O erro mais comum é querer fazer tudo de uma vez e não lançar nunca.",
            "Use Claude Code para gerar TODO o código: desde o docker-compose até os scripts de geração de PPTX. Dê contexto completo em cada prompt.",
            "n8n é o centro de tudo. Cada feature nova é um workflow novo. Isso facilita debugar, desligar features quebradas e escalar.",
            "Conecte o Canva e o Gamma MCP aqui no Claude para testar geração de slides antes de integrar na API. Veja qual te dá melhor resultado.",
            "Teste com 10 professores reais antes de cobrar. O feedback deles vale mais que qualquer feature que você imaginar."
          ].map((tip, i) => (
            <div key={i} style={{
              fontSize: 13, color: "#cbd5e1", lineHeight: 1.7, marginBottom: 12, paddingLeft: 16,
              borderLeft: `2px solid ${i === 0 ? "#22c55e" : "rgba(255,255,255,0.08)"}`
            }}>
              {tip}
            </div>
          ))}
        </div>

        <div style={{ textAlign: "center", marginTop: 24, fontSize: 10, color: "#334155" }}>
          Plano gerado Mar/2026 · Adapte timelines ao seu ritmo · Comece pelo Fase 0+1
        </div>
      </div>
    </div>
  );
}
