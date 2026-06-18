import asyncio
import inspect

from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.panel_styles import inject_manage_panel_css
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared.filter_dialog import create_filter_dialog
from src.shared.search_filter_bar import FILTER_CLASSES_PT, build_search_filter_bar
from src.shared import pagination as pag
from src.shared.panel_controls import (
    FILTER_BUTTON_STYLE,
    apply_tab_button_style,
    create_new_button,
    create_tab_button,
)
from src.shared.table_slots import SLOT_ACTIONS_TASK, SLOT_STATUS, slot_actions
from src.shared.manage_question_common import (
    CHOICE_LETTERS,
    DIFFICULTIES,
    association_image_copyright_key,
    association_image_description_key,
    empty_association_pair,
    empty_mc_image_copyrights,
    empty_mc_image_descriptions,
    find_association_issues,
    find_multiple_choice_issues,
    infer_api_type,
    parse_id_type_from_key,
    render_image_copyright_input,
    render_image_description_input,
)
from src.shared.table_utils import bind_table_event, get_table_row

# filtros de status das tarefas
TASK_STATUS_FILTERS = ['Todas', 'Enviada', 'Encerrada']

# opcoes de abas no topo
TAB_OPTIONS = ['Banco de questões', 'Tarefas', 'Questões com problema']
TAB_ICONS = {
    'Banco de questões': 'fa-database',
    'Tarefas': 'fa-clipboard-list',
    'Questões com problema': 'fa-triangle-exclamation',
}

# mensagens da tabela vazia
EMPTY_TABLE_MESSAGES = {
    'questions': 'Nenhuma questão cadastrada.',
    'problems': 'Nenhuma questão com problema encontrada.',
    'tasks': 'Nenhuma tarefa encontrada.',
}
EMPTY_SEARCH_MESSAGE = 'Nenhum resultado encontrado para a pesquisa.'


# tamanhos e espacamentos da pagina
section_gap = cps.SECTION_GAP
page_width = cps.PAGE_WIDTH
text_field_height = 96
option_row_height = 40
image_slot_width = 96
text_field_style = (
    f'min-height: {text_field_height}px; height: {text_field_height}px; '
    'box-sizing: border-box; resize: none;'
)

SEARCH_PLACEHOLDERS = {
    'Banco de questões': 'Pesquisar questão...',
    'Tarefas': 'Pesquisar tarefa...',
    'Questões com problema': 'Pesquisar questão...',
}

CARD_STYLE = (
    f'background: {cps.COLOR_WHITE}; '
    'border-radius: clamp(10px, 1.2vh, 14px); '
    'padding: clamp(16px, 2vh, 24px); '
    'width: 100%; '
    'box-sizing: border-box; '
    'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
    'border: 1px solid rgba(0, 92, 109, 0.10);'
)

toggle_button_base_style = FILTER_BUTTON_STYLE
SLOT_ACTIONS = slot_actions('highlighted')


def resolve_table_question(row, questions):
    if not isinstance(row, dict):
        raise Exception('Questão inválida')

    if row.get('id') is not None:
        tipo_api = row.get('tipo_api') or infer_api_type(row)
        if tipo_api in ('multipla', 'associacao'):
            return {**row, 'id': int(row['id']), 'tipo_api': tipo_api}

    key = row.get('_key')
    if key:
        for question in questions:
            if question.get('_key') == key:
                return question

    question_id = row.get('id')
    tipo_api = row.get('tipo_api') or infer_api_type(row)
    if question_id is None and key:
        parsed = parse_id_type_from_key(key)
        if parsed:
            question_id, tipo_api = parsed

    if question_id is not None and tipo_api:
        question_id = int(question_id)
        for question in questions:
            if question.get('id') == question_id and question.get('tipo_api') == tipo_api:
                return question
        return {**row, 'id': question_id, 'tipo_api': tipo_api}

    raise Exception('Questão não encontrada na lista. Atualize a página e tente novamente.')



def bank_filters_active(state):
    return bool(
        state.get('bank_search')
        or state.get('category_filter') != 'Todas as categorias'
        or state.get('type_filter') != 'Todos os tipos'
        or state.get('difficulty_filter') != 'Todas as dificuldades'
    )


def count_bank_filters(state):
    total = 0
    if state.get('category_filter') != 'Todas as categorias':
        total += 1
    if state.get('type_filter') != 'Todos os tipos':
        total += 1
    if state.get('difficulty_filter') != 'Todas as dificuldades':
        total += 1
    return total


def count_task_filters(tasks_filter_state):
    total = 0
    if tasks_filter_state.get('status_filter') != 'Todas':
        total += 1
    if tasks_filter_state.get('teacher') != 'Todos os professores':
        total += 1
    if tasks_filter_state.get('class_name') != 'Todas as turmas':
        total += 1
    return total


def count_problem_filters(state):
    return 1 if state.get('problem_filter') != 'Todos os problemas' else 0


PROBLEM_FILTER_OPTIONS = [
    'Todos os problemas',
    'Alternativa correta não selecionada',
    'Enunciado vazio ou incompleto',
    'Par de associação incompleto',
    'Categoria não definida',
    'Alternativas insuficientes',
    'Alternativas repetidas',
]


def problem_filters_active(state):
    return bool(
        state.get('problem_search')
        or state.get('problem_filter') != 'Todos os problemas'
    )


def task_filters_active(tasks_filter_state):
    return bool(
        tasks_filter_state.get('search')
        or tasks_filter_state.get('status_filter') != 'Todas'
        or tasks_filter_state.get('teacher') != 'Todos os professores'
        or tasks_filter_state.get('class_name') != 'Todas as turmas'
    )


def empty_table_message(filters_active, list_empty, table_type):
    if filters_active or not list_empty:
        return EMPTY_SEARCH_MESSAGE
    return EMPTY_TABLE_MESSAGES[table_type]


def set_empty_table_message(table, filters_active, list_empty, table_type):
    table.props(f'no-data-label="{empty_table_message(filters_active, list_empty, table_type)}"')


def prepare_question_rows(rows, editing):
    editing_id = editing['id'] if editing else None
    return [
        {
            **question,
            'ativo': question.get('status') == 'Ativa',
            'highlighted': editing_id is not None and question.get('id') == editing_id,
        }
        for question in rows
    ]


def get_correct_letter(detail):
    opcoes = detail.get('opcoes') or []
    correct = (detail.get('correta') or '').strip()
    if correct in CHOICE_LETTERS:
        index = CHOICE_LETTERS.index(correct)
        if index < len(opcoes) and opcoes[index]:
            return correct
    for i, text in enumerate(opcoes):
        if text == correct and i < len(CHOICE_LETTERS):
            return CHOICE_LETTERS[i]
    return None


def build_options_dict(option_inputs):
    options = {}
    for letter in CHOICE_LETTERS:
        text = option_inputs[letter].value.strip()
        if text:
            options[letter] = text
    return options


def field_label(text):
    ui.label(text).style(cps.title_style(4, color=cps.COLOR_BLUE))


def field_hint(text):
    ui.label(text).style(
        cps.body_style(16, 400, extra='line-height: 1.45; margin: 0;')
    )


def toggle_button_style(selected):
    if selected:
        return (
            f'{toggle_button_base_style} '
            f'background-color: {cps.COLOR_BLUE} !important; color: {cps.COLOR_WHITE} !important; '
            f'border: 2px solid {cps.COLOR_BLUE} !important;'
        )
    return (
        f'{toggle_button_base_style} '
        f'background-color: {cps.COLOR_WHITE} !important; color: {cps.COLOR_BLUE} !important; '
        f'border: 2px solid {cps.COLOR_BLUE} !important;'
    )



@ui.page('/manage_question_coordinator')
async def manage_questions_coordinator_page():
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    # estado da pagina
    state = {
        'question_type': None,
        'correct_letter': None,
        'difficulty': None,
        'hint_remove_two': False,
        'hint_text_enabled': False,
        'hint_text': '',
        'themes': [],
        'theme_by_name': {},
        'scores': {'Fácil': 10, 'Médio': 20, 'Difícil': 30},
        'times': {'Fácil': 60, 'Médio': 45, 'Difícil': 30},
        'editing': None,
        'questions': [],
        'problem_questions': [],
        'tasks': [],
        'tab': 'Banco de questões',
        'bank_search': '',
        'category_filter': 'Todas as categorias',
        'type_filter': 'Todos os tipos',
        'difficulty_filter': 'Todas as dificuldades',
        'page': {'bank': 1, 'tasks': 1, 'problems': 1},
        'problem_search': '',
        'problem_filter': 'Todos os problemas',
        'on_type_change': None,
        'on_clear_pairs': None,
    }
    tasks_filter_state = {'status_filter': 'Todas', 'teacher': 'Todos os professores', 'class_name': 'Todas as turmas'}
    tab_buttons = {}
    category_filter_select = None
    type_filter_select = None
    difficulty_filter_select = None
    task_status_filter_select = None
    teacher_filter_select = None
    class_filter_select = None
    problem_filter_select = None
    btn_clear_bank_filters = None
    btn_clear_task_filterss = None
    btn_clear_problem_filterss = None
    option_buttons = {}
    type_buttons = {}
    difficulty_buttons = {}
    option_inputs = {}
    association_pair = empty_association_pair()
    mc_images = {'enunciado': '', **{letra: '' for letra in CHOICE_LETTERS}}
    mc_image_descriptions = empty_mc_image_descriptions()
    mc_image_copyrights = empty_mc_image_copyrights()
    option_image_refreshers = {}

    def clear_mc_images():
        mc_images['enunciado'] = ''
        mc_image_descriptions['enunciado'] = ''
        mc_image_copyrights['enunciado'] = ''
        for letter in CHOICE_LETTERS:
            mc_images[letter] = ''
            mc_image_descriptions[letter] = ''
            mc_image_copyrights[letter] = ''

    async def upload_pair_image(event, field):
        try:
            association_pair[field] = await cps.salvar_imagem_upload(event)
            if state['on_clear_pairs']:
                state['on_clear_pairs']()
            ui.notify('Imagem adicionada', color='positive')
        except Exception as error:
            ui.notify(f'Erro ao enviar imagem: {error}', color='negative')

    def remove_pair_image(field):
        association_pair[field] = ''
        desc_key = association_image_description_key(field)
        copyright_key = association_image_copyright_key(field)
        association_pair[desc_key] = ''
        association_pair[copyright_key] = ''
        if state['on_clear_pairs']:
            state['on_clear_pairs']()

    def render_pair_image_field(field):
        with ui.column().classes('shrink-0').style('gap: 4px;'):
            render_image_dict_field(
                association_pair,
                field,
                lambda: state['on_clear_pairs']() if state.get('on_clear_pairs') else None,
                height=option_row_height,
                width=option_row_height,
                description_target=association_pair,
                description_field=association_image_description_key(field),
                copyright_target=association_pair,
                copyright_field=association_image_copyright_key(field),
            )
            render_image_description_input(
                association_pair,
                association_image_description_key(field),
            )
            render_image_copyright_input(
                association_pair,
                association_image_copyright_key(field),
            )

    def render_image_dict_field(
        target,
        field,
        on_refresh=None,
        height=option_row_height,
        width=option_row_height,
        full_width=False,
        description_target=None,
        description_field=None,
        copyright_target=None,
        copyright_field=None,
    ):
        if target.get(field):
            classes = 'slot-imagem-form'
            if full_width:
                classes += ' slot-imagem-enunciado w-full'
                box_style = (
                    f'width: 100%; height: {height}px; '
                    f'border: 2px solid {cps.COLOR_BLUE}; border-radius: 8px; '
                    'display: flex; align-items: center; justify-content: center; '
                    'overflow: hidden; position: relative; '
                    f'background: {cps.COLOR_WHITE}; box-sizing: border-box;'
                )
            else:
                classes += ' shrink-0'
                box_style = (
                    f'width: {width}px; min-width: {width}px; height: {height}px; '
                    f'border: 2px solid {cps.COLOR_BLUE}; border-radius: 8px; '
                    'display: flex; align-items: center; justify-content: center; '
                    'overflow: hidden; position: relative; '
                    f'background: {cps.COLOR_WHITE}; box-sizing: border-box;'
                )
            with ui.element('div').classes(classes).style(box_style):
                ui.image(cps.image_url(target[field])).style(
                    'width: 100%; height: 100%; object-fit: cover; '
                    'position: absolute; inset: 0; border-radius: 6px;'
                )
                ui.button(
                    icon='close',
                    on_click=lambda c=field, cb=on_refresh, dt=description_target, df=description_field, ct=copyright_target, cf=copyright_field: (
                        target.__setitem__(c, ''),
                        dt.__setitem__(df, '') if dt is not None and df else None,
                        ct.__setitem__(cf, '') if ct is not None and cf else None,
                        cb() if cb else None,
                    ),
                ).props('flat dense round size=xs').style(
                    f'color: {cps.COLOR_RED}; position: absolute; top: 2px; right: 2px; '
                    'min-width: 22px; min-height: 22px; z-index: 1; '
                    f'background: {cps.COLOR_WHITE};'
                )
            return

        upload = ui.upload(
            on_upload=lambda e, c=field: upload_dict_image(e, target, c, on_refresh),
            auto_upload=True,
        ).props('accept="image/*" max-files=1').classes('upload-imagem-oculto').style(
            'position: fixed; left: -10000px; top: -10000px; '
            'width: 1px; height: 1px; overflow: hidden; opacity: 0;'
        )

        def open_image_picker():
            upload.run_method('pickFiles')

        classes = 'slot-imagem-form'
        if full_width:
            classes += ' slot-imagem-enunciado w-full'
            box_style = (
                f'width: 100%; height: {height}px; '
                f'border: 2px solid {cps.COLOR_BLUE}; border-radius: 8px; '
                'display: flex; align-items: center; justify-content: center; '
                'overflow: hidden; position: relative; '
                f'background: {cps.COLOR_WHITE}; box-sizing: border-box;'
            )
            btn_style = (
                f'width: 100%; min-height: {height}px; height: {height}px; '
                'border: none !important; box-shadow: none !important; '
                f'color: {cps.COLOR_BLUE} !important; '
                f'background: transparent !important; '
                'text-transform: none; box-sizing: border-box;'
            )
        else:
            classes += ' shrink-0'
            box_style = (
                f'width: {width}px; min-width: {width}px; height: {height}px; '
                f'border: 2px solid {cps.COLOR_BLUE}; border-radius: 8px; '
                'display: flex; align-items: center; justify-content: center; '
                'overflow: hidden; position: relative; '
                f'background: {cps.COLOR_WHITE}; box-sizing: border-box;'
            )
            btn_style = (
                f'width: {width}px; height: {height}px; min-width: unset; '
                f'color: {cps.COLOR_BLUE} !important; '
                f'background: transparent !important; padding: 0;'
            )

        with ui.element('div').classes(classes).style(box_style):
            if full_width:
                with ui.button(on_click=open_image_picker).props(
                    'flat no-caps'
                ).classes('w-full btn-upload-imagem-enunciado').style(btn_style):
                    with ui.row().classes('items-center justify-center w-full').style('gap: 8px;'):
                        ui.element('i').classes('fa-solid fa-image').style(
                            f'font-size: 18px; color: {cps.COLOR_BLUE};'
                        )
                        ui.label('Adicionar imagem').style(
                            cps.body_style(16, 500, cps.COLOR_BLUE)
                        )
            else:
                ui.button(
                    icon='image',
                    on_click=open_image_picker,
                ).props('flat dense').style(btn_style)

    async def upload_dict_image(event, target, field, on_refresh=None):
        try:
            target[field] = await cps.salvar_imagem_upload(event)
            if on_refresh:
                on_refresh()
            ui.notify('Imagem adicionada', color='positive')
        except Exception as error:
            ui.notify(f'Erro ao enviar imagem: {error}', color='negative')

    def clear_association_pair():
        association_pair.clear()
        association_pair.update(empty_association_pair())
        if state['on_clear_pairs']:
            state['on_clear_pairs']()

    def get_page_token():
        return session_token or api_client.obter_token()

    def get_category_names():
        return [t['nome'] for t in state['themes']]

    def get_theme_id_by_name(name):
        return state['theme_by_name'].get(name)

    def update_category_selects(selected=None):
        categories = get_category_names()
        if categories:
            if selected and selected in categories:
                value = selected
            elif category_select.value in categories:
                value = category_select.value
            else:
                value = categories[0]
            category_select.set_options(categories, value=value)
        else:
            category_select.set_options([], value=None)
        category_filter_select.set_options(['Todas as categorias'] + categories)

    def apply_selected_button_style(button, selected):
        button.style(toggle_button_style(selected))

    def option_letter_button_style(selected):
        return (
            f'{toggle_button_style(selected)} '
            f'min-width: {option_row_height}px; '
            f'width: {option_row_height}px; '
            f'height: {option_row_height}px; '
            'padding: 0; box-sizing: border-box;'
        )

    def update_option_buttons():
        for letter, button in option_buttons.items():
            button.style(option_letter_button_style(letter == state['correct_letter']))

    def click_option_letter(letter):
        state['correct_letter'] = letter if state['correct_letter'] != letter else None
        update_option_buttons()

    def update_type_buttons():
        for q_type, button in type_buttons.items():
            apply_selected_button_style(button, q_type == state['question_type'])

    def select_question_type(question_type):
        state['question_type'] = question_type
        if question_type == 'associacao':
            state['hint_remove_two'] = False
            state['hint_text_enabled'] = False
        if not state.get('editing') and get_category_names() and not category_select.value:
            category_select.set_value(get_category_names()[0])
        update_type_buttons()
        hint_section.refresh()
        difficulty_config.refresh()
        if state['on_type_change']:
            state['on_type_change']()

    def update_difficulty_buttons():
        for diff_level, button in difficulty_buttons.items():
            apply_selected_button_style(button, diff_level == state['difficulty'])

    def select_difficulty(level):
        state['difficulty'] = level
        update_difficulty_buttons()
        difficulty_config.refresh()

    async def add_category():
        nome = (new_category_input.value or '').strip()
        if not nome:
            ui.notify('Digite o nome da categoria', color='warning')
            return
        if nome in get_category_names():
            ui.notify('Categoria já existe', color='warning')
            return
        try:
            tema = await api_client.criar_tema_async({'nome': nome}, get_page_token())
            new_category_input.set_value('')
            state['themes'].append(tema)
            state['themes'].sort(key=lambda item: item['nome'].casefold())
            state['theme_by_name'][tema['nome']] = tema['id']
            update_category_selects(selected=tema['nome'])
            ui.notify(f'Categoria "{nome}" adicionada', color='positive')
        except Exception as error:
            show_error(error)

    def toggle_remove_hint():
        state['hint_remove_two'] = not state['hint_remove_two']
        hint_section.refresh()

    def toggle_text_hint():
        state['hint_text_enabled'] = not state['hint_text_enabled']
        if not state['hint_text_enabled']:
            state['hint_text'] = ''
        hint_section.refresh()

    def filter_bank_questions():
        rows = state['questions']
        search = state['bank_search'].lower()
        if search:
            rows = [
                q for q in rows
                if search in q.get('enunciado', '').lower()
                or search in q.get('categoria', '').lower()
                or search in q.get('professor', '').lower()
            ]
        if state['category_filter'] != 'Todas as categorias':
            rows = [q for q in rows if q.get('categoria') == state['category_filter']]
        if state['type_filter'] == 'Múltipla escolha':
            rows = [q for q in rows if q.get('tipo_api') == 'multipla']
        elif state['type_filter'] == 'Associação':
            rows = [q for q in rows if q.get('tipo_api') == 'associacao']
        if state['difficulty_filter'] != 'Todas as dificuldades':
            rows = [q for q in rows if q.get('dificuldade') == state['difficulty_filter']]
        return rows

    def filter_problem_questions():
        rows = state['problem_questions']
        search = state['problem_search'].lower()
        if search:
            rows = [
                q for q in rows
                if search in q.get('enunciado', '').lower()
                or search in q.get('problema', '').lower()
            ]
        if state['problem_filter'] != 'Todos os problemas':
            rows = [q for q in rows if q.get('problema') == state['problem_filter']]
        return rows

    def filter_tasks():
        tasks = state['tasks']
        if tasks_filter_state['status_filter'] != 'Todas':
            tasks = [t for t in tasks if t['status'] == tasks_filter_state['status_filter']]
        if tasks_filter_state['teacher'] != 'Todos os professores':
            tasks = [t for t in tasks if t.get('professor') == tasks_filter_state['teacher']]
        if tasks_filter_state['class_name'] != 'Todas as turmas':
            tasks = [t for t in tasks if t['turma'] == tasks_filter_state['class_name']]
        search = tasks_filter_state.get('search', '').lower()
        if search:
            tasks = [t for t in tasks if search in t.get('titulo', '').lower()]
        return tasks

    pagination_areas = {}

    def go_to_page(page_type, page_number):
        state['page'][page_type] = page_number
        if page_type == 'bank':
            update_bank_table()
        elif page_type == 'tasks':
            update_tasks_table()
        else:
            update_problems_table()

    def update_pagination(area, page_type, total_items):
        area.clear()
        total_pages = pag.get_total_pages(total_items)
        current_page = min(state['page'][page_type], total_pages)
        state['page'][page_type] = current_page
        if total_pages <= 1:
            return
        with area:
            for page_number in range(1, total_pages + 1):
                selected = page_number == current_page
                botao = ui.button(
                    str(page_number),
                    on_click=lambda n=page_number, t=page_type: go_to_page(t, n),
                ).props('flat no-caps unelevated').classes(
                    'btn-pagina btn-pagina-ativa' if selected else 'btn-pagina'
                )
                botao.style(pag.page_button_style(selected))

    def update_bank_table():
        rows = filter_bank_questions()
        bank_table.rows = prepare_question_rows(
            pag.paginate_rows(rows, state['page']['bank']),
            state.get('editing'),
        )
        set_empty_table_message(
            bank_table,
            bank_filters_active(state),
            not state['questions'],
            'questions',
        )
        update_pagination(pagination_areas['bank'], 'bank', len(rows))

    def update_problems_table():
        rows = filter_problem_questions()
        problems_table.rows = prepare_question_rows(
            pag.paginate_rows(rows, state['page']['problems']),
            state.get('editing'),
        )
        set_empty_table_message(
            problems_table,
            problem_filters_active(state),
            not state['problem_questions'],
            'problems',
        )
        update_pagination(pagination_areas['problems'], 'problems', len(rows))

    def format_task_rows():
        rows = []
        for task in filter_tasks():
            pct = round(task['enviados'] / task['total'] * 100) if task['total'] else 0
            rows.append({
                **task,
                'tema_label': task.get('tema') or '—',
                'entrega': f"{task['enviados']}/{task['total']} ({pct}%)",
            })
        return rows

    def update_tasks_table():
        rows = format_task_rows()
        tasks_table.rows = pag.paginate_rows(rows, state['page']['tasks'])
        set_empty_table_message(
            tasks_table,
            task_filters_active(tasks_filter_state),
            not state['tasks'],
            'tasks',
        )
        update_pagination(pagination_areas['tasks'], 'tasks', len(rows))

    async def detect_question_issues(token, mc_list, association_list):
        issues = []
        counter = {'value': 0}

        def register_issue(item):
            counter['value'] += 1
            item['_key'] = f"{item['tipo_api'][0]}-{item['id']}-{counter['value']}"
            issues.append(item)

        async def check_multiple_choice(summary):
            try:
                detail = await api_client.buscar_multipla_async(summary['id'], token)
            except Exception:
                return
            for msg in find_multiple_choice_issues(summary, detail):
                register_issue({
                    'id': summary['id'],
                    'tipo_api': 'multipla',
                    'enunciado': summary.get('enunciado', ''),
                    'professor': summary.get('professor', '—'),
                    'categoria': summary.get('categoria', '—'),
                    'tipo': summary.get('tipo', 'Múltipla escolha'),
                    'problema': msg,
                })

        async def check_association(summary):
            try:
                detail = await api_client.buscar_associacao_async(summary['id'], token)
            except Exception:
                return
            for msg in find_association_issues(summary, detail):
                register_issue({
                    'id': summary['id'],
                    'tipo_api': 'associacao',
                    'enunciado': summary.get('enunciado', ''),
                    'professor': summary.get('professor', '—'),
                    'categoria': summary.get('categoria', '—'),
                    'tipo': summary.get('tipo', 'Associação'),
                    'problema': msg,
                })

        await asyncio.gather(
            *[check_multiple_choice(q) for q in mc_list],
            *[check_association(q) for q in association_list],
            return_exceptions=True,
        )
        return issues

    async def load_api_data(label, coroutine, default):
        try:
            return await coroutine
        except Exception as error:
            show_error(f'{label}: {error}')
            return default

    async def load_data():
        try:
            token = get_page_token()
            if not token:
                raise Exception('Faça login novamente')

            themes, mc_list, association_list, tasks = await asyncio.gather(
                load_api_data('Temas', api_client.listar_temas_async(token), []),
                load_api_data('Questões de múltipla escolha', api_client.listar_multipla_async(token), []),
                load_api_data('Questões de associação', api_client.listar_associacao_async(token), []),
                load_api_data('Tarefas', api_client.listar_tarefas_professor_async(token), []),
            )

            state['themes'] = themes or []
            state['theme_by_name'] = {t['nome']: t['id'] for t in state['themes']}

            questions = []
            for q in mc_list or []:
                questions.append({
                    **q,
                    'tipo_api': 'multipla',
                    '_key': f"m-{q['id']}",
                })
            for q in association_list or []:
                questions.append({
                    **q,
                    'tipo_api': 'associacao',
                    '_key': f"a-{q['id']}",
                })
            state['questions'] = questions
            state['tasks'] = [{**t, '_key': f"t-{t['id']}"} for t in (tasks or [])]

            update_bank_table()
            update_tasks_table()

            try:
                state['problem_questions'] = await detect_question_issues(
                    token, mc_list or [], association_list or []
                )
            except Exception as error:
                show_error(f'Problemas nas questões: {error}')
                state['problem_questions'] = []

            categories = get_category_names()
            update_category_selects()

            professores = sorted({t.get('professor', '—') for t in state['tasks'] if t.get('professor')})
            turmas = sorted({t['turma'] for t in state['tasks'] if t.get('turma')})
            if teacher_filter_select:
                teacher_filter_select.set_options(['Todos os professores'] + professores)
            if class_filter_select:
                class_filter_select.set_options(['Todas as turmas'] + turmas)

            update_problems_table()
            update_filter_ui()
        except Exception as error:
            show_error(error)

    def set_form_category(name):
        if not name or name == '—':
            return
        opcoes = list(get_category_names())
        if name not in opcoes:
            opcoes.append(name)
        category_select.set_options(opcoes, value=name)

    def ensure_question_visible_in_bank(question_id, api_type):
        if not question_id:
            return
        if search_input:
            search_input.set_value('')
        state['bank_search'] = ''
        filtered_rows = filter_bank_questions()
        if not any(
            q.get('id') == question_id and q.get('tipo_api') == api_type for q in filtered_rows
        ):
            clear_bank_filters()
            filtered_rows = filter_bank_questions()
        for index, question in enumerate(filtered_rows):
            if question.get('id') == question_id and question.get('tipo_api') == api_type:
                state['page']['bank'] = (index // ITEMS_PER_PAGE) + 1
                break
        update_bank_table()

    def clear_form_fields():
        state['correct_letter'] = None
        state['difficulty'] = None
        state['hint_remove_two'] = False
        state['hint_text_enabled'] = False
        state['hint_text'] = ''
        state['question_type'] = None
        statement_input.set_value('')
        mc_explanation_input.set_value('')
        association_explanation_input.set_value('')
        for letter in CHOICE_LETTERS:
            option_inputs[letter].set_value('')
        clear_association_pair()
        clear_mc_images()
        if state.get('on_refresh_mc_images'):
            state['on_refresh_mc_images']()
        for refresh in option_image_refreshers.values():
            refresh()
        update_type_buttons()
        if state['on_type_change']:
            state['on_type_change']()
        update_option_buttons()
        update_difficulty_buttons()
        hint_section.refresh()
        difficulty_config.refresh()

    def clear_form():
        clear_form_fields()
        state['editing'] = None
        dialog_title.set_text('Adicionar pergunta')

    async def fill_edit_form(question):
        clear_form_fields()
        token = get_page_token()
        question_id = int(question['id'])
        api_type = question['tipo_api']
        state['editing'] = {'id': question_id, 'tipo_api': api_type}
        dialog_title.set_text('Editar pergunta')

        if api_type == 'multipla':
            detail = await api_client.buscar_multipla_async(question_id, token)
            select_question_type('multipla_escolha')
            statement_input.set_value(detail['enunciado'])
            set_form_category(detail.get('categoria'))
            dica = detail.get('dica') or ''
            state['hint_text_enabled'] = bool(dica.strip())
            state['hint_text'] = dica
            mc_explanation_input.set_value(detail.get('explicacao') or '')
            opcoes = detail.get('opcoes') or []
            for i, letter in enumerate(CHOICE_LETTERS):
                option_inputs[letter].set_value(opcoes[i] if i < len(opcoes) else '')
            state['correct_letter'] = get_correct_letter(detail)
            clear_mc_images()
            mc_images['enunciado'] = detail.get('imagem_enunciado') or ''
            mc_image_descriptions['enunciado'] = detail.get('descricao_imagem_enunciado') or ''
            mc_image_copyrights['enunciado'] = detail.get('direitos_imagem_enunciado') or ''
            imagens_lista = detail.get('imagens_opcoes') or []
            descricoes_lista = detail.get('descricoes_imagens_opcoes') or []
            direitos_lista = detail.get('direitos_imagens_opcoes') or []
            for i, letter in enumerate(CHOICE_LETTERS):
                mc_images[letter] = imagens_lista[i] if i < len(imagens_lista) else ''
                mc_image_descriptions[letter] = (
                    descricoes_lista[i] if i < len(descricoes_lista) else ''
                )
                mc_image_copyrights[letter] = (
                    direitos_lista[i] if i < len(direitos_lista) else ''
                )
            if state.get('on_refresh_mc_images'):
                state['on_refresh_mc_images']()
            for refresh in option_image_refreshers.values():
                refresh()
            update_option_buttons()
            hint_section.refresh()
        else:
            detail = await api_client.buscar_associacao_async(question_id, token)
            select_question_type('associacao')
            set_form_category(detail.get('categoria'))
            association_explanation_input.set_value(detail.get('explicacao') or '')
            association_pair.clear()
            par = (detail.get('pares') or [{}])[0]
            association_pair.update({
                'termo': par.get('termo', ''),
                'definicao': par.get('definicao', ''),
                'imagem_termo': par.get('imagem_termo') or '',
                'descricao_imagem_termo': par.get('descricao_imagem_termo') or '',
                'direitos_imagem_termo': par.get('direitos_imagem_termo') or '',
                'imagem_definicao': par.get('imagem_definicao') or '',
                'descricao_imagem_definicao': par.get('descricao_imagem_definicao') or '',
                'direitos_imagem_definicao': par.get('direitos_imagem_definicao') or '',
            })
            association_pairs.refresh()

        dific = detail.get('dificuldade')
        if dific and dific != '—':
            select_difficulty(dific)
            if detail.get('pontuacao') is not None:
                state['scores'][dific] = detail['pontuacao']
            if detail.get('tempo') is not None:
                state['times'][dific] = detail['tempo']
            difficulty_config.refresh()

    def resolve_question_action(row):
        for source in (state['questions'], state.get('problem_questions', [])):
            try:
                return resolve_table_question(row, source)
            except Exception:
                continue
        parsed = parse_id_type_from_key((row or {}).get('_key'))
        if parsed:
            question_id, api_type = parsed
            return {'id': question_id, 'tipo_api': api_type}
        raise Exception('Questão não encontrada na lista. Atualize a página e tente novamente.')

    async def edit_question(row):
        try:
            question = resolve_question_action(row)
            await fill_edit_form(question)
            question_dialog.open()
            update_bank_table()
            update_problems_table()
        except Exception as error:
            show_error(error)

    async def toggle_question_status(row):
        try:
            question = resolve_question_action(row)
            token = get_page_token()
            if question['tipo_api'] == 'multipla':
                await api_client.alternar_status_multipla_async(question['id'], token)
            else:
                await api_client.alternar_status_associacao_async(question['id'], token)
            await load_data()
            ui.notify('Status da questão atualizado', color='positive')
        except Exception as error:
            show_error(error)

    async def delete_question(row):
        try:
            question = resolve_question_action(row)
            token = get_page_token()
            question_id = int(question['id'])
            api_type = question.get('tipo_api') or infer_api_type(question)
            if not api_type:
                ui.notify('Não foi possível identificar o tipo da questão', color='warning')
                return
            if api_type == 'multipla':
                await api_client.excluir_multipla_async(question_id, token)
            else:
                await api_client.excluir_associacao_async(question_id, token)
            editing = state.get('editing')
            if (
                editing
                and editing.get('id') == question_id
                and editing.get('tipo_api') == api_type
            ):
                clear_form()
            await load_data()
            ui.notify('Questão excluída', color='positive')
        except Exception as error:
            show_error(error)

    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_manage_panel_css(page_width)


    # dialog para adicionar ou editar questao
    with ui.dialog().props('no-refocus') as question_dialog, ui.element('div').classes('dialog-questao-card').style(
        f'{cps.card_style()} max-width: 720px; width: 100%; '
        'max-height: 90vh; overflow-y: auto; display: flex; flex-direction: column; '
        f'gap: {cps.BLOCK_GAP}px;'
    ):
        with ui.column().classes('w-full').style('gap: 6px;'):
            dialog_title = ui.label('Adicionar pergunta').style(cps.title_style(3))
            ui.label(
                'Crie uma nova questão ou edite uma existente.'
            ).style(cps.body_style(16, 400))

        with ui.column().classes('w-full dialog-questao-form'):
            with ui.column().classes('w-full secao-dialog-campo'):
                field_label('Tipo de pergunta')
                field_hint(
                    'Múltipla escolha: uma alternativa correta. '
                    'Associação: termo e definição.'
                )
                with ui.row().classes('w-full linha-tipo-pergunta'):
                    for rotulo, valor in [('Múltipla escolha', 'multipla_escolha'), ('Associação', 'associacao')]:
                        botao = ui.button(rotulo, on_click=lambda v=valor: select_question_type(v)).props(
                            'no-caps'
                        ).classes('btn-tipo-pergunta')
                        type_buttons[valor] = botao
                    update_type_buttons()

            with ui.column().classes('w-full').style(f'gap: {section_gap}px;') as secao_conteudo:
                secao_conteudo.set_visibility(False)

                with ui.column().classes('w-full secao-dialog-campo') as secao_enunciado:
                    field_label('Enunciado')
                    field_hint(
                        'Texto da pergunta. Imagem opcional no botão abaixo '
                        '(com descrição e direitos autorais).'
                    )
                    with ui.element('div').classes('linha-enunciado conteudo-secao'):
                        statement_input = ui.textarea(
                            placeholder='Ex.: Qual é a capital do state de São Paulo?',
                        ).props('outlined dense').classes(
                            'w-full manage-q-campo campo-texto-alto'
                        ).style(text_field_style)

                        with ui.element('div').classes('linha-imagem-enunciado w-full'):
                            @ui.refreshable
                            def statement_image_ui():
                                render_image_dict_field(
                                    mc_images,
                                    'enunciado',
                                    statement_image_ui.refresh,
                                    height=option_row_height,
                                    full_width=True,
                                    description_target=mc_image_descriptions,
                                    description_field='enunciado',
                                    copyright_target=mc_image_copyrights,
                                    copyright_field='enunciado',
                                )
                                render_image_description_input(mc_image_descriptions, 'enunciado')
                                render_image_copyright_input(mc_image_copyrights, 'enunciado')

                            statement_image_ui()
                        state['on_refresh_mc_images'] = statement_image_ui.refresh

                with ui.column().classes('w-full secao-dialog-campo'):
                    field_label('Categoria')
                    field_hint(
                        'Tema da questão. Selecione na lista ou cadastre com +.'
                    )
                    with ui.element('div').classes('linha-categoria conteudo-secao'):
                        category_select = ui.select(
                            options=[],
                            label='Categoria',
                        ).props('outlined dense').classes(
                            'w-full manage-q-campo select-categoria-campo'
                        )
                        with ui.element('div').classes('linha-nova-categoria'):
                            new_category_input = ui.input(
                                placeholder='Nova categoria...',
                            ).props('outlined dense').classes('manage-q-campo').style(
                                'flex: 1 1 180px; min-width: 140px;'
                            )
                            new_category_input.on('keydown.enter', add_category)
                            ui.button(icon='add', on_click=add_category).props(
                                'outline dense no-caps'
                            ).classes('btn-add-categoria').style(
                                f'color: {cps.COLOR_BLUE} !important; '
                                f'border: 2px solid {cps.COLOR_BLUE} !important; '
                                f'background: {cps.COLOR_WHITE} !important;'
                            )

                with ui.column().classes('w-full secao-dialog-campo') as secao_alternativas:
                    field_label('Alternativas')
                    field_hint(
                        'Preencha A a E, marque a correta e adicione imagem com descrição e direitos se quiser.'
                    )
                    with ui.column().classes('w-full conteudo-secao').style('gap: 8px;'):

                        def _imagem_alternativa(letra):
                            @ui.refreshable
                            def widget():
                                with ui.column().classes('shrink-0').style('gap: 4px;'):
                                    render_image_dict_field(
                                        mc_images,
                                        letra,
                                        widget.refresh,
                                        height=option_row_height,
                                        width=option_row_height,
                                        description_target=mc_image_descriptions,
                                        description_field=letra,
                                        copyright_target=mc_image_copyrights,
                                        copyright_field=letra,
                                    )
                                    render_image_description_input(mc_image_descriptions, letra)
                                    render_image_copyright_input(mc_image_copyrights, letra)
                            option_image_refreshers[letra] = widget.refresh
                            widget()

                        for letra in CHOICE_LETTERS:
                            with ui.element('div').classes('linha-alternativa'):
                                botao = ui.button(
                                    letra,
                                    on_click=lambda l=letra: click_option_letter(l),
                                ).props('no-caps').style(
                                    option_letter_button_style(letra == state['correct_letter'])
                                )
                                option_buttons[letra] = botao
                                option_inputs[letra] = ui.input(
                                    placeholder=f'Texto da alternativa {letra}...',
                                ).props('outlined dense').classes(
                                    'flex-grow manage-q-campo input-alternativa'
                                )
                                _imagem_alternativa(letra)
                        update_option_buttons()

                with ui.column().classes('w-full secao-dialog-campo') as secao_explicacao_mc:
                    field_label('Explicação da alternativa correta')
                    field_hint(
                        'Exibida após a resposta. Explique por que a alternativa está correta.'
                    )
                    mc_explanation_input = ui.textarea(
                        placeholder='Ex.: São Paulo é a capital porque concentra o governo estadual...',
                    ).props('outlined dense').classes(
                        'w-full manage-q-campo campo-texto-alto conteudo-secao'
                    ).style(text_field_style)

                with ui.column().classes('w-full secao-dialog-campo') as secao_association_pairiacao:
                    field_label('Par de associação')
                    field_hint(
                        'Termo e definição do par. Imagens opcionais.'
                    )

                    @ui.refreshable
                    def association_pairs():
                        with ui.row().classes('w-full linha-par-associacao'):
                            ui.input(
                                placeholder='Termo...',
                            ).bind_value(association_pair, 'termo').props('outlined dense').classes(
                                'input-par-associacao manage-q-campo'
                            )
                            render_pair_image_field('imagem_termo')
                            ui.element('i').classes(
                                'fa-solid fa-link icone-par-associacao'
                            ).style(
                                f'font-size: 16px; color: {cps.COLOR_BLUE};'
                            )
                            ui.input(
                                placeholder='Definição...',
                            ).bind_value(association_pair, 'definicao').props('outlined dense').classes(
                                'input-par-associacao manage-q-campo'
                            )
                            render_pair_image_field('imagem_definicao')

                    association_pairs()

                with ui.column().classes('w-full secao-dialog-campo') as secao_explicacao_assoc:
                    field_label('Explicação')
                    field_hint(
                        'Exibida após a resposta. Explique a relação entre termo e definição.'
                    )
                    association_explanation_input = ui.textarea(
                        placeholder='Ex.: O termo se refere à definição porque...',
                    ).props('outlined dense').classes(
                        'w-full manage-q-campo campo-texto-alto conteudo-secao'
                    ).style(text_field_style)

                @ui.refreshable
                def hint_section():
                    if state['question_type'] != 'multipla_escolha':
                        return
                    with ui.column().classes('w-full secao-dialog-campo'):
                        field_label('Dica')
                        field_hint(
                            'Opcional: dica textual ou remoção de 2 alternativas erradas.'
                        )
                        with ui.row().classes('w-full linha-dica'):
                            ui.button(
                                'Dica textual',
                                on_click=toggle_text_hint,
                            ).props('no-caps').classes('btn-dica').style(
                                toggle_button_style(state['hint_text_enabled'])
                            )
                            ui.button(
                                'Excluir 2 alternativas',
                                on_click=toggle_remove_hint,
                            ).props('no-caps').classes('btn-dica').style(
                                toggle_button_style(state['hint_remove_two'])
                            )
                        if state['hint_text_enabled']:
                            ui.textarea(
                                placeholder='Ex.: Pense na região Sudeste do Brasil...',
                            ).bind_value(state, 'hint_text').props('outlined dense').classes(
                                'w-full manage-q-campo campo-texto-alto'
                            ).style(text_field_style)

                hint_section()

                with ui.column().classes('w-full secao-dialog-campo'):
                    field_label('Nível de dificuldade (obrigatório)')
                    field_hint(
                        'Selecione Fácil, Médio ou Difícil para definir pontuação e tempo.'
                    )
                    with ui.row().classes('w-full linha-dificuldade'):
                        for nivel in DIFFICULTIES:
                            botao = ui.button(
                                nivel, on_click=lambda n=nivel: select_difficulty(n),
                            ).props('no-caps').classes('btn-dificuldade')
                            difficulty_buttons[nivel] = botao
                        update_difficulty_buttons()

                @ui.refreshable
                def difficulty_config():
                    if not state['difficulty']:
                        return
                    nivel = state['difficulty']
                    with ui.column().classes('w-full secao-dialog-campo'):
                        field_label(f'Configuração — {nivel}')
                        field_hint(
                            'Pontos e tempo em segundos.'
                            if state['question_type'] == 'multipla_escolha'
                            else 'Pontos ao acertar a associação.'
                        )
                        with ui.row().classes('w-full linha-config-dificuldade'):
                            ui.number(
                                label='Pontuação',
                                value=state['scores'][nivel],
                                min=0,
                                on_change=lambda e, n=nivel: state['scores'].__setitem__(n, e.value),
                            ).props('outlined dense').classes(
                                'w-full manage-q-campo campo-config-dificuldade'
                            )
                            if state['question_type'] == 'multipla_escolha':
                                ui.number(
                                    label='Tempo (segundos)',
                                    value=state['times'][nivel],
                                    min=0,
                                    on_change=lambda e, n=nivel: state['times'].__setitem__(n, e.value),
                                ).props('outlined dense').classes(
                                    'w-full manage-q-campo campo-config-dificuldade'
                                )

                difficulty_config()

        def update_type_sections():
            tipo = state.get('question_type')
            secao_conteudo.set_visibility(tipo is not None)
            multipla = tipo == 'multipla_escolha'
            assoc = tipo == 'associacao'
            secao_enunciado.set_visibility(multipla)
            secao_alternativas.set_visibility(multipla)
            secao_explicacao_mc.set_visibility(multipla)
            secao_association_pairiacao.set_visibility(assoc)
            secao_explicacao_assoc.set_visibility(assoc)

        state['on_type_change'] = update_type_sections
        state['on_clear_pairs'] = association_pairs.refresh
        update_type_sections()

        async def save_question():
            if not state.get('question_type'):
                ui.notify('Selecione o tipo de pergunta', color='warning')
                return
            categoria = category_select.value
            tema_id = get_theme_id_by_name(categoria)
            if not tema_id:
                ui.notify('Selecione uma categoria', color='warning')
                return
            token = get_page_token()
            question_id = state['editing']['id'] if state.get('editing') else None
            tipo_api = state['editing']['tipo_api'] if state.get('editing') else None
            try:
                if state['question_type'] == 'multipla_escolha':
                    statement = statement_input.value.strip()
                    if not statement:
                        ui.notify('Preencha o enunciado', color='warning')
                        return
                    opcoes = build_options_dict(option_inputs)
                    if len(opcoes) < len(CHOICE_LETTERS):
                        ui.notify('Preencha todas as alternativas de A a E', color='warning')
                        return
                    if not state['correct_letter'] or state['correct_letter'] not in opcoes:
                        ui.notify('Selecione a alternativa correta', color='warning')
                        return
                    if state['hint_text_enabled'] and not state['hint_text'].strip():
                        ui.notify('Digite o texto da dica ou desative a opção Dica textual', color='warning')
                        return
                else:
                    termo = association_pair.get('termo', '').strip()
                    definicao = association_pair.get('definicao', '').strip()
                    if not termo or not definicao:
                        ui.notify('Informe o termo e a definição do par', color='warning')
                        return

                if state.get('difficulty') not in DIFFICULTIES:
                    ui.notify('Selecione um nível de dificuldade', color='warning')
                    return

                nivel = state['difficulty']
                dados_dificuldade = {
                    'dificuldade': nivel,
                    'pontuacao': int(state['scores'][nivel] or 0),
                }

                if state['question_type'] == 'multipla_escolha':
                    imagens_opcoes = {
                        letter: mc_images[letter].strip()
                        for letter in opcoes
                        if mc_images.get(letter, '').strip()
                    }
                    descricoes_imagens_opcoes = {
                        letter: mc_image_descriptions.get(letter, '').strip()
                        for letter in opcoes
                        if mc_images.get(letter, '').strip()
                    }
                    direitos_imagens_opcoes = {
                        letter: mc_image_copyrights.get(letter, '').strip()
                        for letter in opcoes
                        if mc_images.get(letter, '').strip()
                    }
                    payload = {
                        'enunciado': statement,
                        'tema_id': tema_id,
                        'opcoes': opcoes,
                        'correta': state['correct_letter'],
                        'explicacao': mc_explanation_input.value.strip(),
                        'dica': state['hint_text'].strip() if state['hint_text_enabled'] else '',
                        'imagem_enunciado': (mc_images.get('enunciado') or '').strip(),
                        'descricao_imagem_enunciado': (
                            mc_image_descriptions.get('enunciado') or ''
                        ).strip(),
                        'direitos_imagem_enunciado': (
                            mc_image_copyrights.get('enunciado') or ''
                        ).strip(),
                        'imagens_opcoes': imagens_opcoes,
                        'descricoes_imagens_opcoes': descricoes_imagens_opcoes,
                        'direitos_imagens_opcoes': direitos_imagens_opcoes,
                        **dados_dificuldade,
                        'tempo': max(1, int(state['times'][nivel] or 60)),
                    }
                    if state['editing'] and state['editing']['tipo_api'] == 'multipla':
                        await api_client.atualizar_multipla_async(
                            state['editing']['id'], payload, token
                        )
                        ui.notify('Questão atualizada', color='positive')
                    else:
                        await api_client.criar_multipla_async(payload, token)
                        ui.notify('Questão cadastrada', color='positive')
                        question_id = None
                        tipo_api = 'multipla'
                else:
                    pares = [{
                        'termo': termo,
                        'definicao': definicao,
                        'imagem_termo': (association_pair.get('imagem_termo') or '').strip(),
                        'descricao_imagem_termo': (
                            association_pair.get('descricao_imagem_termo') or ''
                        ).strip(),
                        'direitos_imagem_termo': (
                            association_pair.get('direitos_imagem_termo') or ''
                        ).strip(),
                        'imagem_definicao': (association_pair.get('imagem_definicao') or '').strip(),
                        'descricao_imagem_definicao': (
                            association_pair.get('descricao_imagem_definicao') or ''
                        ).strip(),
                        'direitos_imagem_definicao': (
                            association_pair.get('direitos_imagem_definicao') or ''
                        ).strip(),
                    }]
                    payload = {
                        'tema_id': tema_id,
                        'pares': pares,
                        'explicacao': association_explanation_input.value.strip(),
                        **dados_dificuldade,
                    }
                    if state['editing'] and state['editing']['tipo_api'] == 'associacao':
                        resultado = await api_client.atualizar_associacao_async(
                            state['editing']['id'], payload, token
                        )
                        question_id = resultado['id']
                        tipo_api = 'associacao'
                        ui.notify('Questão atualizada', color='positive')
                    else:
                        await api_client.criar_associacao_async(payload, token)
                        ui.notify('Questão cadastrada', color='positive')
                        question_id = None
                        tipo_api = 'associacao'
                question_dialog.close()
                state['editing'] = None
                await load_data()
                if question_id and api_type:
                    ensure_question_visible_in_bank(question_id, api_type)
            except Exception as error:
                show_error(error)

        dialog_button_style = (
            'min-width: 168px; min-height: 48px; box-sizing: border-box; '
            'display: inline-flex; align-items: center; justify-content: center;'
        )
        with ui.row().classes('w-full justify-end items-center flex-nowrap').style(
            f'gap: {section_gap}px;'
        ):
            cancel_btn = cps.outline_button('Cancelar', question_dialog.close)
            cancel_btn.style(dialog_button_style)
            save_btn = cps.primary_button('Salvar pergunta', save_question)
            save_btn.style(dialog_button_style)

    def open_question_dialog():
        clear_form()
        question_dialog.open()

    task_dialog_fields = {}

    # dialog para ver detalhes de uma tarefa
    with ui.dialog() as view_task_dialog, ui.element('div').style(
        f'{cps.card_style()} max-width: 480px; width: 100%; '
        f'gap: {cps.BLOCK_GAP}px; display: flex; flex-direction: column;'
    ):
        ui.label('Detalhes da tarefa').style(cps.title_style(3))
        task_dialog_fields['titulo'] = ui.label('').style(cps.title_style(4, color=cps.COLOR_BLUE))
        with ui.column().classes('w-full').style(f'gap: {section_gap}px;'):
            for chave, rotulo in [
                ('professor', 'Professor'),
                ('turma', 'Turma'),
                ('tema', 'Tema'),
                ('status', 'Status'),
                ('prazo', 'Prazo'),
                ('questoes', 'Questões'),
                ('entrega', 'Entrega'),
            ]:
                with ui.row().classes('w-full justify-between').style(f'gap: {section_gap}px;'):
                    ui.label(rotulo).style(cps.body_style(16, 400))
                    task_dialog_fields[chave] = ui.label('').style(cps.body_style(16, 500, cps.COLOR_BLUE))
        with ui.row().classes('w-full justify-end'):
            cps.outline_button('Fechar', view_task_dialog.close)

    def view_task(task):
        pct = round(task['enviados'] / task['total'] * 100) if task['total'] else 0
        task_dialog_fields['titulo'].set_text(task['titulo'])
        task_dialog_fields['professor'].set_text(task.get('professor', '—'))
        task_dialog_fields['turma'].set_text(task['turma'])
        task_dialog_fields['tema'].set_text(task.get('tema') or '—')
        task_dialog_fields['status'].set_text(task['status'])
        task_dialog_fields['prazo'].set_text(task['prazo'])
        task_dialog_fields['questoes'].set_text(str(task['num_questoes']))
        task_dialog_fields['entrega'].set_text(f'{task["enviados"]}/{task["total"]} ({pct}%)')
        view_task_dialog.open()

    def apply_bank_filter(**kwargs):
        state.update(kwargs)
        state['page']['bank'] = 1
        update_bank_table()
        update_filter_ui()

    def clear_bank_filters():
        state.update(
            category_filter='Todas as categorias',
            type_filter='Todos os tipos',
            difficulty_filter='Todas as dificuldades',
        )
        category_filter_select.set_value('Todas as categorias')
        type_filter_select.set_value('Todos os tipos')
        difficulty_filter_select.set_value('Todas as dificuldades')
        state['page']['bank'] = 1
        update_bank_table()
        update_filter_ui()

    def apply_task_filter(**kwargs):
        tasks_filter_state.update(kwargs)
        state['page']['tasks'] = 1
        update_tasks_table()
        update_filter_ui()

    def clear_task_filters():
        tasks_filter_state.update(
            status_filter='Todas',
            teacher='Todos os professores',
            class_name='Todas as turmas',
        )
        task_status_filter_select.set_value('Todas')
        teacher_filter_select.set_value('Todos os professores')
        class_filter_select.set_value('Todas as turmas')
        state['page']['tasks'] = 1
        update_tasks_table()
        update_filter_ui()

    def apply_problem_filter(**kwargs):
        state.update(kwargs)
        state['page']['problems'] = 1
        update_problems_table()
        update_filter_ui()

    def clear_problem_filters():
        state['problem_filter'] = 'Todos os problemas'
        problem_filter_select.set_value('Todos os problemas')
        state['page']['problems'] = 1
        update_problems_table()
        update_filter_ui()

    def count_active_filters():
        aba = state['tab']
        if aba == 'Banco de questões':
            return count_bank_filters(state)
        if aba == 'Tarefas':
            return count_task_filters(tasks_filter_state)
        return count_problem_filters(state)

    def update_filter_ui():
        if filters_btn:
            ativos = count_active_filters() > 0
            if ativos:
                filters_btn.classes(add='btn-filtros-ativo')
            else:
                filters_btn.classes(remove='btn-filtros-ativo')
            contagem = count_active_filters()
            if filters_badge:
                filters_badge.set_visibility(contagem > 0)
                filters_badge.set_text(str(contagem))
        if btn_clear_bank_filters:
            btn_clear_bank_filters.set_visibility(count_bank_filters(state) > 0)
        if btn_clear_task_filterss:
            btn_clear_task_filterss.set_visibility(count_task_filters(tasks_filter_state) > 0)
        if btn_clear_problem_filterss:
            btn_clear_problem_filterss.set_visibility(count_problem_filters(state) > 0)

    def open_filters_dialog():
        aba = state['tab']
        if aba == 'Banco de questões':
            filters_dialog_banco.open()
        elif aba == 'Tarefas':
            filters_dialog_tarefas.open()
        else:
            filters_dialog_problemas.open()

    def build_bank_filter_body():
        nonlocal category_filter_select, type_filter_select, difficulty_filter_select
        with ui.element('div').classes('campo-filtro campo-filtro-largo'):
            category_filter_select = ui.select(
                options=['Todas as categorias'],
                value=state['category_filter'],
                label='Categoria',
                on_change=lambda e: apply_bank_filter(category_filter=e.value),
            ).props('outlined dense').classes('w-full manage-acess-campo')

        with ui.element('div').classes('linha-filtros-dupla').style(
            f'display: flex; flex-wrap: wrap; gap: {cps.BLOCK_GAP}px; width: 100%;'
        ):
            with ui.element('div').classes('campo-filtro'):
                type_filter_select = ui.select(
                    options=['Todos os tipos', 'Múltipla escolha', 'Associação'],
                    value=state['type_filter'],
                    label='Tipo',
                    on_change=lambda e: apply_bank_filter(type_filter=e.value),
                ).props('outlined dense').classes('w-full manage-acess-campo')
            with ui.element('div').classes('campo-filtro'):
                difficulty_filter_select = ui.select(
                    options=['Todas as dificuldades', *DIFFICULTIES, '—'],
                    value=state['difficulty_filter'],
                    label='Dificuldade',
                    on_change=lambda e: apply_bank_filter(difficulty_filter=e.value),
                ).props('outlined dense').classes('w-full manage-acess-campo')

    def build_task_filter_body():
        nonlocal task_status_filter_select, teacher_filter_select, class_filter_select
        with ui.element('div').classes('campo-filtro campo-filtro-largo'):
            task_status_filter_select = ui.select(
                options=TASK_STATUS_FILTERS,
                value=tasks_filter_state['status_filter'],
                label='Status',
                on_change=lambda e: apply_task_filter(status_filter=e.value),
            ).props('outlined dense').classes('w-full manage-acess-campo')
        with ui.element('div').classes('linha-filtros-dupla').style(
            f'display: flex; flex-wrap: wrap; gap: {cps.BLOCK_GAP}px; width: 100%;'
        ):
            with ui.element('div').classes('campo-filtro'):
                teacher_filter_select = ui.select(
                    options=['Todos os professores'],
                    value=tasks_filter_state['teacher'],
                    label='Professor',
                    on_change=lambda e: apply_task_filter(teacher=e.value),
                ).props('outlined dense').classes('w-full manage-acess-campo')
            with ui.element('div').classes('campo-filtro'):
                class_filter_select = ui.select(
                    options=['Todas as turmas'],
                    value=tasks_filter_state['class_name'],
                    label='Turma',
                    on_change=lambda e: apply_task_filter(class_name=e.value),
                ).props('outlined dense').classes('w-full manage-acess-campo')

    def build_problem_filter_body():
        nonlocal problem_filter_select
        with ui.element('div').classes('campo-filtro campo-filtro-largo'):
            problem_filter_select = ui.select(
                options=PROBLEM_FILTER_OPTIONS,
                value=state['problem_filter'],
                label='Tipo de problema',
                on_change=lambda e: apply_problem_filter(problem_filter=e.value),
            ).props('outlined dense').classes('w-full manage-acess-campo')

    filters_dialog_banco, btn_clear_bank_filters = create_filter_dialog(
        clear_bank_filters,
        cps.card_style(),
        build_bank_filter_body,
        section_gap=section_gap,
        manage_style=True,
    )
    filters_dialog_tarefas, btn_clear_task_filterss = create_filter_dialog(
        clear_task_filters,
        cps.card_style(),
        build_task_filter_body,
        section_gap=section_gap,
        manage_style=True,
    )
    filters_dialog_problemas, btn_clear_problem_filterss = create_filter_dialog(
        clear_problem_filters,
        cps.card_style(),
        build_problem_filter_body,
        section_gap=section_gap,
        manage_style=True,
    )

    def select_tab(tab):
        state['tab'] = tab
        for opcao, botao in tab_buttons.items():
            apply_tab_button_style(botao, opcao == state['tab'])
        painel_banco.set_visibility(tab == 'Banco de questões')
        painel_tarefas.set_visibility(tab == 'Tarefas')
        painel_problemas.set_visibility(tab == 'Questões com problema')
        update_filter_ui()
        if search_input:
            search_input.props(f'placeholder="{SEARCH_PLACEHOLDERS[tab]}"')
            if tab == 'Banco de questões':
                search_input.set_value(state.get('bank_search', ''))
            elif tab == 'Tarefas':
                search_input.set_value(tasks_filter_state.get('search', ''))
            else:
                search_input.set_value(state.get('problem_search', ''))

    def on_search(event):
        valor = event.value
        if state['tab'] == 'Banco de questões':
            state['bank_search'] = valor
            state['page']['bank'] = 1
            update_bank_table()
        elif state['tab'] == 'Tarefas':
            tasks_filter_state['search'] = valor
            state['page']['tasks'] = 1
            update_tasks_table()
        else:
            state['problem_search'] = valor
            state['page']['problems'] = 1
            update_problems_table()

    search_input = None
    filters_btn = None
    filters_badge = None

    # coluna principal da pagina
    with ui.column().classes('w-full items-center painel-manage-acess').style(
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        'padding: 16px 24px; '
        'box-sizing: border-box; '
        'overflow: hidden; '
        'display: flex; flex-direction: column; '
        'justify-content: flex-start; '
        'gap: 28px;'
    ):
        with ui.element('div').classes('area-central').style(
            f'max-width: {page_width}px; box-sizing: border-box; width: 100%; shrink: 0;'
        ):
            def go_to_coordinator():
                ui.navigate.to('/coordenator')

            layout.page_toolbar(go_to_coordinator)

            layout.page_title_block('Gerenciamento de questões', 'Consulte questões, tarefas dos professores e revise cadastros com problemas.')

        with ui.element('div').classes('area-central-conteudo w-full').style(
            'box-sizing: border-box; flex: 1; min-height: 0; '
            'display: flex; flex-direction: column; gap: 16px;'
        ):
            # barra com abas e busca
            with ui.row().classes('w-full shrink-0 barra-ferramentas items-center'):
                with ui.element('div').classes('barra-abas-segmento shrink-0'):
                    for opcao in TAB_OPTIONS:
                        botao = create_tab_button(
                            opcao,
                            opcao == state['tab'],
                            lambda o=opcao: select_tab(o),
                            TAB_ICONS[opcao],
                        )
                        tab_buttons[opcao] = botao
                with ui.element('div').classes('flex-1 min-w-0'):
                    def build_search():
                        nonlocal search_input
                        search_input = ui.input(
                            placeholder=SEARCH_PLACEHOLDERS[state['tab']],
                            value=state.get('bank_search', ''),
                            on_change=on_search,
                        ).props('outlined dense').classes('w-full manage-acess-campo manage-acess-busca')
                        with search_input.add_slot('prepend'):
                            ui.element('i').classes('fa-solid fa-magnifying-glass')

                    filters_btn, filters_badge = build_search_filter_bar(
                        build_search,
                        open_filters_dialog,
                        classes=FILTER_CLASSES_PT,
                    )
                update_filter_ui()

            # area das 3 tabelas
            with ui.column().classes('w-full secao-tabelas'):
                with ui.element('div').classes('w-full manage-acess-painel') as painel_banco:
                    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                        with ui.element('div').classes('manage-acess-card-topo w-full'):
                            with ui.element('div').classes('cabecalho-banco-linha'):
                                ui.label('Banco de questões').style(
                                    cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
                                )
                                with ui.element('div').classes('cabecalho-banco-acoes'):
                                    create_new_button('Nova pergunta', open_question_dialog)

                        with ui.element('div').classes('manage-acess-card-corpo w-full'):
                            bank_table = ui.table(
                                columns=[
                                    {'name': 'enunciado', 'label': 'Enunciado', 'field': 'enunciado', 'align': 'left'},
                                    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                                    {'name': 'categoria', 'label': 'Categoria', 'field': 'categoria', 'align': 'left'},
                                    {'name': 'tipo', 'label': 'Tipo', 'field': 'tipo', 'align': 'left'},
                                    {'name': 'dificuldade', 'label': 'Dificuldade', 'field': 'dificuldade', 'align': 'left'},
                                    {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
                                    {
                                        'name': 'acoes', 'label': 'Ações', 'field': 'acoes', 'align': 'left',
                                        'classes': 'coluna-acoes', 'headerClasses': 'coluna-acoes',
                                    },
                                ],
                                rows=[],
                                row_key='_key',
                            ).classes('w-full manage-acess-table').props(
                                f'no-data-label="{EMPTY_TABLE_MESSAGES["questions"]}" '
                                ':row-class="(row) => row.highlighted ? \'linha-editando\' : \'\'"'
                            )
                            bank_table.add_slot('body-cell-status', SLOT_STATUS)
                            bank_table.add_slot('body-cell-acoes', SLOT_ACTIONS)
                            bind_table_event(bank_table, 'alternar_status', toggle_question_status)
                            bind_table_event(bank_table, 'editar', edit_question)
                            bind_table_event(bank_table, 'excluir', delete_question)
                            pagination_areas['bank'] = ui.row().classes(
                                'w-full items-center justify-center manage-acess-paginacao shrink-0'
                            )

                with ui.element('div').classes('w-full manage-acess-painel') as painel_tarefas:
                    painel_tarefas.set_visibility(False)
                    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                        with ui.element('div').classes('manage-acess-card-topo w-full'):
                            ui.label('Tarefas dos professores').style(
                                cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
                            )

                        with ui.element('div').classes('manage-acess-card-corpo w-full'):
                            tasks_table = ui.table(
                                columns=[
                                    {'name': 'titulo', 'label': 'Título', 'field': 'titulo', 'align': 'left'},
                                    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                                    {'name': 'turma', 'label': 'Turma', 'field': 'turma', 'align': 'left'},
                                    {'name': 'tema_label', 'label': 'Tema', 'field': 'tema_label', 'align': 'left'},
                                    {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
                                    {'name': 'prazo', 'label': 'Prazo', 'field': 'prazo', 'align': 'left'},
                                    {'name': 'num_questoes', 'label': 'Questões', 'field': 'num_questoes', 'align': 'center'},
                                    {'name': 'entrega', 'label': 'Entrega', 'field': 'entrega', 'align': 'center'},
                                    {
                                        'name': 'acoes', 'label': 'Ações', 'field': 'acoes', 'align': 'left',
                                        'classes': 'coluna-acoes', 'headerClasses': 'coluna-acoes',
                                    },
                                ],
                                rows=[],
                                row_key='_key',
                            ).classes('w-full manage-acess-table').props(
                                f'no-data-label="{EMPTY_TABLE_MESSAGES["tasks"]}"'
                            )
                            tasks_table.add_slot('body-cell-acoes', SLOT_ACTIONS_TASK)
                            bind_table_event(tasks_table, 'visualizar', view_task)
                            pagination_areas['tasks'] = ui.row().classes(
                                'w-full items-center justify-center manage-acess-paginacao shrink-0'
                            )

                with ui.element('div').classes('w-full manage-acess-painel') as painel_problemas:
                    painel_problemas.set_visibility(False)
                    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                        with ui.element('div').classes('manage-acess-card-topo w-full'):
                            ui.label('Questões com problema').style(
                                cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
                            )

                        with ui.element('div').classes('manage-acess-card-corpo w-full'):
                            problems_table = ui.table(
                                columns=[
                                    {'name': 'enunciado', 'label': 'Enunciado', 'field': 'enunciado', 'align': 'left'},
                                    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                                    {'name': 'categoria', 'label': 'Categoria', 'field': 'categoria', 'align': 'left'},
                                    {'name': 'tipo', 'label': 'Tipo', 'field': 'tipo', 'align': 'left'},
                                    {'name': 'problema', 'label': 'Problema', 'field': 'problema', 'align': 'left'},
                                    {
                                        'name': 'acoes', 'label': 'Ações', 'field': 'acoes', 'align': 'left',
                                        'classes': 'coluna-acoes', 'headerClasses': 'coluna-acoes',
                                    },
                                ],
                                rows=[],
                                row_key='_key',
                            ).classes('w-full manage-acess-table').props(
                                f'no-data-label="{EMPTY_TABLE_MESSAGES["problems"]}" '
                                ':row-class="(row) => row.highlighted ? \'linha-editando\' : \'\'"'
                            )
                            problems_table.add_slot('body-cell-acoes', SLOT_ACTIONS)
                            bind_table_event(problems_table, 'alternar_status', toggle_question_status)
                            bind_table_event(problems_table, 'editar', edit_question)
                            bind_table_event(problems_table, 'excluir', delete_question)
                            pagination_areas['problems'] = ui.row().classes(
                                'w-full items-center justify-center manage-acess-paginacao shrink-0'
                            )

    await load_data()
