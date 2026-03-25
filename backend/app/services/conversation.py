"""
Máquina de estados da conversa WhatsApp.
Gerencia o fluxo de coleta de dados e geração de slides.
"""
import logging
from ..models.conversation import Conversation, ConversationState, ConversationContext
from ..models.user import User, PlanType
from ..core import database as db
from . import whatsapp_service as wa
from . import ai_service

logger = logging.getLogger(__name__)

# ── Mensagens do bot ──────────────────────────────────────────────────

MSG_WELCOME = """👋 Olá, professor(a)! Que bom ter você aqui!

Sou seu assistente para criar *slides incríveis* para suas aulas — tudo aqui pelo WhatsApp, sem precisar de nenhum outro programa.

O que você quer fazer?

1️⃣ *Criar slides* para uma aula
2️⃣ *Ver histórico* de slides anteriores
3️⃣ *Ajuda* — como funciona?

Responda com o número ou o que preferir 😊"""

MSG_ASK_TOPIC = """Ótimo! 📚

*Qual é o tema ou assunto da sua aula?*
Pode ser simples, tipo: "Frações", "Segunda Guerra Mundial", "Fotossíntese"..."""

MSG_ASK_LEVEL = """Perfeito! 👏

*Para qual turma/série é essa aula?*
Exemplo: _5° ano do Ensino Fundamental_, _2° ano do Ensino Médio_, _Faculdade_, etc."""

MSG_ASK_SLIDES_COUNT = """Entendido!

*Quantos slides você quer?*
Pode digitar um número (ex: *10*) ou digitar *automático* que eu escolho a quantidade ideal para o conteúdo."""

MSG_ASK_COLORS = """Quase lá! 🎨

*Tem alguma preferência de cores?*
Exemplo: _azul e branco_, _verde_, _roxo_, _colorido_...
Ou pode dizer *sem preferência* que eu escolho um tema bonito pra você."""

MSG_ASK_TEMPLATE_CHOICE = """Mais uma coisa!

*Você tem algum modelo de slide que gosta?*
Se quiser, *envie uma foto ou imagem* do seu slide modelo e eu vou criar no mesmo estilo.

Ou responda *não* para usar um dos meus modelos prontos."""

MSG_GENERATING = """✨ *Perfeito! Já tenho tudo que preciso.*

Estou criando sua apresentação agora... Isso leva cerca de *1 minutinho* ⏳

Vou te mandar o arquivo PPTX (para editar no PowerPoint) e também um PDF. 📂"""

MSG_LIMIT_REACHED = """😕 Você atingiu o limite do plano gratuito ({used}/{limit} apresentações este mês).

Para criar mais slides, você pode assinar um dos nossos planos:

• *Plano Essencial* — R$ 29/mês — 30 apresentações/mês
• *Plano Pro* — R$ 59/mês — Ilimitado ♾️

Para assinar, acesse: {payment_link}"""

MSG_HELP = """📖 *Como funciona o assistente de slides*

1. Me diga o *tema* da sua aula
2. Informe a *série/turma*
3. Escolha *cores* e *quantidade* de slides (opcional)
4. Pronto! Você recebe o arquivo PPTX + PDF em segundos

*Recursos disponíveis:*
• Slides profissionais e pedagogicamente corretos
• 4 estilos visuais disponíveis
• Envie seu próprio modelo e eu replico o estilo
• Histórico das suas últimas apresentações

Ficou com dúvida? É só perguntar! 😊"""

MSG_COMPLETED = """🎉 *Pronto, professor(a)!*

Sua apresentação sobre _{topic}_ está pronta!
São {count} slides organizados para a sua turma de _{level}_.

📎 Veja os arquivos acima.

*Ficou do jeito que você queria?*
• Diga *sim* se estiver ótimo
• Ou me diga o que você quer mudar (ex: "deixa mais colorido", "adiciona mais exemplos")"""

MSG_ADJUSTED = """✅ Ajuste feito! Aqui está a nova versão dos slides.

Mais alguma mudança?"""

MSG_BYE = """Que bom que gostou! 😊

Sempre que precisar criar novos slides, é só me chamar.
*Boas aulas!* 👨‍🏫✨"""

MSG_ERROR = """😬 Ops! Algo deu errado ao gerar seus slides.

Pode tentar novamente? Se o problema persistir, entre em contato com o suporte."""


# ── Processador principal ─────────────────────────────────────────────

async def process_message(phone: str, message_text: str, has_media: bool = False, media_url: str = None):
    """
    Ponto de entrada principal: processa uma mensagem recebida do professor.
    """
    # 1. Buscar ou criar usuário
    user_data = await db.get_user_by_phone(phone)
    if not user_data:
        user_data = await db.upsert_user({"phone": phone})
    user = User(**user_data)

    # 2. Buscar ou criar conversa
    conv_data = await db.get_conversation(user.id)
    if not conv_data:
        conv_data = await db.upsert_conversation({"user_id": user.id, "state": ConversationState.IDLE, "context": {}})
    conversation = Conversation(
        id=conv_data.get("id"),
        user_id=user.id,
        state=ConversationState(conv_data.get("state", "idle")),
        context=ConversationContext(**(conv_data.get("context") or {})),
    )

    text = (message_text or "").strip()

    # 3. Roteamento por estado
    await _route(conversation, user, text, has_media, media_url)


async def _route(conv: Conversation, user: User, text: str, has_media: bool, media_url: str):
    phone = user.phone
    state = conv.state

    # Comando de reset global
    if text.lower() in ["menu", "início", "inicio", "reiniciar", "cancelar"]:
        await _go_to_menu(conv, user)
        return

    if state == ConversationState.IDLE or state == ConversationState.MENU:
        await _handle_menu(conv, user, text)

    elif state == ConversationState.COLLECTING_TOPIC:
        await _handle_topic(conv, user, text)

    elif state == ConversationState.COLLECTING_LEVEL:
        await _handle_level(conv, user, text)

    elif state == ConversationState.COLLECTING_SLIDES_COUNT:
        await _handle_slides_count(conv, user, text)

    elif state == ConversationState.COLLECTING_COLORS:
        await _handle_colors(conv, user, text)

    elif state == ConversationState.COLLECTING_TEMPLATE_CHOICE:
        await _handle_template_choice(conv, user, text, has_media, media_url)

    elif state == ConversationState.COLLECTING_TEMPLATE_FILE:
        await _handle_template_file(conv, user, text, has_media, media_url)

    elif state == ConversationState.FEEDBACK:
        await _handle_feedback(conv, user, text)

    else:
        # Estado desconhecido → volta ao menu
        await _go_to_menu(conv, user)


async def _go_to_menu(conv: Conversation, user: User):
    conv.state = ConversationState.MENU
    conv.context = ConversationContext()
    await _save_conversation(conv)
    await wa.send_text(user.phone, MSG_WELCOME)


async def _handle_menu(conv: Conversation, user: User, text: str):
    intent = text.lower()

    if intent in ["1", "criar slides", "criar", "slides"] or "slide" in intent or "criar" in intent:
        await _start_collect_topic(conv, user)
    elif intent in ["2", "histórico", "historico", "ver histórico"]:
        await _show_history(conv, user)
    elif intent in ["3", "ajuda", "help", "como funciona"]:
        conv.state = ConversationState.HELP
        await _save_conversation(conv)
        await wa.send_text(user.phone, MSG_HELP)
        await _go_to_menu(conv, user)
    else:
        # Tenta detectar intenção via IA
        intent_detected = await ai_service.detect_user_intent(text)
        if intent_detected == "create_slides":
            await _start_collect_topic(conv, user)
        else:
            await wa.send_text(user.phone, MSG_WELCOME)


async def _start_collect_topic(conv: Conversation, user: User):
    conv.state = ConversationState.COLLECTING_TOPIC
    await _save_conversation(conv)
    await wa.send_typing(user.phone, 1000)
    await wa.send_text(user.phone, MSG_ASK_TOPIC)


async def _handle_topic(conv: Conversation, user: User, text: str):
    conv.context.topic = text
    conv.state = ConversationState.COLLECTING_LEVEL
    await _save_conversation(conv)
    await wa.send_typing(user.phone, 800)
    await wa.send_text(user.phone, MSG_ASK_LEVEL)


async def _handle_level(conv: Conversation, user: User, text: str):
    conv.context.level = text
    conv.state = ConversationState.COLLECTING_SLIDES_COUNT
    await _save_conversation(conv)
    await wa.send_typing(user.phone, 800)
    await wa.send_text(user.phone, MSG_ASK_SLIDES_COUNT)


async def _handle_slides_count(conv: Conversation, user: User, text: str):
    if text.isdigit():
        conv.context.slides_count = int(text)
    else:
        conv.context.slides_count = None  # automático

    conv.state = ConversationState.COLLECTING_COLORS
    await _save_conversation(conv)
    await wa.send_typing(user.phone, 800)
    await wa.send_text(user.phone, MSG_ASK_COLORS)


async def _handle_colors(conv: Conversation, user: User, text: str):
    if text.lower() in ["sem preferência", "sem preferencia", "tanto faz", "qualquer"]:
        conv.context.colors = ""
    else:
        conv.context.colors = text

    conv.state = ConversationState.COLLECTING_TEMPLATE_CHOICE
    await _save_conversation(conv)
    await wa.send_typing(user.phone, 800)
    await wa.send_text(user.phone, MSG_ASK_TEMPLATE_CHOICE)


async def _handle_template_choice(conv: Conversation, user: User, text: str, has_media: bool, media_url: str):
    if has_media and media_url:
        conv.context.user_template_url = media_url
        await wa.send_text(user.phone, "📸 Recebi seu modelo! Vou criar os slides no mesmo estilo.")
        await _trigger_generation(conv, user)
    elif text.lower() in ["não", "nao", "no", "n", "sem modelo"]:
        await _trigger_generation(conv, user)
    else:
        # Ainda não mandou o arquivo
        conv.state = ConversationState.COLLECTING_TEMPLATE_FILE
        await _save_conversation(conv)
        await wa.send_text(user.phone, "Por favor, *envie a imagem ou arquivo* do seu modelo de slide. Ou diga *não* para pular.")


async def _handle_template_file(conv: Conversation, user: User, text: str, has_media: bool, media_url: str):
    if has_media and media_url:
        conv.context.user_template_url = media_url
        await wa.send_text(user.phone, "📸 Modelo recebido! Gerando seus slides...")
    await _trigger_generation(conv, user)


async def _trigger_generation(conv: Conversation, user: User):
    """Verifica limite e dispara a geração assíncrona."""
    if not user.can_generate:
        await wa.send_text(
            user.phone,
            MSG_LIMIT_REACHED.format(
                used=user.slides_used_month,
                limit=user.monthly_limit,
                payment_link="https://link-pagamento.com",  # TODO: integrar MercadoPago
            )
        )
        await _go_to_menu(conv, user)
        return

    conv.state = ConversationState.GENERATING
    await _save_conversation(conv)
    await wa.send_text(user.phone, MSG_GENERATING)

    # Dispara task Celery assíncrona
    from ..tasks.generate_slides import generate_slides_task
    generate_slides_task.delay(
        user_id=user.id,
        phone=user.phone,
        topic=conv.context.topic,
        level=conv.context.level,
        slides_count=conv.context.slides_count,
        colors=conv.context.colors or "",
        template_style=conv.context.template_style or "profissional",
        user_template_url=conv.context.user_template_url,
    )


async def _handle_feedback(conv: Conversation, user: User, text: str):
    intent = await ai_service.detect_user_intent(text)

    if intent == "yes":
        await wa.send_text(user.phone, MSG_BYE)
        await _go_to_menu(conv, user)
    elif intent in ["adjustment", "no"]:
        conv.context.adjustment_request = text
        conv.state = ConversationState.ADJUSTING
        await wa.send_text(user.phone, "Entendido! Fazendo o ajuste agora... ⏳")

        from ..tasks.generate_slides import generate_slides_task
        generate_slides_task.delay(
            user_id=user.id,
            phone=user.phone,
            topic=conv.context.topic,
            level=conv.context.level,
            slides_count=conv.context.slides_count,
            colors=conv.context.colors or "",
            template_style=conv.context.template_style or "profissional",
            user_template_url=conv.context.user_template_url,
            adjustment_request=text,
        )
        conv.state = ConversationState.GENERATING
        await _save_conversation(conv)
    else:
        await wa.send_text(user.phone, "Ficou bom? Pode dizer *sim* para confirmar ou me pedir ajustes. 😊")


async def _show_history(conv: Conversation, user: User):
    history = await db.get_user_slide_history(user.id, limit=5)
    if not history:
        await wa.send_text(user.phone, "Você ainda não tem nenhuma apresentação criada. Que tal criar a primeira? 😊")
    else:
        lines = ["📋 *Seus últimos slides:*\n"]
        for i, item in enumerate(history, 1):
            from datetime import datetime
            date_str = ""
            if item.get("created_at"):
                try:
                    d = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
                    date_str = d.strftime("%d/%m/%Y")
                except Exception:
                    pass
            lines.append(f"{i}. _{item.get('topic', '?')}_ — {item.get('level', '?')} ({date_str})")
            if item.get("pptx_url"):
                lines.append(f"   📎 {item['pptx_url']}\n")
        await wa.send_text(user.phone, "\n".join(lines))
    await _go_to_menu(conv, user)


async def _save_conversation(conv: Conversation):
    await db.upsert_conversation({
        "user_id": conv.user_id,
        "state": conv.state.value,
        "context": conv.context.model_dump(),
    })


async def mark_generation_completed(user_id: str, phone: str, topic: str, level: str, slides_count: int, pptx_url: str, pdf_url: str):
    """Chamado pela task Celery após geração bem-sucedida."""
    conv_data = await db.get_conversation(user_id)
    if conv_data:
        conv = Conversation(
            user_id=user_id,
            state=ConversationState.FEEDBACK,
            context=ConversationContext(
                topic=topic,
                level=level,
                last_slide_url=pptx_url,
            ),
        )
        await _save_conversation(conv)

    await wa.send_text(
        phone,
        MSG_COMPLETED.format(topic=topic, count=slides_count, level=level)
    )
