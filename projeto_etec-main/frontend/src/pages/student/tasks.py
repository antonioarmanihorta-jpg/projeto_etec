import asyncio
import inspect
import time

from nicegui import app, ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared.filter_dialog import create_filter_dialog
from src.shared.panel_styles import inject_manage_panel_css
from src.shared.search_filter_bar import build_search_filter_bar
from src.shared import pagination as pag
from src.shared.table_utils import bind_table_event, get_table_row
from src.pages.student.question_random import association_to_game, multiple_choice_to_game

# tamanhos usados para centralizar a pagina
page_width = cps.PAGE_WIDTH
section_gap = cps.SECTION_GAP

# opcoes de status no filtro
STATUS_OPTIONS = ['Todas', 'Pendente', 'Em andamento', 'Concluída', 'Encerrada']

BUTTON_LABELS = {
    'Pendente': 'Acessar tarefa',
    'Em andamento': 'Acessar tarefa',
    'Concluída': 'Ver resultado',
    'Encerrada': 'Encerrada',
}

EMPTY_TABLE_MESSAGE = 'Nenhuma tarefa encontrada.'

CARD_STYLE = (
    f'background: {cps.COLOR_WHITE}; '
    'border-radius: clamp(10px, 1.2vh, 14px); '
    'padding: clamp(16px, 2vh, 24px); '
    'width: 100%; '
    'box-sizing: border-box; '
    'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
    'border: 1px solid rgba(0, 92, 109, 0.10);'
)

# colunas da tabela de tarefas
TASK_COLUMNS = [
    {'name': 'title', 'label': 'Título', 'field': 'title', 'align': 'left'},
    {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
    {'name': 'topic', 'label': 'Conteúdo', 'field': 'topic', 'align': 'left'},
    {'name': 'deadline', 'label': 'Prazo', 'field': 'deadline', 'align': 'center'},
    {'name': 'questions', 'label': 'Questões', 'field': 'questions', 'align': 'center'},
    {'name': 'grade', 'label': 'Nota', 'field': 'grade', 'align': 'center'},
    {'name': 'attempts', 'label': 'Tentativas', 'field': 'attempts', 'align': 'center'},
    {'name': 'action', 'label': 'Ação', 'field': 'action', 'align': 'center'},
]

# html do botao de acao em cada linha da tabela (o NiceGUI usa Vue aqui)
ACTION_SLOT = f'''
    <q-td :props="props">
        <q-btn flat dense unelevated no-caps
               :disable="props.row.status === 'Encerrada'
                   || (props.row.attempts === '0' && props.row.status !== 'Concluída')"
               :style="props.row.status === 'Encerrada'
                   || (props.row.attempts === '0' && props.row.status !== 'Concluída')
                   ? 'color: {cps.COLOR_TEXT}; text-transform: none; padding: 4px 8px; opacity: 0.6;'
                   : 'background-color: {cps.COLOR_RED}; color: {cps.COLOR_WHITE}; border-radius: 8px; padding: 4px 12px; text-transform: none;'"
               @click.stop="$parent.$emit('action', props.row)">
            {{{{ props.row.action }}}}
        </q-btn>
    </q-td>
'''


# --- funcoes auxiliares ---




def get_row_id(row):
    # garante que o id da linha seja numero (a tabela as vezes manda texto)
    return int(row['id'])


def get_task_by_id(tasks, task_id):
    # busca a tarefa original da api pelo id da linha da tabela
    try:
        task_id = int(task_id)
    except (TypeError, ValueError):
        return None
    for task in tasks:
        if int(task['id']) == task_id:
            return task
    return None


def resolve_task(row, tasks):
    # encontra a tarefa completa a partir do clique na tabela
    if not row or 'id' not in row:
        return None

    task = get_task_by_id(tasks, get_row_id(row))
    if task:
        return task

    if row.get('titulo'):
        return row

    # a tabela as vezes manda so as colunas visiveis
    try:
        return {
            'id': get_row_id(row),
            'titulo': row.get('title', ''),
            'status': row.get('status', ''),
            'tentativas_restantes': int(row.get('attempts', 0) or 0),
            'nota': None,
        }
    except (TypeError, ValueError):
        return None



def format_topic(task):
    # mostra o conteudo da tarefa ou "Geral" se nao tiver tema
    topic = task.get('tema')
    if topic and topic != '—':
        return topic
    return 'Geral'


def format_grade(task):
    # mostra a nota final ou traco se ainda nao tiver
    if task['status'] == 'Concluída' and task['nota'] is not None:
        return f'{task["nota"]}/{task["nota_maxima"]}'
    return '—'


def format_questions_count(task):
    # mostra o total de questoes da tarefa
    if task['num_questoes']:
        return str(task['num_questoes'])
    return '—'


def filter_tasks(tasks, status_filter, search_text):
    # filtra por status e pelo texto da busca
    result = tasks

    if status_filter != 'Todas':
        filtered = []
        for task in result:
            if task['status'] == status_filter:
                filtered.append(task)
        result = filtered

    text = search_text.strip().lower()
    if text:
        filtered = []
        for task in result:
            title = task['titulo'].lower()
            topic = (task.get('tema') or '').lower()
            if text in title or text in topic:
                filtered.append(task)
        result = filtered

    return result


def count_active_filters(filters):
    # conta filtros diferentes do padrao
    if filters['status'] != 'Todas':
        return 1
    return 0


def task_to_row(task):
    # monta uma linha da tabela (mantem os dados originais da api)
    return {
        **task,
        'title': task['titulo'],
        'topic': format_topic(task),
        'status': task['status'],
        'deadline': task['prazo'],
        'questions': format_questions_count(task),
        'attempts': str(task['tentativas_restantes']),
        'grade': format_grade(task),
        'action': BUTTON_LABELS[task['status']],
    }


def parse_game_questions(game):
    # aceita o formato do endpoint /jogo ou uma lista pronta
    if not game:
        return []
    if isinstance(game, list):
        raw_items = game
    else:
        raw_items = game.get('questoes') or []

    questions = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if item.get('dados'):
            questions.append(item['dados'])
        elif item.get('tipo') and item.get('pergunta'):
            questions.append(item)
    return questions


async def build_questions_from_refs(refs, token):
    # carrega cada questao a partir das referencias mc- / assoc-
    if not refs:
        return []

    async def load_one(item):
        ref = str(item.get('id') or '').strip()
        if ref.startswith('mc-'):
            data = await api_client.buscar_multipla_async(int(ref[3:]), token)
            return multiple_choice_to_game(data)
        if ref.startswith('assoc-'):
            data = await api_client.buscar_associacao_async(int(ref[6:]), token)
            return association_to_game(data)
        return None

    results = await asyncio.gather(*[load_one(item) for item in refs])
    return [question for question in results if question]


def collect_question_refs(task=None, detail=None):
    # junta as referencias da lista local e do detalhe da api
    refs = []
    if task:
        refs = task.get('perguntas') or []
    if not refs and detail:
        refs = detail.get('perguntas') or []
    return refs


async def load_task_game(task_id, token, task=None):
    # prepara as questoes para o jogo
    game_meta = {
        'titulo': (task or {}).get('titulo', ''),
        'tempo_limite': (task or {}).get('tempo_limite') or 30,
    }

    # 1 - endpoint do backend que ja traz tudo pronto
    try:
        game = await api_client.preparar_jogo_tarefa_async(task_id, token)
        questions = parse_game_questions(game)
        if questions:
            game_meta['titulo'] = game.get('titulo') or game_meta['titulo']
            game_meta['tempo_limite'] = game.get('tempo_limite') or game_meta['tempo_limite']
            return questions, game_meta
    except Exception:
        pass

    # 2 - monta pelas referencias da lista ou do detalhe
    refs = collect_question_refs(task=task)
    if not refs:
        detail = await api_client.buscar_tarefa_aluno_async(task_id, token)
        game_meta['titulo'] = detail.get('titulo') or game_meta['titulo']
        game_meta['tempo_limite'] = detail.get('tempo_limite') or game_meta['tempo_limite']
        refs = collect_question_refs(detail=detail)

    questions = await build_questions_from_refs(refs, token)
    return questions, game_meta


async def start_task_match(questions, token):
    # tenta modo Tarefa; se o backend ainda nao tiver, usa Filtrado
    payload = {
        'modo': 'Tarefa',
        'tipo': match_question_type(questions),
        'dificuldade': 'Médio',
        'num_questoes': len(questions),
    }
    try:
        return await api_client.iniciar_partida_async(payload, token)
    except Exception as error:
        if 'modo' not in str(error).lower() and 'inválido' not in str(error).lower():
            raise
        payload['modo'] = 'Filtrado'
        return await api_client.iniciar_partida_async(payload, token)


def match_question_type(questions):
    # define se a partida e mais de multipla escolha ou associacao
    multiple_choice_count = 0
    association_count = 0
    for question in questions:
        if question['tipo'] == 'multipla_escolha':
            multiple_choice_count += 1
        else:
            association_count += 1
    if multiple_choice_count >= association_count:
        return 'Múltipla escolha'
    return 'Associação'


@ui.page('/tasks')
async def tasks_page():
    # verifica login
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    # estado da pagina
    state = {
        'tasks': [],
        'search': '',
    }

    filters = {
        'status': 'Todas',
    }

    # referencias dos botoes de filtro (preenchidas ao montar a tela)
    filters_btn = None
    filters_badge = None
    btn_clear_filters = None
    status_select = None

    def get_token():
        return session_token or api_client.obter_token()

    def update_filter_buttons():
        if not filters_btn:
            return
        active_count = count_active_filters(filters)
        if active_count > 0:
            filters_btn.classes(add='btn-filters-ativo')
        else:
            filters_btn.classes(remove='btn-filters-ativo')
        if filters_badge:
            filters_badge.set_visibility(active_count > 0)
            filters_badge.set_text(str(active_count))
        if btn_clear_filters:
            btn_clear_filters.set_visibility(active_count > 0)

    def update_table():
        tasks = filter_tasks(state['tasks'], filters['status'], state['search'])
        rows = []
        for task in tasks:
            rows.append(task_to_row(task))
        tasks_table.rows = rows

    def on_filter_change(field, value):
        filters[field] = value
        update_filter_buttons()
        update_table()

    def clear_filters():
        status_select.set_value('Todas')
        filters['status'] = 'Todas'
        update_filter_buttons()
        update_table()

    def open_filters():
        filters_dialog.open()

    def on_search(event):
        state['search'] = event.value
        update_table()

    async def open_task(task):
        # trata cada status de forma diferente
        if task['status'] == 'Encerrada':
            ui.notify('Esta tarefa está encerrada e não pode mais ser respondida', color='warning')
            return

        if task['status'] == 'Concluída':
            if task['nota'] is not None:
                grade = f'{task["nota"]}/{task["nota_maxima"]}'
            else:
                grade = '—'
            ui.notify(f'Nota final (melhor tentativa): {grade} — {task["titulo"]}', color='info')
            return

        if task['tentativas_restantes'] <= 0:
            ui.notify('Você não tem mais tentativas disponíveis para esta tarefa', color='warning')
            return

        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')

            questions, game = await load_task_game(task['id'], token, task)
            if not questions:
                if task.get('num_questoes', 0) > 0:
                    ui.notify(
                        'Não foi possível carregar as questões desta tarefa. '
                        'Atualize a página e tente novamente.',
                        color='warning',
                    )
                else:
                    ui.notify('Esta tarefa não possui questões disponíveis', color='warning')
                return

            match = await start_task_match(questions, token)

            # salva os dados e abre a tela de questoes
            app.storage.user['partida_jogo'] = {
                'perguntas': questions,
                'partida_id': match['id'],
                'inicio': time.time(),
                'tarefa_id': task['id'],
                'titulo_tarefa': game.get('titulo') or task.get('titulo', ''),
                'tempo_limite': game.get('tempo_limite') or task.get('tempo_limite') or 30,
            }
            ui.navigate.to('/question_random')
        except Exception as error:
            show_error(error)

    async def on_action_click(row):
        task = resolve_task(row, state['tasks'])
        if not task:
            ui.notify('Tarefa não encontrada.', color='warning')
            return
        await open_task(task)

    async def load_data():
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')
            state['tasks'] = await api_client.listar_tarefas_aluno_async(token)
            update_table()
        except Exception as error:
            show_error(error)

    # deixa o fundo igual às outras telas
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_manage_panel_css(page_width)

    def build_filter_body():
        nonlocal status_select
        status_select = ui.select(
            options=STATUS_OPTIONS,
            value=filters['status'],
            label='Status',
            on_change=lambda e: on_filter_change('status', e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')

    filters_dialog, btn_clear_filters = create_filter_dialog(
        clear_filters,
        CARD_STYLE,
        build_filter_body,
        section_gap=section_gap,
    )

    # coluna principal (menos a faixa vermelha do topo)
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
            f'max-width: {page_width}px; box-sizing: border-box; width: 100%; shrink: 0;'
        ):
            def go_home():
                ui.navigate.to('/homepage_student')

            layout.page_toolbar(go_home)


            layout.page_title_block('Minhas tarefas', 'Acompanhe prazos, progresso e resultados das suas tarefas.')

        # area com busca, filtros e tabela
        with ui.element('div').classes('area-central-conteudo w-full').style(
            'box-sizing: border-box; flex: 1; min-height: 0; '
            'display: flex; flex-direction: column; gap: 12px;'
        ):
            # barra de busca e botao de filtros
            with ui.row().classes('w-full shrink-0 flex-wrap items-center barra-ferramentas').style(
                f'gap: {section_gap}px;'
            ):
                def build_search():
                    search_input = ui.input(
                        placeholder='Pesquisar tarefa...',
                        value=state['search'],
                        on_change=on_search,
                    ).props('outlined dense').classes('w-full manage-acess-campo manage-acess-busca')
                    with search_input.add_slot('prepend'):
                        ui.element('i').classes('fa-solid fa-magnifying-glass')

                filters_btn, filters_badge = build_search_filter_bar(build_search, open_filters)

            # tabela de tarefas
            with ui.element('div').classes('w-full manage-acess-painel'):
                with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                    with ui.element('div').classes('manage-acess-card-topo w-full'):
                        ui.label('Tarefas').style(
                            cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px);')
                        )
                    with ui.element('div').classes('manage-acess-card-corpo w-full'):
                        tasks_table = ui.table(
                            columns=TASK_COLUMNS,
                            rows=[],
                            row_key='id',
                        ).classes('w-full manage-acess-table').props(
                            f'no-data-label="{EMPTY_TABLE_MESSAGE}"'
                        )
                        tasks_table.add_slot('body-cell-action', ACTION_SLOT)
                        bind_table_event(tasks_table, 'action', on_action_click)

    # busca os dados ao abrir a pagina
    await load_data()
