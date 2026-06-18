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
from src.shared.panel_controls import create_new_button
from src.shared.table_utils import bind_table_event, get_table_row

# opcoes de filtro por status
STATUS_FILTERS = ['Todas', 'Enviada', 'Rascunho', 'Encerrada']

# mensagens quando a tabela fica vazia
EMPTY_TABLE_MESSAGE = 'Nenhuma tarefa encontrada.'
EMPTY_SEARCH_MESSAGE = 'Nenhum resultado encontrado para a pesquisa.'
QUESTIONS_PER_PAGE = 4  # perguntas por pagina no dialogo de tarefa

# tamanhos usados para centralizar a pagina
page_width = cps.PAGE_WIDTH
section_gap = cps.SECTION_GAP

# estilo do card branco da tabela
card_style = (
    f'background: {cps.COLOR_WHITE}; '
    'border-radius: 14px; '
    'padding: 24px; '
    'width: 100%; '
    'box-sizing: border-box; '
    'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
    'border: 1px solid rgba(0, 92, 109, 0.10);'
)

# estilo de cada pergunta na lista do formulario
inner_card_style = (
    f'background-color: {cps.COLOR_NEUTRAL_BG}; border-radius: 8px; '
    f'border: 2px solid {cps.COLOR_ACCENT}; padding: 12px; box-sizing: border-box;'
)

# como mostrar o status colorido na tabela
slot_status = f'''
    <q-td :props="props">
        <span :style="props.row.ativo
            ? 'border: 2px solid {cps.COLOR_BLUE}; color: {cps.COLOR_BLUE}; border-radius: 8px; '
              + 'padding: 4px 12px; font-family: Roboto, sans-serif; font-size: 16px; font-weight: 500;'
            : 'border: 2px solid {cps.COLOR_RED}; color: {cps.COLOR_RED}; border-radius: 8px; '
              + 'padding: 4px 12px; font-family: Roboto, sans-serif; font-size: 16px; font-weight: 500;'">
            {{{{ props.row.status }}}}
        </span>
    </q-td>
'''

# botoes de editar e excluir na tabela
slot_actions = f'''
    <q-td :props="props">
        <div class="row no-wrap items-center justify-start q-gutter-sm manage-acess-acoes">
            <q-btn flat dense unelevated
                   class="acao-btn acao-btn-edit"
                   style="color: {cps.COLOR_BLUE};"
                   @click.stop="$parent.$emit('editar', props.row)">
                <i class="fa-solid fa-pen" style="font-size: 15px;"></i>
                <q-tooltip>Editar</q-tooltip>
            </q-btn>
            <q-btn flat dense unelevated
                   class="acao-btn acao-btn-delete"
                   style="color: {cps.COLOR_RED};"
                   @click.stop="$parent.$emit('excluir', props.row)">
                <i class="fa-solid fa-trash" style="font-size: 15px;"></i>
                <q-tooltip>Excluir</q-tooltip>
            </q-btn>
        </div>
    </q-td>
'''


def field_label(text):
    # titulo azul de cada campo do formulario
    ui.label(text).style(cps.title_style(4, color=cps.COLOR_BLUE))


def field_hint(text):
    # texto de ajuda embaixo do titulo do campo
    ui.label(text).style(
        cps.body_style(16, 400, extra='line-height: 1.45; margin: 0;')
    )


def deadline_to_input(deadline):
    # converte dd/mm/aaaa para o campo de data
    if not deadline:
        return ''
    if '-' in deadline and len(deadline) == 10:
        return deadline
    parts = deadline.split('/')
    if len(parts) == 3:
        return f'{parts[2]}-{parts[1]}-{parts[0]}'
    return deadline


def build_question_bank(mc_list, association_list):
    # monta a lista de perguntas ativas do banco
    bank = []
    for question in mc_list:
        if question.get('status') != 'Ativa':
            continue
        bank.append({
            'id': f'mc-{question["id"]}',
            'enunciado': question['enunciado'],
            'categoria': question.get('categoria') or '—',
            'tipo': question.get('tipo') or 'Múltipla escolha',
            'dificuldade': question.get('dificuldade') or '—',
        })
    for question in association_list:
        if question.get('status') != 'Ativa':
            continue
        bank.append({
            'id': f'assoc-{question["id"]}',
            'enunciado': question['enunciado'],
            'categoria': question.get('categoria') or '—',
            'tipo': question.get('tipo') or 'Associação',
            'dificuldade': question.get('dificuldade') or '—',
        })
    return bank


CHOICE_LETTERS = 'ABCDE'


def parse_question_ref(ref):
    # separa mc-123 em tipo e id numerico
    if ref.startswith('mc-'):
        return 'mc', int(ref[3:])
    if ref.startswith('assoc-'):
        return 'assoc', int(ref[6:])
    raise ValueError(f'ID de pergunta inválido: {ref}')


def default_scores(max_score, ids):
    # divide a nota igualmente; a ultima pergunta ajusta arredondamento
    ids = sorted(ids)
    if not ids:
        return {}
    value = round(float(max_score) / len(ids), 2)
    scores = {pid: value for pid in ids}
    adjustment = round(float(max_score) - sum(scores.values()), 2)
    if adjustment:
        scores[ids[-1]] = round(scores[ids[-1]] + adjustment, 2)
    return scores





def filters_are_active(filter_state, search):
    # verifica se tem busca ou filtro ligado
    if search:
        return True
    if filter_state.get('status_filter') != 'Todas':
        return True
    if filter_state.get('class_name') != 'Todas as turmas':
        return True
    return False


def count_active_filters(filter_state):
    # conta quantos filtros estao ativos (para o badge)
    total = 0
    if filter_state.get('status_filter') != 'Todas':
        total += 1
    if filter_state.get('class_name') != 'Todas as turmas':
        total += 1
    return total


def get_empty_message(filter_state, search, list_is_empty):
    # escolhe a mensagem certa quando nao tem linha na tabela
    if filters_are_active(filter_state, search) or not list_is_empty:
        return EMPTY_SEARCH_MESSAGE
    return EMPTY_TABLE_MESSAGE


@ui.page('/manage_tasks')
async def manage_tasks_page():
    token_sessao = await api_client.carregar_token_sessao()
    if not token_sessao and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    # dados da listagem
    state = {
        'tasks': [],
        'search': '',
        'page': 1,
    }
    filter_state = {
        'status_filter': 'Todas',
        'class_name': 'Todas as turmas',
    }

    # dados do formulario de tarefa (dialogo)
    form_state = {
        'editing_id': None,
        'selected_questions': set(),
        'scores': {},
        'bank_search': '',
        'bank_category': 'Todas as categorias',
        'bank_page': 1,
        'question_bank': [],
        'categories': [],
        'class_names': [],
        'class_by_name': {},
    }

    # referencias dos componentes da pagina
    tasks_table = None
    pagination_area = None
    select_turma = None
    select_status = None
    filters_btn = None
    filters_badge = None
    btn_clear_filters = None
    search_input = None

    # referencias do dialogo de tarefa
    dialog_title = None
    title_input = None
    description_input = None
    class_select_form = None
    deadline_input = None
    max_score_input = None
    time_input = None
    attempts_input = None
    bank_category_select = None
    bank_search_input = None
    task_dialog = None
    preview_dialog = None
    preview_area = None

    def apply_default_scores():
        # reparte a nota maxima entre as perguntas selecionadas
        form_state['scores'] = default_scores(
            float(max_score_input.value or 10),
            form_state['selected_questions'],
        )

    def get_score_total():
        return round(
            sum(
                form_state['scores'].get(pid, 0)
                for pid in form_state['selected_questions']
            ),
            2,
        )

    def get_token():
        return token_sessao or api_client.obter_token()

    def filter_tasks():
        # aplica busca e filtros na lista de tarefas
        tasks = state['tasks']

        if filter_state['status_filter'] != 'Todas':
            tasks = [t for t in tasks if t['status'] == filter_state['status_filter']]

        if filter_state['class_name'] != 'Todas as turmas':
            tasks = [t for t in tasks if t['turma'] == filter_state['class_name']]

        search = state['search'].lower()
        if search:
            tasks = [
                t for t in tasks
                if search in t.get('titulo', '').lower()
                or search in (t.get('tema') or '').lower()
            ]

        return tasks

    def build_table_rows():
        # monta as linhas que vao aparecer na tabela
        rows = []
        for task in filter_tasks():
            if task['total']:
                pct = round(task['enviados'] / task['total'] * 100)
            else:
                pct = 0

            rows.append({
                **task,
                '_key': f"t-{task['id']}",
                'tema_label': task.get('tema') or '—',
                'entrega': f"{task['enviados']}/{task['total']} ({pct}%)",
                'ativo': task.get('status') != 'Encerrada',
            })

        return rows

    def go_to_page(page_number):
        state['page'] = page_number
        update_table()

    def update_pagination(total_items):
        # desenha os botoes 1, 2, 3... embaixo da tabela
        pagination_area.clear()
        total_pages = pag.get_total_pages(total_items)
        current_page = min(state['page'], total_pages)
        state['page'] = current_page

        if total_pages <= 1:
            return

        with pagination_area:
            for page_number in range(1, total_pages + 1):
                selected = page_number == current_page
                button = ui.button(
                    str(page_number),
                    on_click=lambda n=page_number: go_to_page(n),
                ).props('flat no-caps unelevated').classes(
                    'btn-pagina btn-pagina-ativa' if selected else 'btn-pagina'
                )
                button.style(pag.page_button_style(selected))

    def update_table():
        # atualiza linhas, mensagem vazia e paginacao
        rows = build_table_rows()
        tasks_table.rows = pag.paginate_rows(rows, state['page'])
        tasks_table.props(
            f'no-data-label="{get_empty_message(filter_state, state["search"], not state["tasks"])}"'
        )
        update_pagination(len(rows))

    def update_filter_buttons():
        # mostra badge e destaca o botao de filtros
        if not filters_btn:
            return

        has_filter = count_active_filters(filter_state) > 0
        if has_filter:
            filters_btn.classes(add='btn-filtros-ativo')
        else:
            filters_btn.classes(remove='btn-filtros-ativo')

        if filters_badge:
            count = count_active_filters(filter_state)
            filters_badge.set_visibility(count > 0)
            filters_badge.set_text(str(count))

        if btn_clear_filters:
            btn_clear_filters.set_visibility(count_active_filters(filter_state) > 0)

    async def load_data():
        # busca as tarefas na api
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')

            state['tasks'] = await api_client.listar_tarefas_professor_async(token)

            turmas = sorted({t['turma'] for t in state['tasks'] if t.get('turma')})
            if select_turma:
                select_turma.set_options(['Todas as turmas'] + turmas)

            update_table()
            update_filter_buttons()
        except Exception as error:
            show_error(error)

    async def load_form_options():
        # carrega turmas e perguntas para o formulario
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')

            usuario = await api_client.usuario_logado_async(token)
            turmas = await api_client.listar_turmas_async(token)
            turmas_professor = [
                t for t in turmas
                if t.get('ativo', True)
            ]

            form_state['class_by_name'] = {t['nome']: t['id'] for t in turmas_professor}
            form_state['class_names'] = [t['nome'] for t in turmas_professor]

            if class_select_form:
                class_select_form.set_options(form_state['class_names'] or ['—'])

            mc_list, association_list = await asyncio.gather(
                api_client.listar_multipla_async(token),
                api_client.listar_associacao_async(token),
            )
            form_state['question_bank'] = build_question_bank(mc_list, association_list)
            form_state['categories'] = sorted({
                p['categoria'] for p in form_state['question_bank']
                if p['categoria'] and p['categoria'] != '—'
            })

            if bank_category_select:
                bank_category_select.set_options(
                    ['Todas as categorias'] + form_state['categories']
                )
        except Exception as error:
            show_error(error)

    def filter_bank_questions():
        # filtra perguntas do banco no dialogo
        questions = form_state['question_bank']
        if form_state['bank_category'] != 'Todas as categorias':
            questions = [p for p in questions if p['categoria'] == form_state['bank_category']]
        search = form_state['bank_search'].strip().lower()
        if search:
            questions = [p for p in questions if search in p['enunciado'].lower()]
        return questions

    def clear_task_form():
        # limpa o formulario para nova tarefa
        form_state['editing_id'] = None
        form_state['selected_questions'] = set()
        form_state['scores'] = {}
        form_state['bank_search'] = ''
        form_state['bank_category'] = 'Todas as categorias'
        form_state['bank_page'] = 1

        dialog_title.set_text('Adicionar tarefa')
        title_input.set_value('')
        description_input.set_value('')
        deadline_input.set_value('')
        max_score_input.set_value(10)
        time_input.set_value(30)
        attempts_input.set_value(1)

        if form_state['class_names']:
            class_select_form.set_value(form_state['class_names'][0])
        else:
            class_select_form.set_value(None)

        if bank_category_select:
            bank_category_select.set_value('Todas as categorias')
        if bank_search_input:
            bank_search_input.set_value('')

        bank_questions_list.refresh()
        selected_scores_list.refresh()

    async def fill_edit_form(task):
        # preenche o formulario para editar uma tarefa
        token = get_token()
        task_detail = await api_client.buscar_tarefa_professor_async(task['id'], token)

        form_state['editing_id'] = task['id']
        form_state['selected_questions'] = set()
        form_state['scores'] = {}
        for item in task_detail.get('perguntas') or []:
            if isinstance(item, dict):
                form_state['selected_questions'].add(item['id'])
                form_state['scores'][item['id']] = float(item.get('pontuacao', 0))
            else:
                form_state['selected_questions'].add(item)

        max_score = float(task_detail.get('nota_maxima', 10))
        max_score_input.set_value(max_score)
        if form_state['selected_questions']:
            total_carregado = round(sum(form_state['scores'].values()), 2)
            if not form_state['scores'] or total_carregado != round(max_score, 2):
                apply_default_scores()

        dialog_title.set_text('Editar tarefa')

        title_input.set_value(task_detail['titulo'])
        description_input.set_value(task_detail.get('descricao') or '')

        class_name = task_detail['turma']
        if class_name not in form_state['class_by_name']:
            class_name = form_state['class_names'][0] if form_state['class_names'] else None
        class_select_form.set_value(class_name)
        deadline_input.set_value(deadline_to_input(task_detail['prazo']))

        bank_questions_list.refresh()
        selected_scores_list.refresh()

    def open_task_dialog():
        # abre o dialogo para nova tarefa
        clear_task_form()
        task_dialog.open()

    async def save_task():
        # salva tarefa nova ou editada
        title = (title_input.value or '').strip()
        if not title:
            ui.notify('Informe o título da tarefa', color='warning')
            return

        class_label = class_select_form.value
        class_id = form_state['class_by_name'].get(class_label)
        if not class_id:
            ui.notify('Selecione uma turma válida', color='warning')
            return

        if not deadline_input.value:
            ui.notify('Informe o prazo da tarefa', color='warning')
            return

        if not form_state['selected_questions']:
            ui.notify('Selecione ao menos uma pergunta do banco', color='warning')
            return

        max_score_value = float(max_score_input.value or 10)
        if get_score_total() != round(max_score_value, 2):
            ui.notify(
                'A soma das pontuações deve ser igual à nota máxima',
                color='warning',
            )
            return

        selected = sorted(form_state['selected_questions'])
        payload = {
            'titulo': title,
            'descricao': (description_input.value or '').strip(),
            'turma_id': class_id,
            'prazo': deadline_input.value,
            'nota_maxima': max_score_value,
            'tempo_limite': int(time_input.value or 30),
            'tentativas': int(attempts_input.value or 1),
            'rascunho': False,
            'perguntas': [
                {'id': pid, 'pontuacao': form_state['scores'].get(pid, 0)}
                for pid in selected
            ],
        }

        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')

            if form_state['editing_id']:
                await api_client.atualizar_tarefa_async(form_state['editing_id'], payload, token)
                ui.notify('Tarefa atualizada', color='positive')
            else:
                await api_client.criar_tarefa_async(payload, token)
                ui.notify('Tarefa adicionada', color='positive')

            task_dialog.close()
            await load_data()
        except Exception as error:
            show_error(error)

    def on_search(event):
        state['search'] = event.value
        state['page'] = 1
        update_table()

    def apply_filter(**kwargs):
        filter_state.update(kwargs)
        state['page'] = 1
        update_table()
        update_filter_buttons()

    def clear_filters():
        filter_state['status_filter'] = 'Todas'
        filter_state['class_name'] = 'Todas as turmas'

        if select_status:
            select_status.set_value('Todas')
        if select_turma:
            select_turma.set_value('Todas as turmas')
        if search_input:
            search_input.set_value('')
        state['search'] = ''

        state['page'] = 1
        update_table()
        update_filter_buttons()

    def open_filters():
        filters_dialog.open()

    async def edit_task(task):
        try:
            await fill_edit_form(task)
            task_dialog.open()
        except Exception as error:
            show_error(error)

    async def delete_task(task):
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')

            await api_client.excluir_tarefa_async(task['id'], token)
            ui.notify('Tarefa excluída', color='positive')
            await load_data()
        except Exception as error:
            show_error(error)

    async def preview_question(question):
        # mostra a pergunta completa antes de adicionar na tarefa
        token = get_token()
        if not token:
            ui.notify('Faça login novamente', color='warning')
            return

        try:
            question_type, question_id = parse_question_ref(question['id'])
            preview_area.clear()

            if question_type == 'mc':
                detail = await api_client.buscar_multipla_async(question_id, token)
                with preview_area:
                    ui.label('Múltipla escolha').style(cps.body_style(16, 500, cps.COLOR_BLUE))
                    ui.label(detail['enunciado']).style(cps.body_style(16, 400))
                    options = detail.get('opcoes') or []
                    for index, text in enumerate(options):
                        if text:
                            letter = CHOICE_LETTERS[index] if index < len(CHOICE_LETTERS) else '?'
                            ui.label(f'{letter}) {text}').style(cps.body_style(16, 400))
            else:
                detail = await api_client.buscar_associacao_async(question_id, token)
                with preview_area:
                    ui.label('Associação').style(cps.body_style(16, 500, cps.COLOR_BLUE))
                    ui.label(detail.get('enunciado') or question['enunciado']).style(
                        cps.body_style(16, 400)
                    )
                    for pair in detail.get('pares') or []:
                        ui.label(
                            f'{pair.get("termo", "")} → {pair.get("definicao", "")}'
                        ).style(cps.body_style(16, 400))

            preview_dialog.open()
        except Exception as error:
            show_error(error)

    @ui.refreshable
    def selected_scores_list():
        # pontuacao de cada pergunta marcada
        selected = sorted(form_state['selected_questions'])
        if not selected:
            return

        max_score_value = float(max_score_input.value or 10)
        total = get_score_total()
        total_color = cps.COLOR_BLUE if total == round(max_score_value, 2) else cps.COLOR_RED
        ui.label(f'Pontuação total: {total} / {max_score_value}').style(
            cps.body_style(16, 500, total_color)
        )
        field_hint('Ajuste quanto cada pergunta vale. A soma precisa bater com a nota máxima.')

        bank_by_id = {p['id']: p for p in form_state['question_bank']}

        def change_score(question_id, value):
            form_state['scores'][question_id] = round(float(value or 0), 2)
            selected_scores_list.refresh()

        with ui.column().classes('w-full').style('gap: 8px;'):
            for question_id in selected:
                question = bank_by_id.get(question_id, {'enunciado': question_id})
                text = question['enunciado']
                if len(text) > 80:
                    text = text[:77] + '...'
                with ui.element('div').classes('w-full').style(inner_card_style):
                    with ui.row().classes('w-full items-center').style(f'gap: {section_gap}px;'):
                        ui.label(text).classes('flex-grow min-w-0').style(
                            cps.body_style(16, 400)
                        )
                        ui.number(
                            value=form_state['scores'].get(question_id, 0),
                            min=0,
                            step=0.5,
                            on_change=lambda e, pid=question_id: change_score(pid, e.value),
                        ).props('outlined dense').style('max-width: 110px;')

    @ui.refreshable
    def bank_questions_list():
        # lista de perguntas com checkbox no dialogo (4 por pagina)
        ui.label(
            f'{len(form_state["selected_questions"])} pergunta(s) selecionada(s)'
        ).style(cps.body_style(16, 400))

        questions = filter_bank_questions()
        if not questions:
            ui.label('Nenhuma pergunta encontrada.').style(cps.body_style(16, 400))
            return

        def change_selection(question_id, selected_flag):
            if selected_flag:
                form_state['selected_questions'].add(question_id)
            else:
                form_state['selected_questions'].discard(question_id)
            apply_default_scores()
            bank_questions_list.refresh()
            selected_scores_list.refresh()

        def go_to_bank_page(page_number):
            form_state['bank_page'] = page_number
            bank_questions_list.refresh()

        form_state['bank_page'] = max(
            1, min(form_state['bank_page'], pag.get_total_pages(len(questions), QUESTIONS_PER_PAGE))
        )
        page_questions = pag.paginate_rows(
            questions, form_state['bank_page'], QUESTIONS_PER_PAGE
        )

        with ui.column().classes('w-full').style('gap: 8px;'):
            for question in page_questions:
                with ui.element('div').classes('w-full').style(inner_card_style):
                    with ui.row().classes('w-full items-start').style(f'gap: {section_gap}px;'):
                        ui.checkbox(
                            value=question['id'] in form_state['selected_questions'],
                            on_change=lambda e, pid=question['id']: change_selection(pid, e.value),
                        ).classes('task-form-check shrink-0')
                        with ui.column().classes('flex-grow min-w-0').style('gap: 4px;'):
                            ui.label(question['enunciado']).style(
                                cps.body_style(16, 500, cps.COLOR_BLUE)
                            )
                            ui.label(
                                f'{question["categoria"]} · {question["tipo"]} · '
                                f'{question["dificuldade"]}'
                            ).style(cps.body_style(16, 400))
                        async def open_preview(p=question):
                            await preview_question(p)

                        with ui.button(on_click=open_preview).props('flat dense round').classes(
                            'shrink-0'
                        ).style(
                            f'color: {cps.COLOR_BLUE}; min-width: 36px; min-height: 36px;'
                        ).tooltip('Visualizar pergunta'):
                            ui.element('i').classes('fa-solid fa-eye').style('font-size: 15px;')

        total_pages = pag.get_total_pages(len(questions), QUESTIONS_PER_PAGE)
        if total_pages > 1:
            with ui.row().classes('w-full items-center justify-center').style('gap: 8px;'):
                for page_number in range(1, total_pages + 1):
                    selected = page_number == form_state['bank_page']
                    button = ui.button(
                        str(page_number),
                        on_click=lambda n=page_number: go_to_bank_page(n),
                    ).props('flat no-caps unelevated')
                    button.style(pag.page_button_style(selected))

    # deixa o fundo igual às outras telas
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_manage_panel_css(page_width)

    def build_filter_body():
        nonlocal select_status, select_turma
        select_status = ui.select(
            options=STATUS_FILTERS,
            value=filter_state['status_filter'],
            label='Status',
            on_change=lambda e: apply_filter(status_filter=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')

        select_turma = ui.select(
            options=['Todas as turmas'],
            value=filter_state['class_name'],
            label='Turma',
            on_change=lambda e: apply_filter(class_name=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')

    filters_dialog, btn_clear_filters = create_filter_dialog(
        clear_filters,
        card_style,
        build_filter_body,
        section_gap=section_gap,
    )

    # dialogo para visualizar pergunta antes de adicionar na tarefa
    with ui.dialog().props('no-refocus') as preview_dialog, ui.element('div').style(
        f'{cps.card_style()} max-width: 560px; width: 100%; '
        f'display: flex; flex-direction: column; gap: {section_gap}px; '
        'max-height: 80vh; overflow-y: auto;'
    ):
        ui.label('Visualizar pergunta').style(cps.title_style(3))
        preview_area = ui.column().classes('w-full').style('gap: 8px;')
        ui.label(
            'Em tarefas não há dicas textuais nem opção de retirar 2 alternativas.'
        ).style(cps.body_style(14, 400))
        cps.outline_button('Fechar', preview_dialog.close)

    # dialogo para adicionar ou editar tarefa
    with ui.dialog().props('no-refocus') as task_dialog, ui.element('div').classes(
        'dialog-tarefa-card'
    ).style(
        f'{cps.card_style()} max-width: 720px; width: 100%; '
        'max-height: 90vh; overflow-y: auto; display: flex; flex-direction: column; '
        f'gap: {cps.BLOCK_GAP}px;'
    ):
        with ui.column().classes('w-full').style('gap: 6px;'):
            dialog_title = ui.label('Adicionar tarefa').style(cps.title_style(3))
            ui.label(
                'Crie uma nova tarefa ou edite uma existente.'
            ).style(cps.body_style(16, 400))

        with ui.column().classes('w-full dialog-tarefa-form'):
            with ui.column().classes('w-full secao-dialog-campo'):
                field_label('Título')
                field_hint('Nome da tarefa que os alunos vão ver.')
                title_input = ui.input(
                    placeholder='Digite o título da tarefa...',
                ).props('outlined dense').classes('w-full manage-acess-campo')

            with ui.column().classes('w-full secao-dialog-campo'):
                field_label('Descrição')
                field_hint('Texto opcional com orientações para a turma.')
                description_input = ui.textarea(
                    placeholder='Descreva a tarefa...',
                ).props('outlined dense').classes('w-full manage-acess-campo')

            with ui.column().classes('w-full secao-dialog-campo'):
                field_label('Turma e prazo')
                field_hint('Selecione a turma e a data limite de entrega.')
                with ui.element('div').classes('linha-campos'):
                    class_select_form = ui.select(
                        options=[],
                        label='Turma',
                    ).props('outlined dense').classes('campo-linha manage-acess-campo')
                    deadline_input = ui.input(
                        label='Prazo',
                    ).props('type=date outlined dense').classes('campo-linha manage-acess-campo')

            with ui.column().classes('w-full secao-dialog-campo'):
                field_label('Configurações')
                field_hint(
                    'Nota máxima, tempo limite e tentativas. '
                    'Tarefas não permitem dicas (textual nem de retirar 2 alternativas).'
                )
                with ui.element('div').classes('linha-campos'):
                    max_score_input = ui.number(
                        label='Nota máxima',
                        value=10,
                        min=0,
                        step=0.5,
                        on_change=lambda e: (
                            apply_default_scores(),
                            selected_scores_list.refresh(),
                        ),
                    ).props('outlined dense').classes('campo-linha manage-acess-campo')
                    time_input = ui.number(
                        label='Tempo limite (min)',
                        value=30,
                        min=0,
                    ).props('outlined dense').classes('campo-linha manage-acess-campo')
                    attempts_input = ui.number(
                        label='Tentativas',
                        value=1,
                        min=1,
                    ).props('outlined dense').classes('campo-linha manage-acess-campo')

            with ui.column().classes('w-full secao-dialog-campo'):
                field_label('Perguntas do banco')
                field_hint(
                    'Use o botão de visualizar para conferir a pergunta antes de marcar. '
                    'Depois ajuste a pontuação de cada uma — a soma deve ser a nota máxima.'
                )
                with ui.element('div').classes('linha-campos'):
                    bank_search_input = ui.input(
                        placeholder='Pesquisar pergunta...',
                        on_change=lambda e: (
                            form_state.update(bank_search=e.value, bank_page=1),
                            bank_questions_list.refresh(),
                        ),
                    ).props('outlined dense').classes('campo-linha manage-acess-campo')
                    bank_category_select = ui.select(
                        options=['Todas as categorias'],
                        value='Todas as categorias',
                        label='Categoria',
                        on_change=lambda e: (
                            form_state.update(bank_category=e.value, bank_page=1),
                            bank_questions_list.refresh(),
                        ),
                    ).props('outlined dense').classes('campo-linha manage-acess-campo')
                bank_questions_list()
                selected_scores_list()

        dialog_button_style = (
            'min-width: 168px; min-height: 48px; box-sizing: border-box; '
            'display: inline-flex; align-items: center; justify-content: center;'
        )
        with ui.row().classes('w-full justify-end items-center').style(f'gap: {section_gap}px;'):
            cancel_btn = cps.outline_button('Cancelar', task_dialog.close)
            cancel_btn.style(dialog_button_style)
            save_btn = cps.primary_button('Salvar tarefa', save_task)
            save_btn.style(dialog_button_style)

    # coluna que ocupa a tela inteira (menos a faixa vermelha)
    with ui.column().classes('w-full items-center painel-manage-acess').style(
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        'padding: 16px 24px; '
        'box-sizing: border-box; '
        'overflow: hidden; '
        'display: flex; flex-direction: column; '
        'gap: 28px;'
    ):
        with ui.element('div').classes('area-central').style(
            f'max-width: {page_width}px; box-sizing: border-box; width: 100%;'
        ):
            def go_to_homepage():
                ui.navigate.to('/homepage_teacher')

            layout.page_toolbar(go_to_homepage)


            layout.page_title_block('Gerenciamento de tarefas', 'Consulte, cadastre e acompanhe as tarefas das suas turmas.')

        # busca, filtros e tabela
        with ui.element('div').classes('area-central-conteudo w-full').style(
            'flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 16px;'
        ):
            # barra de pesquisa
            with ui.row().classes('w-full shrink-0 barra-ferramentas items-center'):
                with ui.element('div').classes('w-full'):
                    def build_search():
                        nonlocal search_input
                        search_input = ui.input(
                            placeholder='Pesquisar tarefa...',
                            value=state['search'],
                            on_change=on_search,
                        ).props('outlined dense').classes(
                            'w-full manage-acess-campo manage-acess-busca'
                        )
                        with search_input.add_slot('prepend'):
                            ui.element('i').classes('fa-solid fa-magnifying-glass')

                    filters_btn, filters_badge = build_search_filter_bar(
                        build_search,
                        open_filters,
                        classes=FILTER_CLASSES_PT,
                    )

                update_filter_buttons()

            # tabela com as tarefas do professor
            with ui.column().classes('w-full secao-tabelas'):
                with ui.element('div').classes('w-full manage-acess-painel'):
                    with ui.element('div').classes('w-full manage-acess-card-tabela').style(card_style):
                        with ui.element('div').classes('manage-acess-card-topo w-full'):
                            with ui.row().classes('w-full items-center justify-between'):
                                ui.label('Minhas tarefas').style(cps.title_style(3))
                                create_new_button('Nova tarefa', open_task_dialog)

                        with ui.element('div').classes('manage-acess-card-corpo w-full'):
                            tasks_table = ui.table(
                                columns=[
                                    {'name': 'titulo', 'label': 'Título', 'field': 'titulo', 'align': 'left'},
                                    {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
                                    {'name': 'turma', 'label': 'Turma', 'field': 'turma', 'align': 'left'},
                                    {'name': 'prazo', 'label': 'Prazo', 'field': 'prazo', 'align': 'left'},
                                    {'name': 'entrega', 'label': 'Entrega', 'field': 'entrega', 'align': 'center'},
                                    {'name': 'num_questoes', 'label': 'Questões', 'field': 'num_questoes', 'align': 'center'},
                                    {'name': 'tema_label', 'label': 'Tema', 'field': 'tema_label', 'align': 'left'},
                                    {
                                        'name': 'acoes',
                                        'label': 'Ações',
                                        'field': 'acoes',
                                        'align': 'left',
                                        'classes': 'coluna-acoes',
                                        'headerClasses': 'coluna-acoes',
                                    },
                                ],
                                rows=[],
                                row_key='_key',
                            ).classes('w-full manage-acess-table').props(
                                f'no-data-label="{EMPTY_TABLE_MESSAGE}"'
                            )
                            tasks_table.add_slot('body-cell-status', slot_status)
                            tasks_table.add_slot('body-cell-acoes', slot_actions)
                            bind_table_event(tasks_table, 'editar', edit_task)
                            bind_table_event(tasks_table, 'excluir', delete_task)

                            pagination_area = ui.row().classes(
                                'w-full items-center justify-center manage-acess-paginacao shrink-0'
                            )

    async def init():
        await load_form_options()
        await load_data()

    await init()
