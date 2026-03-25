from google import genai
from google.genai import types
import json
import logging
from ..core.config import settings
from ..models.slide_request import SlideStructure

logger = logging.getLogger(__name__)

_client = genai.Client(api_key=settings.google_api_key)

SYSTEM_INSTRUCTION = (
    "Você é um especialista em educação brasileira e design instrucional. "
    "Sua função é criar estruturas de apresentações de slides de alta qualidade para professores brasileiros. "
    "Você sempre usa linguagem adequada ao nível do público-alvo, organiza o conteúdo de forma pedagógica e progressiva, "
    "inclui exemplos práticos contextualizados para a realidade brasileira, "
    "garante precisão científica e ausência de erros de conteúdo, "
    "cria slides concisos (máximo 5-6 linhas por slide) e sugere atividades práticas relevantes. "
    "Responda SEMPRE em JSON válido conforme o schema solicitado, sem nenhum texto adicional."
)

COLOR_PALETTES = {
    "azul":      {"primary": "#1565C0", "secondary": "#FFFFFF", "accent": "#FFC107"},
    "verde":     {"primary": "#2E7D32", "secondary": "#FFFFFF", "accent": "#FF8F00"},
    "roxo":      {"primary": "#6A1B9A", "secondary": "#FFFFFF", "accent": "#F9A825"},
    "vermelho":  {"primary": "#C62828", "secondary": "#FFFFFF", "accent": "#1565C0"},
    "laranja":   {"primary": "#E65100", "secondary": "#FFFFFF", "accent": "#1565C0"},
    "rosa":      {"primary": "#AD1457", "secondary": "#FFFFFF", "accent": "#0288D1"},
    "cinza":     {"primary": "#37474F", "secondary": "#FFFFFF", "accent": "#00897B"},
    "default":   {"primary": "#1565C0", "secondary": "#FFFFFF", "accent": "#FFC107"},
}


def _resolve_colors(color_preference: str) -> dict:
    if not color_preference:
        return COLOR_PALETTES["default"]
    pref = color_preference.lower()
    for key in COLOR_PALETTES:
        if key in pref:
            return COLOR_PALETTES[key]
    return COLOR_PALETTES["default"]


async def generate_slide_structure(
    topic: str,
    level: str,
    slides_count: int,
    colors: str = "",
    adjustment_request: str = "",
    previous_structure: dict = None,
) -> SlideStructure:
    """Chama o Gemini para gerar a estrutura completa dos slides."""
    palette = _resolve_colors(colors)

    adjustment_instruction = ""
    if adjustment_request and previous_structure:
        adjustment_instruction = (
            f'\nO professor pediu o seguinte ajuste na apresentação anterior:\n'
            f'"{adjustment_request}"\n\n'
            f'Estrutura anterior (JSON):\n'
            f'{json.dumps(previous_structure, ensure_ascii=False, indent=2)}\n\n'
            f'Faça o ajuste solicitado mantendo o restante da estrutura.\n'
        )

    slides_instruction = (
        f"Crie exatamente {slides_count} slides"
        if slides_count
        else "Determine o número ideal de slides (geralmente entre 8 e 15)"
    )

    prompt = f"""Crie uma apresentação de slides completa sobre o seguinte tema:

Tema: {topic}
Nivel/Serie: {level}
Numero de slides: {slides_instruction}
{adjustment_instruction}

Retorne APENAS o JSON abaixo, sem nenhum texto adicional:

{{
  "title": "Titulo da apresentacao",
  "subject": "Disciplina (ex: Matematica, Portugues)",
  "level": "{level}",
  "slides": [
    {{
      "slide_number": 1,
      "slide_type": "cover",
      "title": "Titulo do slide",
      "content": ["linha 1", "linha 2", "linha 3"],
      "speaker_notes": "Notas do professor para este slide"
    }}
  ],
  "color_primary": "{palette['primary']}",
  "color_secondary": "{palette['secondary']}",
  "color_accent": "{palette['accent']}"
}}

Tipos de slide (slide_type):
- "cover": capa (1 slide)
- "objectives": objetivos da aula (1 slide)
- "content": conteudo principal (varios slides)
- "example": exemplo pratico (1-2 slides)
- "activity": atividade para os alunos (1 slide)
- "summary": resumo/conclusao (1 slide)
- "references": referencias (1 slide, somente se necessario)

Regras:
- Maximo 5 itens de conteudo por slide
- Linguagem clara e adequada para {level}
- Conteudo pedagogicamente correto e sem erros
- Exemplos contextualizados para a realidade brasileira"""

    logger.info(f"Gerando slides via Gemini: {topic} / {level}")

    response = _client.models.generate_content(
        model="gemini-1.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.7,
            max_output_tokens=4096,
            response_mime_type="application/json",
        ),
    )

    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    data = json.loads(raw)
    return SlideStructure(**data)


async def detect_user_intent(message: str) -> str:
    """Classifica a intenção do professor em mensagens livres."""
    prompt = (
        f'Classifique a intencao desta mensagem de um professor brasileiro:\n'
        f'"{message}"\n\n'
        f'Responda APENAS com uma das opcoes (sem explicacao, sem pontuacao):\n'
        f'create_slides\nhistory\nhelp\nyes\nno\nadjustment\nother'
    )
    try:
        response = _client.models.generate_content(
            model="gemini-1.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.1, max_output_tokens=20),
        )
        return response.text.strip().lower().split()[0]
    except Exception:
        return "other"
