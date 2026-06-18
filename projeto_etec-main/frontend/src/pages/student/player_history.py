from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.filter_dialog import create_filter_dialog
from src.shared.panel_styles import inject_manage_panel_css
from src.shared.search_filter_bar import build_search_filter_bar
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared import pagination as pag
from src.shared.table_utils import bind_table_event, get_table_row

# tamanhos usados para centralizar a pagina
page_width = cps.PAGE_WIDTH
section_gap = cps.SECTION_GAP

MSG_TABELA_VAZIA = 'Nenhuma partida registrada ainda.'
MSG_BUSCA_VAZIA = 'Nenhum resultado encontrado para a pesquisa.'

# regras de coluna especificas da tabela de historico
PLAYER_HISTORY_EXTRA_CSS = '''
        .painel-manage-acess .manage-acess-table-historico .q-table__middle > table {
            table-layout: fixed;
            width: 100%;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(1),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(1) {
            width: 11%;
            white-space: nowrap;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(2),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(2) {
            width: 8%;
            white-space: nowrap;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(3),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(3) {
            width: 24%;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(4),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(4) {
            width: 11%;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(5),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(5) {
            width: 12%;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(6),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(6) {
            width: 10%;
            white-space: nowrap;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(7),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(7) {
            width: 9%;
            white-space: nowrap;
        }
        .painel-manage-acess .manage-acess-table-historico thead th:nth-child(8),
        .painel-manage-acess .manage-acess-table-historico tbody td:nth-child(8) {
            width: 15%;
            white-space: nowrap;
        }
'''

# estilo do card branco da tabela
CARD_STYLE = (
    f'background: {cps.COLOR_WHITE}; '
    'border-radius: clamp(10px, 1.2vh, 14px); '
    'padding: clamp(16px, 2vh, 24px); '
    'width: 100%; '
    'box-sizing: border-box; '
    'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
    'border: 1px solid rgba(0, 92, 109, 0.10);'
)

# colunas da tabela de partidas
MATCH_COLUMNS = [
    {'name': 'data', 'label': 'Data', 'field': 'data', 'align': 'center'},
    {'name': 'horario', 'label': 'Horário', 'field': 'horario', 'align': 'center'},
    {'name': 'temas', 'label': 'Conteúdo', 'field': 'temas', 'align': 'left'},
    {'name': 'modo', 'label': 'Modo', 'field': 'modo', 'align': 'left'},
    {'name': 'dificuldade', 'label': 'Dificuldade', 'field': 'dificuldade', 'align': 'center'},
    {'name': 'pontuacao', 'label': 'Pontuação', 'field': 'pontuacao', 'align': 'center'},
    {'name': 'acerto', 'label': 'Acerto', 'field': 'acerto', 'align': 'center'},
    {'name': 'tempo', 'label': 'Tempo', 'field': 'tempo', 'align': 'center'},
]



def match_date_iso(match):
    # converte dd/mm/aaaa para aaaa-mm-dd (formato do campo de data)
    day, month, year = match['data'].split('/')
    return f'{year}-{month}-{day}'


def fetch_themes(matches):
    # lista os temas sem repetir, em ordem alfabetica
    themes = set()
    for match in matches:
        for theme in match.get('temas') or []:
            themes.add(theme)
    return sorted(themes)


def count_active_filters(filters):
    # conta quantos filtros estao diferentes do padrao "Todos"
    total = 0
    if filters['modo'] != 'Todos os modos':
        total += 1
    if filters['dificuldade'] != 'Todas as dificuldades':
        total += 1
    if filters['tema'] != 'Todos os temas':
        total += 1
    if filters['date_from'] or filters['date_to']:
        total += 1
    return total


def filter_matches(matches, filters):
    # aplica modo, dificuldade, tema e periodo
    result = matches

    if filters['modo'] != 'Todos os modos':
        filtered = []
        for match in result:
            if match['modo'] == filters['modo']:
                filtered.append(match)
        result = filtered

    if filters['dificuldade'] != 'Todas as dificuldades':
        filtered = []
        for match in result:
            if match['dificuldade'] == filters['dificuldade']:
                filtered.append(match)
        result = filtered

    if filters['tema'] != 'Todos os temas':
        filtered = []
        for match in result:
            themes = match.get('temas') or []
            if filters['tema'] in themes:
                filtered.append(match)
        result = filtered

    if filters['date_from']:
        filtered = []
        for match in result:
            if match_date_iso(match) >= filters['date_from']:
                filtered.append(match)
        result = filtered

    if filters['date_to']:
        filtered = []
        for match in result:
            if match_date_iso(match) <= filters['date_to']:
                filtered.append(match)
        result = filtered

    return result


def filter_by_search(rows, search_text):
    # busca o texto em qualquer coluna da tabela
    if not search_text:
        return rows

    term = search_text.lower()
    result = []
    for row in rows:
        found = False
        for key, value in row.items():
            if key == 'id':
                continue
            if term in str(value).lower():
                found = True
                break
        if found:
            result.append(row)
    return result




def match_to_row(match):
    # monta uma linha da tabela a partir dos dados da API
    total = match['total']
    if total > 0:
        correct_pct = round(match['pontos'] / total * 100)
    else:
        correct_pct = 0

    themes = match.get('temas') or []
    if themes:
        themes_text = ', '.join(themes)
    else:
        themes_text = '—'

    return {
        'id': match['id'],
        'data': match['data'],
        'horario': match['horario'],
        'temas': themes_text,
        'modo': match['modo'],
        'dificuldade': match['dificuldade'],
        'pontuacao': f'{match["pontos"]}/{total}',
        'acerto': f'{correct_pct}%',
        'tempo': match['tempo'],
    }



@ui.page('/player_history')
async def player_history_page():
    # verifica login
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    # estado da pagina (dados, busca e pagina atual)
    state = {
        'matches': [],
        'search': '',
        'page': 1,
    }

    filters = {
        'modo': 'Todos os modos',
        'dificuldade': 'Todas as dificuldades',
        'tema': 'Todos os temas',
        'date_from': '',
        'date_to': '',
    }

    # referencias dos botoes de filtro (preenchidas ao montar a tela)
    filters_btn = None
    filters_badge = None
    btn_clear_filters = None
    theme_select = None

    def get_token():
        return session_token or api_client.obter_token()

    def go_to_page(page_number):
        state['page'] = page_number
        update_table()

    def update_pagination(total_items):
        pagination_row.clear()
        pages = pag.get_total_pages(total_items)
        current_page = min(state['page'], pages)
        state['page'] = current_page

        if pages <= 1:
            return

        with pagination_row:
            for page_number in range(1, pages + 1):
                selected = page_number == current_page
                button = ui.button(
                    str(page_number),
                    on_click=lambda n=page_number: go_to_page(n),
                ).props('flat no-caps unelevated').classes(
                    'btn-pagina btn-pagina-ativa' if selected else 'btn-pagina'
                )
                button.style(pag.page_button_style(selected))

    def update_table():
        filtered_matches = filter_matches(state['matches'], filters)

        rows = []
        for match in filtered_matches:
            rows.append(match_to_row(match))

        rows = filter_by_search(rows, state['search'])
        matches_table.rows = pag.paginate_rows(rows, state['page'])

        if state['search'] or count_active_filters(filters) > 0:
            matches_table.props(f'no-data-label="{MSG_BUSCA_VAZIA}"')
        else:
            matches_table.props(f'no-data-label="{MSG_TABELA_VAZIA}"')

        update_pagination(len(rows))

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

    def on_filter_change(field, value):
        filters[field] = value
        state['page'] = 1
        update_filter_buttons()
        update_table()

    def clear_filters():
        mode_select.set_value('Todos os modos')
        difficulty_select.set_value('Todas as dificuldades')
        theme_select.set_value('Todos os temas')
        date_from_input.set_value('')
        date_to_input.set_value('')

        filters['modo'] = 'Todos os modos'
        filters['dificuldade'] = 'Todas as dificuldades'
        filters['tema'] = 'Todos os temas'
        filters['date_from'] = ''
        filters['date_to'] = ''

        state['page'] = 1
        update_filter_buttons()
        update_table()

    def open_filters():
        filters_dialog.open()

    def on_search(event):
        state['search'] = event.value
        state['page'] = 1
        update_table()

    async def load_data():
        try:
            token = get_token()
            if not token:
                raise Exception('Faça login novamente')

            state['matches'] = await api_client.listar_partidas_async(token)
            themes = fetch_themes(state['matches'])
            theme_select.set_options(['Todos os temas'] + themes)
            update_table()
        except Exception as error:
            show_error(error)

    # deixa o fundo igual às outras telas
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_manage_panel_css(page_width, extra_css=PLAYER_HISTORY_EXTRA_CSS)


    def build_filter_body():
        ui.select(
            options=['Todos os modos', 'Aleatório', 'Filtrado'],
            value=filters['modo'],
            label='Modo',
            on_change=lambda e: on_filter_change('modo', e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')

        ui.select(
            options=['Todas as dificuldades', 'Fácil', 'Médio', 'Difícil'],
            value=filters['dificuldade'],
            label='Dificuldade',
            on_change=lambda e: on_filter_change('dificuldade', e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')

        nonlocal theme_select
        theme_select = ui.select(
            options=['Todos os temas'],
            value=filters['tema'],
            label='Conteúdo',
            on_change=lambda e: on_filter_change('tema', e.value),
        ).props('outlined dense').classes('w-full manage-acess-campo')

        with ui.row().classes('w-full flex-wrap').style(f'gap: {section_gap}px;'):
            ui.input(label='De').props('type=date outlined dense').classes(
                'flex-grow manage-acess-campo'
            ).on('update:model-value', lambda e: on_filter_change('date_from', e.value or ''))

            ui.input(label='Até').props('type=date outlined dense').classes(
                'flex-grow manage-acess-campo'
            ).on('update:model-value', lambda e: on_filter_change('date_to', e.value or ''))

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
            def go_to_home():
                ui.navigate.to('/homepage_student')

            layout.page_toolbar(go_to_home)


            layout.page_title_block('Histórico de partidas', 'Consulte resultados e detalhes das partidas que você jogou.')

        # area com busca, filtros e tabela
        with ui.element('div').classes('area-central-conteudo w-full').style(
            'box-sizing: border-box; flex: 1; min-height: 0; '
            'display: flex; flex-direction: column; gap: 28px;'
        ):
            # barra de busca e botao de filtros
            with ui.row().classes('w-full shrink-0 flex-wrap items-center barra-ferramentas').style(
                f'gap: {section_gap}px;'
            ):
                def build_search():
                    search_input = ui.input(
                        placeholder='Pesquisar partida...',
                        value=state['search'],
                        on_change=on_search,
                    ).props('outlined dense').classes('w-full manage-acess-campo manage-acess-busca')
                    with search_input.add_slot('prepend'):
                        ui.element('i').classes('fa-solid fa-magnifying-glass')

                filters_btn, filters_badge = build_search_filter_bar(build_search, open_filters)

            # tabela de partidas com paginacao
            with ui.column().classes('w-full secao-tabelas'):
                with ui.element('div').classes('w-full manage-acess-painel'):
                    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
                        with ui.element('div').classes('manage-acess-card-topo w-full'):
                            ui.label('Partidas').style(
                                cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px);')
                            )
                        with ui.element('div').classes('manage-acess-card-corpo w-full'):
                            matches_table = ui.table(
                                columns=MATCH_COLUMNS,
                                rows=[],
                                row_key='id',
                            ).classes('w-full manage-acess-table manage-acess-table-historico').props(
                                f'no-data-label="{MSG_TABELA_VAZIA}"'
                            )
                        pagination_row = ui.row().classes(
                            'w-full items-center justify-center manage-acess-paginacao shrink-0'
                        )

    # busca os dados ao abrir a pagina
    await load_data()
