from nicegui import ui

from src import cps_style as cps

# constantes compartilhadas entre professor e coordenador
DIFFICULTIES = ['Fácil', 'Médio', 'Difícil']
CHOICE_LETTERS = ['A', 'B', 'C', 'D', 'E']

EMPTY_TABLE_MESSAGES_BASE = {
    'questions': 'Nenhuma questão cadastrada.',
    'problems': 'Nenhuma questão com problema encontrada.',
}

TAB_ICONS_BASE = {
    'Banco de questões': 'fa-database',
    'Questões com problema': 'fa-triangle-exclamation',
}

# dimensoes do formulario de questao
TEXT_FIELD_HEIGHT = 96
OPTION_ROW_HEIGHT = 40
IMAGE_SLOT_WIDTH = 96


def empty_association_pair():
    return {
        'termo': '',
        'definicao': '',
        'imagem_termo': '',
        'descricao_imagem_termo': '',
        'direitos_imagem_termo': '',
        'imagem_definicao': '',
        'descricao_imagem_definicao': '',
        'direitos_imagem_definicao': '',
    }


def empty_mc_image_descriptions():
    # descricoes das imagens de enunciado e alternativas
    return {'enunciado': '', **{letter: '' for letter in CHOICE_LETTERS}}


def empty_mc_image_copyrights():
    # direitos autorais das imagens de enunciado e alternativas
    return {'enunciado': '', **{letter: '' for letter in CHOICE_LETTERS}}


def association_image_description_key(image_field):
    # nome do campo de descricao para cada imagem de associacao
    if image_field == 'imagem_termo':
        return 'descricao_imagem_termo'
    if image_field == 'imagem_definicao':
        return 'descricao_imagem_definicao'
    return image_field


def association_image_copyright_key(image_field):
    # nome do campo de direitos autorais para cada imagem de associacao
    if image_field == 'imagem_termo':
        return 'direitos_imagem_termo'
    if image_field == 'imagem_definicao':
        return 'direitos_imagem_definicao'
    return image_field


def render_image_description_input(description_dict, field_key):
    # campo para descrever a imagem (leitores de tela e acessibilidade)
    ui.input(
        placeholder='Descrição da imagem (opcional)',
    ).bind_value(description_dict, field_key).props('outlined dense').classes(
        'w-full manage-q-campo input-descricao-imagem'
    ).style('width: 100%; box-sizing: border-box; margin-top: 4px;')


def render_image_copyright_input(copyright_dict, field_key):
    # campo para informar os direitos autorais da imagem
    ui.input(
        placeholder='Direitos autorais (opcional)',
    ).bind_value(copyright_dict, field_key).props('outlined dense').classes(
        'w-full manage-q-campo input-direitos-imagem'
    ).style('width: 100%; box-sizing: border-box; margin-top: 4px;')


def text_field_style():
    return (
        f'min-height: {TEXT_FIELD_HEIGHT}px; height: {TEXT_FIELD_HEIGHT}px; '
        'box-sizing: border-box; resize: none;'
    )


def question_filters_body_style():
    # estilo da caixa de filtros do banco (com borda accent)
    return (
        f'display: flex; flex-direction: column; gap: {cps.BLOCK_GAP}px; '
        f'width: 100%; padding: 18px; box-sizing: border-box; '
        f'border-radius: 10px; background-color: {cps.COLOR_NEUTRAL_BG}; '
        f'border: 2px solid {cps.COLOR_ACCENT}; '
        'box-shadow: 0 2px 8px rgba(0, 92, 109, 0.08);'
    )


def card_style():
    return (
        f'background: {cps.COLOR_WHITE}; '
        'border-radius: clamp(10px, 1.2vh, 14px); '
        'padding: clamp(16px, 2vh, 24px); '
        'width: 100%; '
        'box-sizing: border-box; '
        'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
        'border: 1px solid rgba(0, 92, 109, 0.10);'
    )


def infer_api_type(row):
    tipo_api = row.get('tipo_api')
    if tipo_api in ('multipla', 'associacao'):
        return tipo_api
    tipo = (row.get('tipo') or '').casefold()
    if 'multipla' in tipo or 'múltipla' in tipo:
        return 'multipla'
    if 'associacao' in tipo or 'associação' in tipo or 'associa' in tipo:
        return 'associacao'
    return None


def parse_id_type_from_key(key):
    if not key:
        return None
    parts = str(key).split('-')
    if len(parts) < 2 or not parts[1].isdigit():
        return None
    prefix = parts[0]
    if prefix == 'm':
        return int(parts[1]), 'multipla'
    if prefix == 'a':
        return int(parts[1]), 'associacao'
    return None


def get_empty_table_message(search, empty_type, messages):
    if search:
        from src.shared.constants import EMPTY_SEARCH_MESSAGE
        return EMPTY_SEARCH_MESSAGE
    return messages[empty_type]


def find_multiple_choice_issues(summary, detail):
    issues = []
    if not (detail.get('enunciado') or summary.get('enunciado', '')).strip():
        issues.append('Enunciado vazio ou incompleto')
    if summary.get('categoria') in (None, '', '—'):
        issues.append('Categoria não definida')
    if summary.get('dificuldade') in (None, '', '—'):
        issues.append('Dificuldade não definida')
    opcoes = detail.get('opcoes') or []
    if len([t for t in opcoes if (t or '').strip()]) < len(CHOICE_LETTERS):
        issues.append('Alternativas insuficientes')
    correct = detail.get('correta', '')
    if not correct or correct not in CHOICE_LETTERS:
        issues.append('Alternativa correta não selecionada')
    texts = [t.strip().lower() for t in opcoes if t and t.strip()]
    if len(texts) != len(set(texts)):
        issues.append('Alternativas repetidas')
    return issues


def find_association_issues(summary, detail):
    issues = []
    if summary.get('categoria') in (None, '', '—'):
        issues.append('Categoria não definida')
    if summary.get('dificuldade') in (None, '', '—'):
        issues.append('Dificuldade não definida')
    pairs = detail.get('pares') or []
    if not pairs:
        issues.append('Par de associação incompleto')
    for par in pairs:
        if not par.get('termo', '').strip() or not par.get('definicao', '').strip():
            issues.append('Par de associação incompleto')
            break
    return issues
