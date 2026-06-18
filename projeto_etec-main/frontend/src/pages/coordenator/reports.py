from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.panel_controls import apply_tab_button_style, create_tab_button
from src.shared.filter_dialog import create_filter_dialog
from src.shared.panel_styles import inject_manage_panel_css
from src.shared.report_helpers import (
    aggregate_by_field,
    average_hit_rate,
    average_task_score,
    build_teacher_rows,
    count_coordinator_report_filters,
    field_columns,
    filter_by_teacher,
    filter_by_topic,
    filter_students,
    recalculate_student_metrics,
    task_delivery_rate,
    teachers_summary,
)
from src.shared.search_filter_bar import build_search_filter_bar
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared import pagination as pag
from src.shared.table_utils import bind_table_event, get_table_row

# niveis de dificuldade das questoes (vindos do backend)
DIFFICULTIES = ['Fácil', 'Médio', 'Difícil']

# abas do relatorio e o icone de cada uma
TAB_OPTIONS = ['Geral', 'Questão', 'Conteúdo', 'Aluno', 'Professores']
TAB_ICONS = {
    'Geral': 'fa-chart-pie',
    'Questão': 'fa-circle-question',
    'Conteúdo': 'fa-book',
    'Aluno': 'fa-user-graduate',
    'Professores': 'fa-chalkboard-user',
}

page_width = cps.PAGE_WIDTH
section_gap = cps.SECTION_GAP
EMPTY_TABLE_MESSAGE = 'Nenhum dado encontrado.'

# estilo do card branco usado nas secoes
CARD_STYLE = (
    f'background: {cps.COLOR_WHITE}; '
    'border-radius: clamp(10px, 1.2vh, 14px); '
    'padding: clamp(16px, 2vh, 24px); '
    'width: 100%; '
    'box-sizing: border-box; '
    'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
    'border: 1px solid rgba(0, 92, 109, 0.10);'
)

# colunas da tabela "questoes por professor" na aba Professores
TEACHER_QUESTIONS_COLUMNS = [
    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
    {'name': 'questoes', 'label': 'Questões', 'field': 'questoes', 'align': 'center'},
    {'name': 'multipla', 'label': 'Múltipla escolha', 'field': 'Múltipla escolha', 'align': 'center'},
    {'name': 'associacao', 'label': 'Associação', 'field': 'Associação', 'align': 'center'},
    {'name': 'problemas', 'label': 'Com problema', 'field': 'problemas', 'align': 'center'},
]

# colunas da tabela de indicadores na aba Professores
TEACHER_INDICATOR_COLUMNS = [
    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
    {'name': 'acerto_medio', 'label': 'Acerto médio', 'field': 'acerto_medio', 'align': 'center'},
    {'name': 'tarefas', 'label': 'Tarefas', 'field': 'tarefas', 'align': 'center'},
    {'name': 'entrega', 'label': 'Taxa de entrega', 'field': 'entrega', 'align': 'center'},
    {'name': 'desempenho', 'label': 'Desempenho nas tarefas', 'field': 'desempenho', 'align': 'center'},
]

# estilo dos quadradinhos de numero dentro do panorama
INNER_CARD_STYLE = (
    f'background-color: {cps.COLOR_NEUTRAL_BG}; border-radius: 8px; '
    f'border: 2px solid {cps.COLOR_ACCENT}; padding: 12px; box-sizing: border-box;'
)


# --- funcoes de filtro e calculo (trabalham com os dados da API) ---


def create_table(columns, rows, row_key, empty_message=EMPTY_TABLE_MESSAGE):
    # tabela padrao do relatorio
    return ui.table(
        columns=columns,
        rows=rows,
        row_key=row_key,
    ).classes('w-full manage-acess-table').props(f'no-data-label="{empty_message}"')


# --- partes visuais reutilizadas (cards, graficos, tabelas) ---


def metric_cell(label, value, detail='', color=cps.COLOR_BLUE):
    # um quadradinho com numero (usado no panorama)
    with ui.element('div').classes('flex-1').style(
        f'{INNER_CARD_STYLE} min-width: 150px; display: flex; '
        'flex-direction: column; align-items: center; gap: 4px; text-align: center;'
    ):
        ui.label(label).style(cps.body_style(14, 500, cps.COLOR_BLUE))
        ui.label(str(value)).style(cps.title_style(2, color=color))
        if detail:
            ui.label(detail).style(cps.body_style(14, 400))


def block_divider():
    ui.element('div').style('width: 100%; height: 1px; background: rgba(0, 92, 109, 0.12);')


def overview_block(title, subtitle, metrics, extra_content=None):
    # card com titulo, numeros em cima e conteudo extra embaixo (opcional)
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(cps.title_style(3))
            ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full').style(
            f'display: flex; flex-direction: column; gap: {cps.BLOCK_GAP}px;'
        ):
            with ui.row().classes('w-full flex-wrap').style(f'gap: {section_gap}px;'):
                for metric in metrics:
                    label, value = metric[0], metric[1]
                    detail = metric[2] if len(metric) > 2 else ''
                    color = metric[3] if len(metric) > 3 else cps.COLOR_BLUE
                    metric_cell(label, value, detail, color)
            if extra_content:
                block_divider()
                extra_content()


def class_overview_block(
    class_average, above_count, below_count,
    participation_pct, participants, total_students, score_distribution,
):
    # panorama + grafico de barras da aba Geral
    overview_block(
        'Panorama da turma',
        'Indicadores gerais do desempenho com os filtros aplicados.',
        [
            ('Média da turma', class_average, 'referência da turma'),
            ('Acima da média', above_count, 'alunos'),
            ('Abaixo da média', below_count, 'alunos', cps.COLOR_RED),
            ('Participação', f'{participation_pct}%', f'{participants} de {total_students} alunos'),
        ],
    )

    chart_section(
        'Distribuição de notas',
        'Quantidade de alunos por faixa de acertos considerando os filtros aplicados.',
        {
            'tooltip': {'trigger': 'axis'},
            'xAxis': {
                'type': 'category',
                'data': ['0-20', '21-40', '41-60', '61-80', '81-100'],
            },
            'yAxis': {'type': 'value', 'name': 'Alunos', 'minInterval': 1},
            'series': [{
                'data': list(score_distribution),
                'type': 'bar',
                'itemStyle': {'color': cps.COLOR_BLUE},
            }],
        },
    )


def empty_section(message, title='Sem dados', subtitle=''):
    # card avisando que nao ha dados para mostrar
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(
                cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
            )
            if subtitle:
                ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            ui.label(message).style(cps.body_style(16, 400))


def chart_section(title, subtitle, options):
    # card com grafico ECharts
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(
                cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
            )
            ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            ui.echart(options).classes('w-full').style('min-height: 280px;')


def scroll_panel(content_fn):
    # area com scroll para caber varias secoes na aba
    with ui.element('div').classes('w-full manage-acess-painel report-painel-scroll').style(
        'flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; display: flex; '
        f'flex-direction: column; gap: {cps.BLOCK_GAP}px; scroll-behavior: smooth;'
    ):
        content_fn()


def table_section(
    title,
    subtitle,
    columns,
    rows,
    row_key='professor',
    empty_message=EMPTY_TABLE_MESSAGE,
):
    # card com titulo + tabela
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(
                cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
            )
            ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            create_table(columns, rows, row_key, empty_message)


def topic_chart_options(topics):
    # configuracao do grafico de acerto por conteudo
    names = [topic['nome'] for topic in topics]
    values = [topic['acerto_pct'] for topic in topics]
    return {
        'tooltip': {'trigger': 'axis'},
        'xAxis': {
            'type': 'category',
            'data': names,
            'axisLabel': {'rotate': 30 if len(names) > 4 else 0},
        },
        'yAxis': {'type': 'value', 'name': 'Acerto (%)', 'max': 100},
        'series': [{
            'data': values,
            'type': 'bar',
            'itemStyle': {'color': cps.COLOR_BLUE},
        }],
    }


@ui.page('/reports')
async def coordinator_reports_page():

    # verifica login antes de abrir a pagina
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    # dados carregados da API, aba aberta e mensagem de erro
    state = {'data': None, 'tab': 'Geral', 'search': '', 'error': None}
    tab_buttons = {}
    filters_btn = None
    filters_badge = None
    btn_clear_filters = None
    search_input = None
    teacher_select = None
    class_select = None
    student_select = None
    topic_select = None
    assessment_select = None
    date_from_input = None
    date_to_input = None

    # filtros escolhidos pelo coordenador (comecam em "Todos")
    filters = {
        'teacher': 'Todos os professores',
        'class_name': 'Todas as turmas',
        'student': 'Todos os alunos',
        'topic': 'Todas os temas',
        'assessment': 'Todos os tipos',
        'date_from': '',
        'date_to': '',
    }

    def get_token():
        return session_token or api_client.obter_token()

    def show_loading_or_error():
        # mostra "carregando" ou mensagem de erro no lugar do painel
        if state.get('error'):
            ui.label(f'Erro ao carregar relatório: {state["error"]}').style(
                cps.body_style(16, 400, cps.COLOR_RED)
            )
            return True
        if not state.get('data'):
            ui.label('Carregando relatório...').style(cps.body_style(16, 400))
            return True
        return False

    async def load_report_data():
        # busca o relatorio no backend e preenche os selects de filtro
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')
            state['data'] = await api_client.relatorio_coordenador_async(token)
            state['error'] = None
        except Exception as error:
            state['data'] = None
            state['error'] = str(error)
            show_error(error)
            refresh_panels()
            return

        try:
            # atualiza as opcoes dos filtros com o que veio da API
            raw = state['data']
            teacher_select.set_options(['Todos os professores'] + raw['professores'])
            class_select.set_options(['Todas as turmas'] + raw['turmas'])
            student_select.set_options(['Todos os alunos'] + raw['alunos'])
            topic_select.set_options(['Todas os temas'] + raw['temas'])
        except Exception as error:
            show_error(f'Filtros: {error}')

        refresh_panels()

    def refresh_panels():
        # atualiza todas as abas depois de mudar filtro ou busca
        for panel in (
            general_panel,
            questions_panel,
            content_panel,
            student_panel,
            teachers_panel,
        ):
            try:
                panel.refresh()
            except Exception as error:
                show_error(f'Painel: {error}')

    def get_filtered_data():
        # aplica filtros e recalcula numeros antes de mostrar nas abas
        if not state['data']:
            return None
        raw = state['data']

        questions = filter_by_teacher(raw['questoes'], filters['teacher'])
        questions = filter_by_topic(questions, filters['topic'])
        tasks = filter_by_teacher(raw['tarefas'], filters['teacher'])
        if filters['class_name'] != 'Todas as turmas':
            tasks = [task for task in tasks if task['turma'] == filters['class_name']]
        problem_questions = filter_by_teacher(raw['questoes_problema'], filters['teacher'])
        problem_questions = filter_by_topic(problem_questions, filters['topic'])

        students = filter_students(raw['alunos_desempenho'], filters, state['search'])
        # recalcula media e grafico com base nos alunos filtrados
        class_average, score_distribution, students = recalculate_student_metrics(students)

        topics = raw['temas_relatorio']
        if filters['topic'] != 'Todas os temas':
            topics = [topic for topic in topics if topic['nome'] == filters['topic']]

        wrong_questions = raw['questoes_erradas']
        multiple_choice = raw.get('questoes_multipla', [])
        teacher_history = raw.get('historico_professores', [])
        top_topics = raw.get('temas_mais_acerto', [])

        if filters['topic'] != 'Todas os temas':
            wrong_questions = [
                question for question in wrong_questions
                if question.get('conteudo', question.get('tema')) == filters['topic']
            ]
            multiple_choice = [
                question for question in multiple_choice
                if question['conteudo'] == filters['topic']
            ]
        if filters['teacher'] != 'Todos os professores':
            teacher_history = [
                row for row in teacher_history if row['professor'] == filters['teacher']
            ]

        return {
            **raw,
            'questoes': questions,
            'tarefas': tasks,
            'questoes_problema': problem_questions,
            'alunos_desempenho': students,
            'media_turma': class_average,
            'distribuicao_notas': score_distribution,
            'temas_relatorio': topics,
            'questoes_erradas': wrong_questions,
            'questoes_multipla': multiple_choice,
            'historico_professores': teacher_history,
            'temas_mais_acerto': top_topics,
        }

    def on_search(event):
        state['search'] = event.value
        refresh_panels()

    def update_filter_buttons():
        if not filters_btn:
            return
        active_count = count_coordinator_report_filters(filters)
        if active_count > 0:
            filters_btn.classes(add='btn-filters-ativo')
        else:
            filters_btn.classes(remove='btn-filters-ativo')
        if filters_badge:
            filters_badge.set_visibility(active_count > 0)
            filters_badge.set_text(str(active_count))
        if btn_clear_filters:
            btn_clear_filters.set_visibility(active_count > 0)

    def on_filter_change(**kwargs):
        filters.update(kwargs)
        update_filter_buttons()
        refresh_panels()

    def clear_filters():
        # volta todos os filtros e a busca para o valor inicial
        state['search'] = ''
        search_input.set_value('')
        teacher_select.set_value('Todos os professores')
        class_select.set_value('Todas as turmas')
        student_select.set_value('Todos os alunos')
        topic_select.set_value('Todas os temas')
        assessment_select.set_value('Todos os tipos')
        date_from_input.set_value('')
        date_to_input.set_value('')
        filters.update(
            teacher='Todos os professores',
            class_name='Todas as turmas',
            student='Todos os alunos',
            topic='Todas os temas',
            assessment='Todos os tipos',
            date_from='',
            date_to='',
        )
        update_filter_buttons()
        refresh_panels()

    def select_tab(tab):
        # troca a aba visivel e destaca o botao certo
        state['tab'] = tab
        for option, button in tab_buttons.items():
            apply_tab_button_style(button, option == tab)
        panel_general.set_visibility(tab == 'Geral')
        panel_questions.set_visibility(tab == 'Questão')
        panel_content.set_visibility(tab == 'Conteúdo')
        panel_student.set_visibility(tab == 'Aluno')
        panel_teachers.set_visibility(tab == 'Professores')

    def open_filters():
        filters_dialog.open()

    @ui.refreshable
    def teachers_panel():
        # aba Professores: questoes, tarefas e historico
        if show_loading_or_error():
            return
        data = get_filtered_data()
        questions = data['questoes']
        tasks = data['tarefas']
        problem_questions = data['questoes_problema']
        summary = teachers_summary(questions, tasks, problem_questions)
        topic_rows, topic_names = aggregate_by_field(questions, 'categoria')
        difficulty_rows, _ = aggregate_by_field(questions, 'dificuldade', DIFFICULTIES)
        teacher_rows = build_teacher_rows(
            questions, problem_questions, tasks, data['professores'],
        )

        metrics = [
            ('Questões', summary['total'], 'no banco'),
            ('Tarefas', summary['tarefas'], 'cadastradas'),
            ('Com problema', summary['problemas'], 'questões', cps.COLOR_RED),
        ]
        if filters['teacher'] == 'Todos os professores':
            metrics.insert(1, ('Professores', summary['professores'], 'no relatório'))

        overview_block(
            'Panorama dos professores',
            'Resumo de questões, tarefas e problemas com os filtros aplicados.',
            metrics,
        )

        table_section(
            'Questões por professor e tipo',
            'Quantidade de questões de múltipla escolha e associação por professor.',
            TEACHER_QUESTIONS_COLUMNS,
            teacher_rows,
        )
        table_section(
            'Indicadores e tarefas',
            'Acerto médio, taxa de entrega e desempenho nas tarefas de cada professor.',
            TEACHER_INDICATOR_COLUMNS,
            teacher_rows,
        )
        table_section(
            'Distribuição por conteúdo',
            'Quantidade de questões cadastradas em cada conteúdo do banco.',
            [
                {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                *field_columns(topic_names),
                {'name': 'total', 'label': 'Total', 'field': 'total', 'align': 'center'},
            ],
            topic_rows,
        )
        table_section(
            'Distribuição por dificuldade',
            'Quantidade de questões em cada nível de dificuldade.',
            [
                {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                *field_columns(DIFFICULTIES),
                {'name': 'total', 'label': 'Total', 'field': 'total', 'align': 'center'},
            ],
            difficulty_rows,
        )

        history = data.get('historico_professores', [])
        if history:
            table_section(
                'Histórico recente dos professores',
                'Últimas tarefas publicadas e taxa de entrega por professor.',
                [
                    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                    {'name': 'data', 'label': 'Data', 'field': 'data', 'align': 'center'},
                    {'name': 'acao', 'label': 'Ação', 'field': 'acao', 'align': 'left'},
                    {'name': 'detalhe', 'label': 'Detalhe', 'field': 'detalhe', 'align': 'left'},
                ],
                [{**item, '_key': f'hist-{i}'} for i, item in enumerate(history)],
                row_key='_key',
            )
        else:
            empty_section(
                'Nenhuma atividade recente de professores no período filtrado.',
                title='Histórico recente dos professores',
                subtitle='Últimas tarefas publicadas e taxa de entrega.',
            )

        if problem_questions:
            table_section(
                f'Questões com problemas ({summary["problemas"]})',
                'Questões do banco que precisam de revisão antes de serem usadas.',
                [
                    {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                    {'name': 'enunciado', 'label': 'Enunciado', 'field': 'enunciado', 'align': 'left'},
                    {'name': 'categoria', 'label': 'Conteúdo', 'field': 'categoria', 'align': 'left'},
                    {'name': 'problema', 'label': 'Problema', 'field': 'problema', 'align': 'left'},
                ],
                problem_questions,
                row_key='id',
            )
        else:
            empty_section(
                'Nenhuma questão com problema no período filtrado.',
                title='Questões com problemas',
                subtitle='Questões do banco que precisam de revisão.',
            )

    @ui.refreshable
    def general_panel():
        # aba Geral: media da turma, grafico e lista de alunos
        if show_loading_or_error():
            return
        data = get_filtered_data()

        students = data['alunos_desempenho']
        class_average = data['media_turma']
        with_matches = [student for student in students if student['partidas'] > 0]
        above_count = sum(
            1 for student in with_matches if student['pontuacao_media'] > class_average
        )
        below_count = sum(
            1 for student in with_matches if student['pontuacao_media'] < class_average
        )
        total_students = len(students)
        participants = len(with_matches)
        participation_pct = round(participants / total_students * 100) if total_students else 0

        class_overview_block(
            class_average, above_count, below_count,
            participation_pct, participants, total_students,
            data['distribuicao_notas'],
        )

        table_section(
            'Desempenho dos alunos',
            'Lista completa de alunos com partidas, média de pontuação e comparativo com a turma.',
            [
                {'name': 'aluno', 'label': 'Aluno', 'field': 'aluno', 'align': 'left'},
                {'name': 'turma', 'label': 'Turma', 'field': 'turma', 'align': 'left'},
                {'name': 'partidas', 'label': 'Partidas', 'field': 'partidas', 'align': 'center'},
                {
                    'name': 'pontuacao_media',
                    'label': 'Pontuação média',
                    'field': 'pontuacao_media',
                    'align': 'center',
                },
                {'name': 'vs_media', 'label': 'VS média', 'field': 'vs_media', 'align': 'center'},
            ],
            students,
            row_key='id',
        )

    @ui.refreshable
    def questions_panel():
        # aba Questao: acerto por questao e alternativas escolhidas
        if show_loading_or_error():
            return
        data = get_filtered_data()
        questions = data['questoes']
        wrong_questions = data['questoes_erradas']
        multiple_choice = data.get('questoes_multipla', [])
        total_answers = sum(topic['respostas'] for topic in data['temas_relatorio'])
        hit_rate = average_hit_rate(questions)

        def show_wrong_questions_table():
            # tabela de questoes com maior taxa de erro (dentro do panorama)
            rows = [
                {**question, '_key': f'err-{index}'}
                for index, question in enumerate(wrong_questions)
            ]
            create_table(
                [
                    {'name': 'titulo', 'label': 'Questão', 'field': 'titulo', 'align': 'left'},
                    {
                        'name': 'conteudo',
                        'label': 'Conteúdo',
                        'field': 'conteudo',
                        'align': 'left',
                    },
                    {'name': 'erro_pct', 'label': 'Taxa de erro', 'field': 'erro_pct', 'align': 'center'},
                    {'name': 'erros', 'label': 'Erros', 'field': 'erros', 'align': 'center'},
                ],
                rows,
                '_key',
            )

        overview_block(
            'Panorama das questões',
            'Resumo do banco de questões e ranking das que têm maior taxa de erro.',
            [
                ('Questões no banco', len(questions), 'cadastradas'),
                ('Acerto médio', f'{hit_rate}%' if hit_rate is not None else '—', 'do banco'),
                ('Total de respostas', total_answers, 'registradas'),
            ],
            show_wrong_questions_table if wrong_questions else None,
        )

        questions_with_hit_rate = []
        for question in questions:
            questions_with_hit_rate.append({
                **question,
                'conteudo': question.get('categoria', '—'),
                '_key': f'q-{question["id"]}',
            })
        if questions_with_hit_rate:
            table_section(
                'Taxa de acerto por questão',
                'Percentual de acertos de cada questão considerando os filtros aplicados.',
                [
                    {'name': 'enunciado', 'label': 'Enunciado', 'field': 'enunciado', 'align': 'left'},
                    {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
                    {'name': 'tipo', 'label': 'Tipo', 'field': 'tipo', 'align': 'left'},
                    {'name': 'acerto', 'label': 'Taxa de acerto', 'field': 'acerto', 'align': 'center'},
                ],
                questions_with_hit_rate,
                row_key='_key',
            )

        if multiple_choice:
            mc_rows = []
            for question in multiple_choice:
                short_text = question['enunciado'][:100]
                if len(question['enunciado']) > 100:
                    short_text += '…'
                mc_rows.append({
                    **question,
                    'enunciado_curto': short_text,
                    '_key': f'mc-{question["id"]}',
                })
            table_section(
                'Alternativas escolhidas',
                'Distribuição de escolhas nas questões de múltipla escolha com respostas registradas.',
                [
                    {
                        'name': 'enunciado_curto',
                        'label': 'Questão',
                        'field': 'enunciado_curto',
                        'align': 'left',
                    },
                    {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
                    {'name': 'acerto_pct', 'label': 'Taxa de acerto', 'field': 'acerto_pct', 'align': 'center'},
                    {
                        'name': 'alternativas_escolhidas',
                        'label': 'Alternativas escolhidas',
                        'field': 'alternativas_escolhidas',
                        'align': 'left',
                    },
                ],
                mc_rows,
                row_key='_key',
            )
        else:
            empty_section(
                'Nenhuma questão de múltipla escolha com respostas registradas.',
                title='Alternativas escolhidas',
                subtitle='Distribuição de escolhas nas questões de múltipla escolha.',
            )

    @ui.refreshable
    def content_panel():
        # aba Conteudo: desempenho e grafico por conteudo
        if show_loading_or_error():
            return
        data = get_filtered_data()

        topics = data['temas_relatorio']
        topics_with_answers = [topic for topic in topics if topic['respostas'] > 0]
        total_answers = sum(topic['respostas'] for topic in topics)
        if topics_with_answers:
            average_hit = round(
                sum(topic['acerto_pct'] for topic in topics_with_answers) / len(topics_with_answers)
            )
        else:
            average_hit = None

        hardest_topics = []
        for topic in topics_with_answers:
            hardest_topics.append({
                'nome': topic['nome'],
                'erro_pct': f'{max(0, 100 - topic["acerto_pct"])}%',
                'respondidas': topic['respostas'],
            })
        hardest_topics.sort(key=lambda row: int(row['erro_pct'].replace('%', '')), reverse=True)
        hardest_topics = hardest_topics[:5]

        top_topics = data.get('temas_mais_acerto', [])

        overview_block(
            'Panorama dos conteúdos',
            'Indicadores gerais de acerto e volume de respostas com os filtros aplicados.',
            [
                ('Conteúdos', len(topics), 'no relatório'),
                (
                    'Acerto médio',
                    f'{average_hit}%' if average_hit is not None else '—',
                    'média dos conteúdos',
                ),
                ('Total de respostas', total_answers, 'registradas'),
            ],
        )

        if topics:
            topic_rows = []
            for index, topic in enumerate(topics):
                topic_rows.append({
                    **topic,
                    'acerto_label': f'{topic["acerto_pct"]}%',
                    '_key': f'tema-{index}',
                })
            table_section(
                'Desempenho por conteúdo',
                'Acerto, respostas e alunos em cada conteúdo considerando os filtros aplicados.',
                [
                    {'name': 'nome', 'label': 'Conteúdo', 'field': 'nome', 'align': 'left'},
                    {
                        'name': 'acerto_label',
                        'label': 'Acerto',
                        'field': 'acerto_label',
                        'align': 'center',
                    },
                    {
                        'name': 'respostas',
                        'label': 'Respostas',
                        'field': 'respostas',
                        'align': 'center',
                    },
                    {'name': 'alunos', 'label': 'Alunos', 'field': 'alunos', 'align': 'center'},
                ],
                topic_rows,
                row_key='_key',
            )
        else:
            empty_section(
                'Nenhum conteúdo com dados no período filtrado.',
                title='Desempenho por conteúdo',
                subtitle='Acerto, respostas e alunos em cada conteúdo.',
            )

        if topics_with_answers:
            chart_section(
                'Gráfico de acerto por conteúdo',
                'Percentual de acerto em cada conteúdo com respostas registradas.',
                topic_chart_options(topics_with_answers),
            )
        else:
            empty_section(
                'Nenhum conteúdo com respostas registradas.',
                title='Gráfico de acerto por conteúdo',
                subtitle='Percentual de acerto em cada conteúdo.',
            )

        if top_topics:
            table_section(
                'Conteúdos com mais acerto',
                'Conteúdos em que os alunos apresentam melhor desempenho.',
                [
                    {'name': 'nome', 'label': 'Conteúdo', 'field': 'nome', 'align': 'left'},
                    {'name': 'acerto_pct', 'label': 'Taxa de acerto', 'field': 'acerto_pct', 'align': 'center'},
                    {'name': 'respostas', 'label': 'Respostas', 'field': 'respostas', 'align': 'center'},
                ],
                [{**topic, '_key': f'acerto-{i}'} for i, topic in enumerate(top_topics)],
                row_key='_key',
            )
        else:
            empty_section(
                'Nenhum conteúdo com respostas registradas.',
                title='Conteúdos com mais acerto',
                subtitle='Conteúdos com melhor desempenho da turma.',
            )

        if hardest_topics:
            table_section(
                'Conteúdos com maior dificuldade',
                'Conteúdos com maior taxa de erro considerando os filtros aplicados.',
                [
                    {'name': 'nome', 'label': 'Conteúdo', 'field': 'nome', 'align': 'left'},
                    {'name': 'erro_pct', 'label': 'Taxa de erro', 'field': 'erro_pct', 'align': 'center'},
                    {
                        'name': 'respondidas',
                        'label': 'Respostas',
                        'field': 'respondidas',
                        'align': 'center',
                    },
                ],
                hardest_topics,
                row_key='nome',
            )
        else:
            empty_section(
                'Nenhum conteúdo com respostas registradas.',
                title='Conteúdos com maior dificuldade',
                subtitle='Conteúdos com maior taxa de erro.',
            )

    @ui.refreshable
    def student_panel():
        # aba Aluno: panorama de um aluno e historico de partidas
        if show_loading_or_error():
            return
        data = get_filtered_data()

        students = data['alunos_desempenho']
        # escolhe o aluno do filtro ou o primeiro da lista
        selected_student = None
        if filters['student'] != 'Todos os alunos':
            for student in students:
                if student['aluno'] == filters['student']:
                    selected_student = student
                    break
        elif students:
            selected_student = students[0]

        if selected_student:
            rank = 1
            for index, student in enumerate(students):
                if student['id'] == selected_student['id']:
                    rank = index + 1
                    break
            overview_block(
                'Panorama do aluno',
                f'{selected_student["turma"]} · {rank}º de {len(students)} no ranking filtrado',
                [
                    ('Média', selected_student['pontuacao_media'], 'pontos'),
                    (
                        'Acerto',
                        f'{selected_student.get("acerto_pct", selected_student["pontuacao_media"])}%',
                        'médio',
                    ),
                    ('Partidas', selected_student['partidas'], 'jogadas'),
                    ('VS média da turma', selected_student['vs_media'], 'comparativo'),
                ],
            )

            strengths = selected_student.get('pontos_fortes') or []
            weaknesses = selected_student.get('pontos_fracos') or []
            if strengths or weaknesses:
                with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                    with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
                        ui.label('Pontos fortes e fracos').style(
                            cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px);')
                        )
                        ui.label(
                            'Conteúdos em que o aluno se destaca ou precisa de mais atenção.'
                        ).style(cps.body_style(16, 400))
                    with ui.element('div').classes('manage-acess-card-corpo w-full').style(
                        f'display: flex; flex-direction: column; gap: {section_gap}px;'
                    ):
                        with ui.row().classes('w-full flex-wrap').style(f'gap: {section_gap}px;'):
                            if strengths:
                                with ui.element('div').classes('flex-1').style(
                                    f'{INNER_CARD_STYLE} min-width: 200px;'
                                ):
                                    ui.label('Pontos fortes').style(
                                        cps.body_style(16, 500, cps.COLOR_BLUE)
                                    )
                                    for item in strengths:
                                        ui.label(
                                            f'{item["conteudo"]} · {item["acerto_pct"]}% de acerto'
                                        ).style(cps.body_style(14, 400))
                            if weaknesses:
                                with ui.element('div').classes('flex-1').style(
                                    f'{INNER_CARD_STYLE} min-width: 200px;'
                                ):
                                    ui.label('Pontos fracos').style(
                                        cps.body_style(16, 500, cps.COLOR_RED)
                                    )
                                    for item in weaknesses:
                                        ui.label(
                                            f'{item["conteudo"]} · {item["acerto_pct"]}% de acerto'
                                        ).style(cps.body_style(14, 400))

            topic_performance = selected_student.get('desempenho_conteudo') or []
            if topic_performance:
                topic_rows = []
                for index, item in enumerate(topic_performance):
                    topic_rows.append({
                        **item,
                        'acerto_label': f'{item["acerto_pct"]}%',
                        '_key': f'dc-{index}',
                    })
                table_section(
                    'Desempenho por conteúdo do aluno',
                    'Taxa de acerto e partidas jogadas em cada conteúdo pelo aluno selecionado.',
                    [
                        {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
                        {
                            'name': 'acerto_label',
                            'label': 'Acerto',
                            'field': 'acerto_label',
                            'align': 'center',
                        },
                        {'name': 'partidas', 'label': 'Partidas', 'field': 'partidas', 'align': 'center'},
                    ],
                    topic_rows,
                    row_key='_key',
                )
            else:
                empty_section(
                    'O aluno ainda não jogou partidas com conteúdos registrados.',
                    title='Desempenho por conteúdo do aluno',
                    subtitle='Acerto e partidas em cada conteúdo.',
                )

            progress = selected_student.get('evolucao') or []
            if progress:
                chart_section(
                    'Evolução de partidas',
                    'Desempenho do aluno ao longo das partidas jogadas.',
                    {
                        'xAxis': {
                            'type': 'category',
                            'name': 'Data',
                            'data': [point['data'] for point in progress],
                        },
                        'yAxis': {'type': 'value', 'name': 'Pontuação (%)', 'max': 100},
                        'series': [{
                            'data': [point['pontuacao'] for point in progress],
                            'type': 'line',
                            'itemStyle': {'color': cps.COLOR_BLUE},
                        }],
                    },
                )

            history = selected_student.get('historico') or []
            if history:
                table_section(
                    'Histórico recente do aluno',
                    'Últimas partidas realizadas pelo aluno com conteúdo, tipo e pontuação.',
                    [
                        {'name': 'data', 'label': 'Data', 'field': 'data', 'align': 'center'},
                        {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
                        {'name': 'tipo', 'label': 'Tipo', 'field': 'tipo', 'align': 'left'},
                        {'name': 'pontuacao', 'label': 'Pontuação', 'field': 'pontuacao', 'align': 'center'},
                    ],
                    [{**row, '_key': f'h-{i}'} for i, row in enumerate(history)],
                    row_key='_key',
                )
            else:
                empty_section(
                    'Nenhuma partida registrada para este aluno.',
                    title='Histórico recente do aluno',
                    subtitle='Últimas partidas com conteúdo e pontuação.',
                )
        else:
            overview_block(
                'Panorama do aluno',
                'Nenhum aluno encontrado com os filtros aplicados.',
                [('Alunos filtrados', 0, 'resultados')],
            )

        if students:
            table_section(
                'Alunos filtrados',
                'Lista de alunos considerando turma, busca e demais filtros aplicados.',
                [
                    {'name': 'aluno', 'label': 'Aluno', 'field': 'aluno', 'align': 'left'},
                    {'name': 'turma', 'label': 'Turma', 'field': 'turma', 'align': 'left'},
                    {'name': 'partidas', 'label': 'Partidas', 'field': 'partidas', 'align': 'center'},
                    {
                        'name': 'pontuacao_media',
                        'label': 'Média',
                        'field': 'pontuacao_media',
                        'align': 'center',
                    },
                    {'name': 'vs_media', 'label': 'VS média', 'field': 'vs_media', 'align': 'center'},
                ],
                students,
                row_key='id',
            )
        else:
            empty_section(
                'Nenhum aluno para exibir.',
                title='Alunos filtrados',
                subtitle='Lista de alunos com os filtros aplicados.',
            )

    # deixa o fundo igual às outras telas do coordenador
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_manage_panel_css(page_width)

    def build_filter_body():
        nonlocal teacher_select, class_select, student_select, topic_select
        nonlocal assessment_select, date_from_input, date_to_input
        teacher_select = ui.select(
            options=['Todos os professores'],
            value=filters['teacher'],
            label='Professor',
            on_change=lambda e: on_filter_change(professor=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')
        class_select = ui.select(
            options=['Todas as turmas'],
            value=filters['class_name'],
            label='Turma',
            on_change=lambda e: on_filter_change(turma=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')
        student_select = ui.select(
            options=['Todos os alunos'],
            value=filters['student'],
            label='Aluno',
            on_change=lambda e: on_filter_change(aluno=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')
        topic_select = ui.select(
            options=['Todas os temas'],
            value=filters['topic'],
            label='Conteúdo',
            on_change=lambda e: on_filter_change(tema=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')
        assessment_select = ui.select(
            options=['Todos os tipos', 'Jogada livre', 'Tarefa'],
            value=filters['assessment'],
            label='Tipo de avaliação',
            on_change=lambda e: on_filter_change(avaliacao=e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')
        with ui.row().classes('w-full flex-wrap').style(f'gap: {section_gap}px;'):
            date_from_input = ui.input(label='De').props('type=date outlined dense').classes(
                'flex-grow manage-acess-campo'
            ).on(
                'update:model-value',
                lambda e: on_filter_change(data_de=e.value or ''),
            )
            date_to_input = ui.input(label='Até').props('type=date outlined dense').classes(
                'flex-grow manage-acess-campo'
            ).on(
                'update:model-value',
                lambda e: on_filter_change(data_ate=e.value or ''),
            )

    filters_dialog, btn_clear_filters = create_filter_dialog(
        clear_filters,
        CARD_STYLE,
        build_filter_body,
        section_gap=section_gap,
    )

    async def start_page():
        # carrega os dados assim que a pagina abre
        await load_report_data()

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
            def go_back():
                ui.navigate.to('/coordenator')

            layout.page_toolbar(go_back)


            layout.page_title_block('Relatório', 'Visualize o desempenho das turmas, questões, conteúdos e professores.')

        # area com abas, busca e conteudo do relatorio
        with ui.element('div').classes('area-central-conteudo w-full').style(
            'box-sizing: border-box; flex: 1; min-height: 0; '
            'display: flex; flex-direction: column; gap: 28px;'
        ):
            # barra com abas + busca + botao de filtros
            with ui.row().classes('w-full shrink-0 flex-wrap items-center barra-ferramentas'):
                with ui.element('div').classes('barra-abas-segmento shrink-0'):
                    for option in TAB_OPTIONS:
                        tab_buttons[option] = create_tab_button(
                            option,
                            option == state['tab'],
                            lambda opt=option: select_tab(opt),
                            TAB_ICONS[option],
                        )

                def build_search():
                    nonlocal search_input
                    search_input = ui.input(
                        placeholder='Pesquisar aluno...',
                        value=state['search'],
                        on_change=on_search,
                    ).props('outlined dense').classes('w-full manage-acess-campo manage-acess-busca')
                    with search_input.add_slot('prepend'):
                        ui.element('i').classes('fa-solid fa-magnifying-glass')

                filters_btn, filters_badge = build_search_filter_bar(build_search, open_filters)

            # cada aba tem seu proprio painel (so um fica visivel por vez)
            with ui.column().classes('w-full secao-tabelas'):
                with ui.element('div').classes('w-full manage-acess-painel') as panel_general:
                    scroll_panel(general_panel)

                with ui.element('div').classes('w-full manage-acess-painel') as panel_questions:
                    panel_questions.set_visibility(False)
                    scroll_panel(questions_panel)

                with ui.element('div').classes('w-full manage-acess-painel') as panel_content:
                    panel_content.set_visibility(False)
                    scroll_panel(content_panel)

                with ui.element('div').classes('w-full manage-acess-painel') as panel_student:
                    panel_student.set_visibility(False)
                    scroll_panel(student_panel)

                with ui.element('div').classes('w-full manage-acess-painel') as panel_teachers:
                    panel_teachers.set_visibility(False)
                    scroll_panel(teachers_panel)

    # busca os dados ao abrir a pagina
    await start_page()
