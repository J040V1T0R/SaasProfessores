"""
Gerador de slides PPTX usando python-pptx.
Converte SlideStructure (do Claude) em arquivo .pptx com design profissional.
"""
import os
import uuid
import logging
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import subprocess

from ..models.slide_request import SlideStructure

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).resolve().parents[3] / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Dimensões 16:9
SLIDE_WIDTH = Inches(13.33)
SLIDE_HEIGHT = Inches(7.5)


def _hex_to_rgb(hex_color: str) -> RGBColor:
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return RGBColor(r, g, b)


def _add_background(slide, color: RGBColor):
    """Preenche o fundo do slide com uma cor sólida."""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_text_box(slide, text: str, left, top, width, height,
                  font_size: int = 18, bold: bool = False,
                  color: RGBColor = RGBColor(0, 0, 0),
                  align=PP_ALIGN.LEFT, wrap: bool = True):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return txBox


def _add_colored_rectangle(slide, left, top, width, height, color: RGBColor):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def build_cover_slide(slide, structure: SlideStructure, style: str):
    primary = _hex_to_rgb(structure.color_primary)
    secondary = _hex_to_rgb(structure.color_secondary)
    accent = _hex_to_rgb(structure.color_accent)

    _add_background(slide, primary)

    # Barra decorativa inferior
    _add_colored_rectangle(
        slide,
        left=Inches(0), top=Inches(6.2),
        width=SLIDE_WIDTH, height=Inches(1.3),
        color=accent
    )

    # Título principal
    _add_text_box(
        slide, structure.title,
        left=Inches(0.8), top=Inches(2.0),
        width=Inches(11.5), height=Inches(2.5),
        font_size=40, bold=True, color=secondary,
        align=PP_ALIGN.CENTER
    )

    # Subtítulo (nível/série)
    _add_text_box(
        slide, f"{structure.subject}  •  {structure.level}",
        left=Inches(0.8), top=Inches(4.6),
        width=Inches(11.5), height=Inches(0.8),
        font_size=20, bold=False, color=secondary,
        align=PP_ALIGN.CENTER
    )


def build_content_slide(slide, slide_data: dict, structure: SlideStructure, index: int):
    primary = _hex_to_rgb(structure.color_primary)
    secondary = _hex_to_rgb(structure.color_secondary)
    accent = _hex_to_rgb(structure.color_accent)
    dark_text = RGBColor(30, 30, 30)

    # Fundo branco/claro
    _add_background(slide, secondary)

    # Barra de título no topo
    _add_colored_rectangle(
        slide,
        left=Inches(0), top=Inches(0),
        width=SLIDE_WIDTH, height=Inches(1.4),
        color=primary
    )

    # Título do slide
    _add_text_box(
        slide, slide_data.get("title", ""),
        left=Inches(0.5), top=Inches(0.15),
        width=Inches(12.0), height=Inches(1.1),
        font_size=26, bold=True, color=secondary,
        align=PP_ALIGN.LEFT
    )

    # Número do slide (pequeno, canto direito)
    _add_text_box(
        slide, str(index),
        left=Inches(12.3), top=Inches(0.2),
        width=Inches(0.8), height=Inches(0.8),
        font_size=14, bold=False, color=secondary,
        align=PP_ALIGN.RIGHT
    )

    # Conteúdo (bullets)
    content_items = slide_data.get("content", [])
    content_text = "\n".join([f"• {item}" for item in content_items])
    _add_text_box(
        slide, content_text,
        left=Inches(0.7), top=Inches(1.7),
        width=Inches(11.8), height=Inches(5.4),
        font_size=20, bold=False, color=dark_text,
        align=PP_ALIGN.LEFT
    )

    # Linha decorativa accent na base
    _add_colored_rectangle(
        slide,
        left=Inches(0), top=Inches(7.1),
        width=Inches(3), height=Inches(0.4),
        color=accent
    )


def build_activity_slide(slide, slide_data: dict, structure: SlideStructure):
    accent = _hex_to_rgb(structure.color_accent)
    primary = _hex_to_rgb(structure.color_primary)
    secondary = _hex_to_rgb(structure.color_secondary)
    dark_text = RGBColor(30, 30, 30)

    _add_background(slide, secondary)

    # Cabeçalho com cor accent
    _add_colored_rectangle(
        slide,
        left=Inches(0), top=Inches(0),
        width=SLIDE_WIDTH, height=Inches(1.4),
        color=accent
    )

    _add_text_box(
        slide, f"✏️  {slide_data.get('title', 'Atividade')}",
        left=Inches(0.5), top=Inches(0.15),
        width=Inches(12.0), height=Inches(1.1),
        font_size=26, bold=True, color=RGBColor(30, 30, 30),
        align=PP_ALIGN.LEFT
    )

    content_items = slide_data.get("content", [])
    content_text = "\n".join([f"{i+1}. {item}" for i, item in enumerate(content_items)])
    _add_text_box(
        slide, content_text,
        left=Inches(0.7), top=Inches(1.7),
        width=Inches(11.8), height=Inches(5.4),
        font_size=20, bold=False, color=dark_text,
        align=PP_ALIGN.LEFT
    )


def build_summary_slide(slide, slide_data: dict, structure: SlideStructure):
    primary = _hex_to_rgb(structure.color_primary)
    secondary = _hex_to_rgb(structure.color_secondary)
    accent = _hex_to_rgb(structure.color_accent)
    dark_text = RGBColor(30, 30, 30)

    _add_background(slide, secondary)

    _add_colored_rectangle(
        slide,
        left=Inches(0), top=Inches(0),
        width=SLIDE_WIDTH, height=Inches(1.4),
        color=primary
    )

    _add_text_box(
        slide, f"📋  {slide_data.get('title', 'Resumo')}",
        left=Inches(0.5), top=Inches(0.15),
        width=Inches(12.0), height=Inches(1.1),
        font_size=26, bold=True, color=secondary,
        align=PP_ALIGN.LEFT
    )

    content_items = slide_data.get("content", [])
    content_text = "\n".join([f"✓  {item}" for item in content_items])
    _add_text_box(
        slide, content_text,
        left=Inches(0.7), top=Inches(1.7),
        width=Inches(11.8), height=Inches(5.4),
        font_size=20, bold=False, color=dark_text,
        align=PP_ALIGN.LEFT
    )

    _add_colored_rectangle(
        slide,
        left=Inches(0), top=Inches(7.1),
        width=SLIDE_WIDTH, height=Inches(0.4),
        color=accent
    )


SLIDE_BUILDERS = {
    "cover": build_cover_slide,
    "objectives": build_content_slide,
    "content": build_content_slide,
    "example": build_content_slide,
    "activity": build_activity_slide,
    "summary": build_summary_slide,
    "references": build_content_slide,
}


def generate_pptx(structure: SlideStructure, style: str = "profissional") -> Path:
    """
    Gera o arquivo PPTX a partir da SlideStructure.
    Retorna o caminho do arquivo gerado.
    """
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT

    blank_layout = prs.slide_layouts[6]  # Layout em branco

    for i, slide_data in enumerate(structure.slides):
        slide = prs.slides.add_slide(blank_layout)
        slide_type = slide_data.get("slide_type", "content")
        builder = SLIDE_BUILDERS.get(slide_type, build_content_slide)

        if slide_type == "cover":
            builder(slide, structure, style)
        else:
            builder(slide, slide_data, structure, i + 1)

    filename = f"{uuid.uuid4().hex}.pptx"
    output_path = OUTPUT_DIR / filename
    prs.save(str(output_path))
    logger.info(f"PPTX gerado: {output_path}")
    return output_path


def convert_pptx_to_pdf(pptx_path: Path) -> Path:
    """
    Converte PPTX para PDF usando LibreOffice.
    Em desenvolvimento (Windows sem LibreOffice), retorna None graciosamente.
    """
    pdf_path = pptx_path.with_suffix(".pdf")
    try:
        result = subprocess.run(
            [
                "libreoffice", "--headless", "--convert-to", "pdf",
                "--outdir", str(OUTPUT_DIR),
                str(pptx_path),
            ],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode != 0:
            logger.warning("LibreOffice não disponível — PDF não gerado (só PPTX).")
            return None
        logger.info(f"PDF gerado: {pdf_path}")
        return pdf_path
    except FileNotFoundError:
        logger.info("LibreOffice não instalado — PDF ignorado. Instale Docker para gerar PDF.")
        return None
    except Exception as e:
        logger.error(f"Erro ao converter para PDF: {e}")
        return None
