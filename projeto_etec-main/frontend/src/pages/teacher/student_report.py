from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.panel_controls import apply_tab_button_style, create_tab_button
from src.shared.filter_dialog import create_filter_dialog
from src.shared.panel_styles import inject_manage_panel_css
from src.shared.search_filter_bar import build_search_filter_bar
from src.shared.report_helpers import (
    average_hit_rate,
    count_student_report_filters,
    filter_by_topic,
    filter_students,
    recalculate_student_metrics,
)
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared import pagination as pag
from src.shared.table_utils import bind_table_event, get_table_row

# tamanhos e textos fixos da pagina
page_width = cps.PAGE_WIDTH
section_gap = cps.SECTION_GAP
EMPTY_TABLE_MESSAGE = 'Nenhum dado encontrado.'

# abas do relatorio do professor
TAB_OPTIONS = ['Geral', 'Questão', 'Conteúdo', 'Aluno']
TAB_ICONS = {
    'Geral': 'fa-chart-pie',
    'Questão': 'fa-circle-question',
    'Conteúdo': 'fa-book',
    'Aluno': 'fa-user-graduate',
}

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

INNER_CARD_STYLE = (
    f'background-color: {cps.COLOR_NEUTRAL_BG}; border-radius: 8px; '
    f'border: 2px solid {cps.COLOR_ACCENT}; padding: 12px; box-sizing: border-box;'
)


# --- partes visuais (cards, tabelas, graficos) ---


def create_table(columns, rows, row_key, empty_message=EMPTY_TABLE_MESSAGE):
    return ui.table(
        columns=columns,
        rows=rows,
        row_key=row_key,
    ).classes('w-full manage-acess-table').props(f'no-data-label="{empty_message}"')



def metric_cell(label, value, detail='', color=cps.COLOR_BLUE):
    # quadradinho com numero (usado no panorama)
    with ui.element('div').classes('flex-1').style(
        f'{INNER_CARD_STYLE} min-width: 150px; display: flex; '
        'flex-direction: column; align-items: center; gap: 4px; text-align: center;'
    ):
        ui.label(label).style(cps.body_style(14, 500, cps.COLOR_BLUE))
        ui.label(str(value)).style(cps.title_style(2, color=color))
        if detail:
            ui.label(detail).style(cps.body_style(14, 400))


def overview_block(title, subtitle, metrics, extra_content=None):
    # card com titulo e numeros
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
                ui.element('div').style(
                    'width: 100%; height: 1px; background: rgba(0, 92, 109, 0.12);'
                )
                extra_content()


def class_overview_block(
    class_average, above_count, below_count,
    participation_pct, participants, total_students, score_distribution,
):
    # panorama + grafico de barras da aba Geral (igual ao reports.py)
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


def chart_section(title, subtitle, options):
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(cps.title_style(3))
            ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            ui.echart(options).classes('w-full').style('min-height: 280px;')


def table_section(title, subtitle, columns, rows, row_key='id'):
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(cps.title_style(3))
            ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            create_table(columns, rows, row_key)


def empty_section(message, title='Sem dados', subtitle=''):
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
            ui.label(title).style(cps.title_style(3))
            if subtitle:
                ui.label(subtitle).style(cps.body_style(16, 400))
        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            ui.label(message).style(cps.body_style(16, 400))


def scroll_panel(content_fn):
    # area com scroll dentro da aba
    with ui.element('div').classes('w-full manage-acess-painel report-painel-scroll').style(
        'flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; display: flex; '
        f'flex-direction: column; gap: {cps.BLOCK_GAP}px; scroll-behavior: smooth;'
    ):
        content_fn()


def topic_chart_options(topics):
    names = [t['nome'] for t in topics]
    values = [t['acerto_pct'] for t in topics]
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


@ui.page('/student_report')
async def student_report_page():

    # verifica login
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    state = {'data': None, 'tab': 'Geral', 'search': '', 'error': None}
    tab_buttons = {}
    filters_btn = None
    filters_badge = None
    btn_clear_filters = None
    search_input = None
    class_select = None
    student_select = None
    topic_select = None
    assessment_select = None
    date_from_input = None
    date_to_input = None

    filters = {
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
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')
            state['data'] = await api_client.relatorio_professor_async(token)
            state['error'] = None
        except Exception as error:
            state['data'] = None
            state['error'] = str(error)
            show_error(error)
            refresh_panels()
            return

        raw = state['data']
        class_select.set_options(['Todas as turmas'] + raw['turmas'])
        student_select.set_options(['Todos os alunos'] + raw['alunos'])
        topic_select.set_options(['Todas os temas'] + raw['temas'])
        refresh_panels()

    def refresh_panels():
        for panel in (general_panel, questions_panel, content_panel, student_panel):
            try:
                panel.refresh()
            except Exception as error:
                show_error(f'Painel: {error}')

    def get_filtered_data():
        if not state['data']:
            return None
        raw = state['data']

        questions = filter_by_topic(raw['questoes'], filters['topic'])
        students = filter_students(raw['alunos_desempenho'], filters, state['search'])
        class_average, score_distribution, students = recalculate_student_metrics(students)

        topics = raw['temas_relatorio']
        if filters['topic'] != 'Todas os temas':
            topics = [t for t in topics if t['nome'] == filters['topic']]

        wrong_questions = raw['questoes_erradas']
        if filters['topic'] != 'Todas os temas':
            wrong_questions = [
                q for q in wrong_questions
                if q.get('conteudo', q.get('tema')) == filters['topic']
            ]

        tasks = raw['tarefas']
        if filters['class_name'] != 'Todas as turmas':
            tasks = [t for t in tasks if t['turma'] == filters['class_name']]

        return {
            **raw,
            'questoes': questions,
            'alunos_desempenho': students,
            'temas_relatorio': topics,
            'questoes_erradas': wrong_questions,
            'tarefas': tasks,
            'media_turma': class_average,
            'distribuicao_notas': score_distribution,
        }

    def on_search(event):
        state['search'] = event.value
        refresh_panels()

    def update_filter_buttons():
        if not filters_btn:
            return
        active = count_student_report_filters(filters)
        if active > 0:
            filters_btn.classes(add='btn-filters-ativo')
        else:
            filters_btn.classes(remove='btn-filters-ativo')
        if filters_badge:
            filters_badge.set_visibility(active > 0)
            filters_badge.set_text(str(active))
        if btn_clear_filters:
            btn_clear_filters.set_visibility(active > 0)

    def on_filter_change(**kwargs):
        filters.update(kwargs)
        update_filter_buttons()
        refresh_panels()

    def clear_filters():
        state['search'] = ''
        search_input.set_value('')
        class_select.set_value('Todas as turmas')
        student_select.set_value('Todos os alunos')
        topic_select.set_value('Todas os temas')
        assessment_select.set_value('Todos os tipos')
        date_from_input.set_value('')
        date_to_input.set_value('')
        filters.update(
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
        state['tab'] = tab
        for option, button in tab_buttons.items():
            apply_tab_button_style(button, option == tab)
        panel_general.set_visibility(tab == 'Geral')
        panel_questions.set_visibility(tab == 'Questão')
        panel_content.set_visibility(tab == 'Conteúdo')
        panel_student.set_visibility(tab == 'Aluno')

    def open_filters():
        filters_dialog.open()

    @ui.refreshable
    def general_panel():
        # aba Geral: media da turma, grafico e lista de alunos
        if show_loading_or_error():
            return
        data = get_filtered_data()

        students = data['alunos_desempenho']
        class_average = data['media_turma']
        with_matches = [s for s in students if s['partidas'] > 0]
        above_count = sum(1 for s in with_matches if s['pontuacao_media'] > class_average)
        below_count = sum(1 for s in with_matches if s['pontuacao_media'] < class_average)
        total_students = len(students)
        participants = len(with_matches)
        participation_pct = round(participants / total_students * 100) if total_students else 0

        class_overview_block(
            class_average, above_count, below_count,
            participation_pct, participants, total_students,
            data['distribuicao_notas'],
        )

        if students:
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
            )
        else:
            empty_section(
                'Nenhum aluno encontrado com os filtros aplicados.',
                title='Desempenho dos alunos',
                subtitle='Lista de alunos com os filtros aplicados.',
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
        total_answers = sum(t['respostas'] for t in data['temas_relatorio'])
        hit_rate = average_hit_rate(questions)

        def show_wrong_questions_table():
            rows = [{**q, '_key': f'err-{i}'} for i, q in enumerate(wrong_questions)]
            create_table(
                [
                    {'name': 'titulo', 'label': 'Questão', 'field': 'titulo', 'align': 'left'},
                    {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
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

        rows_with_hit = []
        for q in questions:
            rows_with_hit.append({
                **q,
                'conteudo': q.get('categoria', '—'),
                '_key': f'q-{q["id"]}',
            })
        if rows_with_hit:
            table_section(
                'Taxa de acerto por questão',
                'Percentual de acertos de cada questão considerando os filtros aplicados.',
                [
                    {'name': 'enunciado', 'label': 'Enunciado', 'field': 'enunciado', 'align': 'left'},
                    {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
                    {'name': 'tipo', 'label': 'Tipo', 'field': 'tipo', 'align': 'left'},
                    {'name': 'acerto', 'label': 'Taxa de acerto', 'field': 'acerto', 'align': 'center'},
                ],
                rows_with_hit,
                '_key',
            )

        if multiple_choice:
            mc_rows = []
            for q in multiple_choice:
                short = q['enunciado'][:100]
                if len(q['enunciado']) > 100:
                    short += '…'
                mc_rows.append({
                    **q,
                    'enunciado_curto': short,
                    '_key': f'mc-{q["id"]}',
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
                '_key',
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
        topics_with_answers = [t for t in topics if t['respostas'] > 0]
        total_answers = sum(t['respostas'] for t in topics)
        if topics_with_answers:
            average_hit = round(
                sum(t['acerto_pct'] for t in topics_with_answers) / len(topics_with_answers)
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

        top_topics = sorted(topics_with_answers, key=lambda t: t['acerto_pct'], reverse=True)[:5]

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
            for i, topic in enumerate(topics):
                topic_rows.append({
                    **topic,
                    'acerto_label': f'{topic["acerto_pct"]}%',
                    '_key': f'tema-{i}',
                })
            table_section(
                'Desempenho por conteúdo',
                'Acerto, respostas e alunos em cada conteúdo considerando os filtros aplicados.',
                [
                    {'name': 'nome', 'label': 'Conteúdo', 'field': 'nome', 'align': 'left'},
                    {'name': 'acerto_label', 'label': 'Acerto', 'field': 'acerto_label', 'align': 'center'},
                    {'name': 'respostas', 'label': 'Respostas', 'field': 'respostas', 'align': 'center'},
                    {'name': 'alunos', 'label': 'Alunos', 'field': 'alunos', 'align': 'center'},
                ],
                topic_rows,
                '_key',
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
                [{**t, '_key': f'acerto-{i}'} for i, t in enumerate(top_topics)],
                '_key',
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
                    {'name': 'respondidas', 'label': 'Respostas', 'field': 'respondidas', 'align': 'center'},
                ],
                hardest_topics,
                'nome',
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

        selected = None
        if filters['student'] != 'Todos os alunos':
            for student in students:
                if student['aluno'] == filters['student']:
                    selected = student
                    break
        elif students:
            selected = students[0]

        if selected:
            rank = 1
            for i, student in enumerate(students):
                if student['id'] == selected['id']:
                    rank = i + 1
                    break

            overview_block(
                'Panorama do aluno',
                f'{selected["turma"]} · {rank}º de {len(students)} no ranking filtrado',
                [
                    ('Média', selected['pontuacao_media'], 'pontos'),
                    (
                        'Acerto',
                        f'{selected.get("acerto_pct", selected["pontuacao_media"])}%',
                        'médio',
                    ),
                    ('Partidas', selected['partidas'], 'jogadas'),
                    ('VS média da turma', selected['vs_media'], 'comparativo'),
                ],
            )

            strengths = selected.get('pontos_fortes') or []
            weaknesses = selected.get('pontos_fracos') or []
            if strengths or weaknesses:
                with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                    with ui.element('div').classes('manage-acess-card-topo w-full').style('gap: 4px;'):
                        ui.label('Pontos fortes e fracos').style(cps.title_style(3))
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

            topic_performance = selected.get('desempenho_conteudo') or []
            if topic_performance:
                perf_rows = []
                for i, item in enumerate(topic_performance):
                    perf_rows.append({
                        **item,
                        'acerto_label': f'{item["acerto_pct"]}%',
                        '_key': f'dc-{i}',
                    })
                table_section(
                    'Desempenho por conteúdo do aluno',
                    'Taxa de acerto e partidas jogadas em cada conteúdo pelo aluno selecionado.',
                    [
                        {'name': 'conteudo', 'label': 'Conteúdo', 'field': 'conteudo', 'align': 'left'},
                        {'name': 'acerto_label', 'label': 'Acerto', 'field': 'acerto_label', 'align': 'center'},
                        {'name': 'partidas', 'label': 'Partidas', 'field': 'partidas', 'align': 'center'},
                    ],
                    perf_rows,
                    '_key',
                )
            else:
                empty_section(
                    'O aluno ainda não jogou partidas com conteúdos registrados.',
                    title='Desempenho por conteúdo do aluno',
                    subtitle='Acerto e partidas em cada conteúdo.',
                )

            progress = selected.get('evolucao') or []
            if progress:
                chart_section(
                    'Evolução de partidas',
                    'Desempenho do aluno ao longo das partidas jogadas.',
                    {
                        'xAxis': {
                            'type': 'category',
                            'name': 'Data',
                            'data': [p['data'] for p in progress],
                        },
                        'yAxis': {'type': 'value', 'name': 'Pontuação (%)', 'max': 100},
                        'series': [{
                            'data': [p['pontuacao'] for p in progress],
                            'type': 'line',
                            'itemStyle': {'color': cps.COLOR_BLUE},
                        }],
                    },
                )

            history = selected.get('historico') or []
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
                    [{**h, '_key': f'h-{i}'} for i, h in enumerate(history)],
                    '_key',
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
                    {'name': 'pontuacao_media', 'label': 'Média', 'field': 'pontuacao_media', 'align': 'center'},
                    {'name': 'vs_media', 'label': 'VS média', 'field': 'vs_media', 'align': 'center'},
                ],
                students,
            )
        else:
            empty_section(
                'Nenhum aluno para exibir.',
                title='Alunos filtrados',
                subtitle='Lista de alunos com os filtros aplicados.',
            )

    # deixa o fundo igual às outras telas
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header()

    inject_manage_panel_css(page_width)

    def build_filter_body():
        nonlocal class_select, student_select, topic_select, assessment_select
        nonlocal date_from_input, date_to_input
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
            ).on('update:model-value', lambda e: on_filter_change(data_de=e.value or ''))
            date_to_input = ui.input(label='Até').props('type=date outlined dense').classes(
                'flex-grow manage-acess-campo'
            ).on('update:model-value', lambda e: on_filter_change(data_ate=e.value or ''))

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
            def go_back():
                ui.navigate.to('/homepage_teacher')

            layout.page_toolbar(go_back)


            layout.page_title_block('Painel da turma', 'Consulte o desempenho dos alunos das suas turmas.')

        # area com abas, busca e conteudo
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

            # cada aba tem seu painel (so um fica visivel)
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

    # busca os dados ao abrir a pagina
    await load_report_data()
