import uuid
from pathlib import Path

from nicegui import ui
from nicegui.events import UploadEventArguments

# pasta onde ficam as imagens do projeto
IMAGES_DIR = Path(__file__).resolve().parent.parent / 'image'

# fontes usadas no sistema
BODY_FONT = 'Roboto, sans-serif'
TITLE_FONT = '"Roboto Slab", serif'

# altura da faixa vermelha no topo
HEADER_HEIGHT = 110

# largura padrao das paginas internas
PAGE_WIDTH = 960
SECTION_GAP = 12
BLOCK_GAP = 16

# cores padronizadas do CPS (marca — nao mudam com o tema)
COLOR_RED = '#B20000'
COLOR_BLUE = '#005C6D'
COLOR_ACCENT = '#00C1CF'
COLOR_WHITE = '#FFFFFF'

# cores que seguem o tema claro/escuro (variaveis css)
COLOR_TEXT = 'var(--cps-text)'
COLOR_NEUTRAL_BG = 'var(--cps-neutral-bg)'
COLOR_SURFACE = 'var(--cps-surface)'
COLOR_OUTLINE_BG = 'var(--cps-outline-bg)'
COLOR_OUTLINE_TEXT = 'var(--cps-outline-text)'
COLOR_OUTLINE_BORDER = 'var(--cps-outline-border)'


def image_url(filename):
    # monta o caminho da imagem para usar na pagina
    path = IMAGES_DIR / filename
    if path.exists():
        version = int(path.stat().st_mtime)
    else:
        version = 0
    return f'/image/{filename}?v={version}'


def render_question_image(filename, description='', style=''):
    # exibe imagem de questao com texto alternativo (acessibilidade)
    widget = ui.image(image_url(filename))
    if style:
        widget.style(style)
    alt_text = (description or '').strip()
    if alt_text:
        widget.props(f'alt="{alt_text.replace(chr(34), chr(39))}"')
    return widget


def render_question_image_block(filename, description='', copyright_text='', style=''):
    # exibe imagem de questao com descricao e creditos de direitos autorais
    with ui.column().classes('w-full').style('gap: 2px;'):
        render_question_image(filename, description, style)
        credit = (copyright_text or '').strip()
        if credit:
            ui.label(f'Direitos autorais: {credit}').style(
                body_style(11, 400, COLOR_TEXT, extra='font-style: italic;')
            )


_EXTENSOES_IMAGEM = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}


async def salvar_imagem_upload(event: UploadEventArguments) -> str:
    upload = event.file
    extensao = Path(upload.name).suffix.lower()
    if extensao not in _EXTENSOES_IMAGEM:
        extensao = '.png'
    nome = f'q_{uuid.uuid4().hex[:12]}{extensao}'
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    destino = IMAGES_DIR / nome
    conteudo = await upload.read()
    with destino.open('wb') as arquivo:
        arquivo.write(conteudo)
    return nome


def body_style(size=16, weight=400, color=COLOR_TEXT, extra=''):
    # css para textos normais (paragrafos, labels etc)
    rem_size = size / 16
    if size <= 16:
        line_height = 1.5
    else:
        line_height = 1.75

    return (
        f'font-family: {BODY_FONT}; '
        f'font-size: {rem_size}rem; '
        f'font-weight: {weight}; '
        f'line-height: {line_height}; '
        f'color: {color}; '
        f'{extra}'
    )


def title_style(level, color=COLOR_BLUE, extra=''):
    # css para titulos - nivel 1 é o maior, 4 é o menor
    if level == 1:
        rem_size = 2.25
        line_height = 1.22
    elif level == 2:
        rem_size = 1.5
        line_height = 1.33
    elif level == 3:
        rem_size = 1.25
        line_height = 1.4
    else:
        rem_size = 1
        line_height = 1.5

    return (
        f'font-family: {TITLE_FONT}; '
        f'font-size: {rem_size}rem; '
        f'font-weight: 500; '
        f'line-height: {line_height}; '
        f'color: {color}; '
        f'{extra}'
    )


def apply_page_background(no_scroll=False, white_opacity=0.72):
    # coloca a imagem de fundo em todas as paginas
    if no_scroll:
        ui.query('html').style('height: 100%; overflow: hidden;')
        ui.query('.nicegui-content').style(
            'padding: 0 !important; height: 100vh; overflow: hidden; box-sizing: border-box;'
        )

    if no_scroll:
        height = '100vh'
        min_height = 'auto'
        overflow = 'hidden'
    else:
        height = 'auto'
        min_height = '100vh'
        overflow = 'visible'

    ui.query('body').style(
        f'background-color: {COLOR_BLUE}; '
        'background-image: '
        f'linear-gradient(var(--cps-page-overlay), var(--cps-page-overlay)), '
        f'url("{image_url("background.png")}"); '
        'background-size: cover; '
        'background-position: center; '
        'background-repeat: no-repeat; '
        f'height: {height}; '
        f'min-height: {min_height}; '
        f'overflow: {overflow}; '
        'margin: 0; '
        f'font-family: {BODY_FONT};'
    )


def institutional_header(show_labquiz=False):
    # barra vermelha fixa no topo com logos do CPS
    with ui.element('div').classes('fixed top-0 left-0 w-full z-30').style(
        f'background-color: {COLOR_RED}; '
        f'height: {HEADER_HEIGHT}px; '
        'box-sizing: border-box; overflow: hidden;'
    ):
        with ui.row().classes('w-full h-full items-center px-4 relative'):
            ui.image(image_url('cps_logo.png')).props('no-spinner fit=contain').classes(
                'shrink-0'
            ).style('width: 120px; height: 56px;')

            if show_labquiz:
                with ui.row().classes('absolute items-center').style(
                    'left: 50%; top: 50%; transform: translate(-50%, -50%); gap: 12px;'
                ):
                    ui.element('i').classes('fa-solid fa-graduation-cap').style(
                        f'font-size: 22px; color: {COLOR_WHITE};'
                    )
                    ui.label('LabQuiz').style(
                        f'font-family: {TITLE_FONT}; font-size: 24px; font-weight: 500; '
                        f'line-height: 32px; color: {COLOR_WHITE};'
                    )

            ui.image(image_url('logo_sp_state.png')).props('no-spinner fit=contain').classes(
                'shrink-0 ml-auto'
            ).style('width: 145px; height: 100px;')


def primary_button(text, on_click):
    # botao vermelho principal
    return ui.button(text, on_click=on_click).style(
        f'background-color: {COLOR_RED} !important; '
        f'color: {COLOR_WHITE} !important; '
        f'{body_style(16, 500, COLOR_WHITE)} '
        'border-radius: 8px; padding: 12px 24px; min-height: 48px; '
        'text-transform: none; letter-spacing: 0;'
    )


def secondary_button(text, on_click):
    # botao de texto azul (usado no Voltar)
    ui.button(text, on_click=on_click).props('flat no-caps').style(
        f'{body_style(16, 500, COLOR_OUTLINE_TEXT)} '
        'padding: 8px 16px; text-transform: none;'
    )


def pill_style(extra=''):
    # caixinha arredondada com borda azul clara
    return (
        f'background-color: {COLOR_SURFACE}; border-radius: 8px; '
        f'border: 2px solid {COLOR_ACCENT}; padding: 8px 16px; gap: 8px; {extra}'
    )


def card_style(extra=''):
    # card branco com sombra
    return (
        f'background: {COLOR_SURFACE}; border-radius: 12px; padding: 24px; '
        'box-sizing: border-box; box-shadow: 0 8px 24px var(--cps-shadow); '
        f'{extra}'
    )


def outline_button(text, on_click):
    # botao branco com borda azul
    return ui.button(text, on_click=on_click).props('no-caps').classes('botao-contorno-cps').style(
        f'background-color: {COLOR_OUTLINE_BG} !important; '
        f'color: {COLOR_OUTLINE_TEXT} !important; '
        f'border: 2px solid {COLOR_OUTLINE_BORDER} !important; '
        f'{body_style(16, 500, COLOR_OUTLINE_TEXT)} '
        'border-radius: 8px; padding: 12px 24px; min-height: 48px; '
        'text-transform: none; letter-spacing: 0;'
    )


def labquiz_brand():
    # logo LabQuiz que aparece no canto das paginas
    with ui.row().classes('items-center').style('gap: 12px;'):
        ui.element('i').classes('fa-solid fa-graduation-cap').style(
            f'font-size: 1.25rem; color: {COLOR_BLUE}; '
            'width: 48px; height: 48px; '
            'display: flex; align-items: center; justify-content: center; '
            f'border-radius: 8px; background-color: {COLOR_SURFACE}; '
            f'border: 2px solid {COLOR_ACCENT};'
        )
        ui.label('LabQuiz').style(title_style(3, color=COLOR_BLUE))
