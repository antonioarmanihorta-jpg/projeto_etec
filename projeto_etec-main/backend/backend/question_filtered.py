import asyncio
import random
import time

from nicegui import app, ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.ui_preferences import render_preference_controls
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared import pagination as pag
from src.shared.table_utils import bind_table_event, get_table_row
from src.pages.student.question_random import association_to_game, multiple_choice_to_game

# opcoes de filtro exibidas na tela
QUESTION_TYPES = ['Múltipla escolha', 'Associação']
DIFFICULTY_LEVELS = ['Fácil', 'Médio', 'Difícil']
MIN_QUESTIONS = 5
MAX_QUESTIONS = 20

_SECTION_GAP = 16
_BLOCK_GAP = 24

_SECTION_CARD_STYLE = cps.card_style('padding: 20px;')

_FILTER_BUTTON_STYLE = (
    f'{cps.body_style(16, 500)} '
    'border-radius: 8px; padding: 8px 16px; min-height: 40px; text-transform: none; letter-spacing: 0;'
)



def section_title(icon: str, title: str) -> None:
    # titulo de cada secao de filtros
    with ui.row().classes('items-center').style(f'gap: {_SECTION_GAP}px;'):
        ui.element('i').classes(icon).style(f'font-size: 16px; color: {cps.COLOR_BLUE};')
        ui.label(title).style(cps.title_style(4, color=cps.COLOR_BLUE))


def indicator_pill(text: str) -> None:
    # pill que mostra quantas opcoes estao selecionadas
    with ui.row().classes('items-center shrink-0').style(cps.pill_style()):
        ui.label(text).style(cps.body_style(16, 400))


def build_question_bank(mc_list, association_list):
    # monta lista unificada de questoes ativas para filtrar
    bank = []
    for question in mc_list:
        if question.get('status') != 'Ativa':
            continue
        bank.append({
            'id': question['id'],
            'tipo': 'Múltipla escolha',
            'dificuldade': question.get('dificuldade') or '—',
            'tema': question.get('categoria') or '—',
            'com_imagem': False,
        })
    for question in association_list:
        if question.get('status') != 'Ativa':
            continue
        bank.append({
            'id': question['id'],
            'tipo': 'Associação',
            'dificuldade': question.get('dificuldade') or '—',
            'tema': question.get('categoria') or '—',
            'com_imagem': False,
        })
    return bank


def match_difficulty(question, selected):
    # verifica se a dificuldade da questao esta nos filtros escolhidos
    difficulty = question['dificuldade']
    if difficulty == '—':
        return True
    return difficulty in selected


@ui.page('/question_filtered')
async def question_filtered_page():
    # verifica login antes de carregar os filtros
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    token = session_token or api_client.obter_token()

    try:
        if not token:
            raise Exception('Faça login novamente')
        themes_api = await api_client.listar_temas_async(token)
        theme_names = [tema['nome'] for tema in themes_api]
        theme_by_name = {tema['nome']: tema['id'] for tema in themes_api}
        mc_list = await api_client.listar_multipla_async(token)
        association_list = await api_client.listar_associacao_async(token)
        bank = build_question_bank(mc_list, association_list)
        
        for q in bank:
            if q['tema'] not in theme_names:
                theme_names.append(q['tema'])
    except Exception as error:
        show_error(error)
        return

    default_state = {
        'tipo': 'Múltipla escolha',
        'dificuldades': set(DIFFICULTY_LEVELS),
        'temas': set(theme_names),
        'num_questoes': 10,
        'com_imagem': False,
    }

    state = {
        'tipo': default_state['tipo'],
        'dificuldades': set(default_state['dificuldades']),
        'temas': set(default_state['temas']),
        'num_questoes': default_state['num_questoes'],
        'com_imagem': default_state['com_imagem'],
    }
    type_buttons = {}
    difficulty_buttons = {}
    theme_buttons = {}
    image_switch = None
    question_slider = None

    def selected_button_style(button, selected):
        if selected:
            button.style(
                f'{_FILTER_BUTTON_STYLE} '
                f'background-color: {cps.COLOR_BLUE} !important; '
                f'color: {cps.COLOR_WHITE} !important; '
                f'border: 2px solid {cps.COLOR_BLUE} !important;'
            )
        else:
            button.style(
                f'{_FILTER_BUTTON_STYLE} '
                f'background-color: {cps.COLOR_WHITE} !important; '
                f'color: {cps.COLOR_BLUE} !important; '
                f'border: 2px solid {cps.COLOR_BLUE} !important;'
            )

    def selection_text(options, selected):
        if len(selected) == len(options):
            return 'todas selecionadas'
        if not selected:
            return 'nenhuma selecionada'
        return ', '.join(option for option in options if option in selected)

    def update_multi_buttons(selected, buttons):
        for option, button in buttons.items():
            selected_button_style(button, option in selected)

    def update_type_buttons():
        for option, button in type_buttons.items():
            selected_button_style(button, option == state['tipo'])

    def select_type(option):
        state['tipo'] = option
        update_type_buttons()

    def toggle_multi(key, option, options, buttons, indicator=None):
        selected = state[key]
        if len(selected) == len(options):
            state[key] = {option}
        elif option in selected:
            if len(selected) == 1:
                ui.notify('Selecione ao menos uma opção', color='warning')
                return
            selected.discard(option)
        else:
            selected.add(option)
        update_multi_buttons(state[key], buttons)
        if indicator:
            indicator.refresh()

    def filter_questions():
        result = [p for p in bank if p['tipo'] == state['tipo']]
        result = [p for p in result if match_difficulty(p, state['dificuldades'])]
        result = [p for p in result if p['tema'] in state['temas']]
        if state['com_imagem']:
            result = [p for p in result if p['com_imagem']]
        return result

    def clear_filters():
        state['tipo'] = default_state['tipo']
        state['dificuldades'] = set(default_state['dificuldades'])
        state['temas'] = set(default_state['temas'])
        state['num_questoes'] = default_state['num_questoes']
        state['com_imagem'] = default_state['com_imagem']
        update_type_buttons()
        update_multi_buttons(state['dificuldades'], difficulty_buttons)
        update_multi_buttons(state['temas'], theme_buttons)
        difficulty_indicator.refresh()
        themes_indicator.refresh()
        if image_switch:
            image_switch.set_value(state['com_imagem'])
        if question_slider:
            question_slider.set_value(state['num_questoes'])
        question_count_indicator.refresh()
        ui.notify('Filtros restaurados', color='info')

    async def start_match():
        available = filter_questions()
        if not available:
            ui.notify('Nenhuma questão encontrada com os filtros selecionados', color='warning')
            return
        if state['num_questoes'] > len(available):
            ui.notify(
                f'Há apenas {len(available)} questão(ões) disponível(is). Ajuste o número de questões.',
                color='warning',
            )
            return

        try:
            selected_questions = random.sample(available, state['num_questoes'])
            detail_requests = []
            for question in selected_questions:
                if question['tipo'] == 'Múltipla escolha':
                    detail_requests.append(('mc', api_client.buscar_multipla_async(question['id'], token)))
                else:
                    detail_requests.append(('assoc', api_client.buscar_associacao_async(question['id'], token)))
            details = await asyncio.gather(*(t[1] for t in detail_requests))

            questions = []
            for i, (question_type, _) in enumerate(detail_requests):
                if question_type == 'mc':
                    questions.append(multiple_choice_to_game(details[i]))
                else:
                    questions.append(association_to_game(details[i]))
            random.shuffle(questions)

            if len(state['temas']) < len(theme_names):
                tema_ids = [theme_by_name[nome] for nome in state['temas'] if nome in theme_by_name]
            else:
                tema_ids = []

            valid_difficulties = [d for d in state['dificuldades'] if d in DIFFICULTY_LEVELS]
            dificuldade = valid_difficulties[0] if len(valid_difficulties) == 1 else 'Médio'

            match = await api_client.start_match_async({
                'modo': 'Filtrado',
                'tipo': state['tipo'],
                'dificuldade': dificuldade,
                'tema_ids': tema_ids,
                'num_questoes': len(questions),
            }, token)

            app.storage.user['partida_jogo'] = {
                'perguntas': questions,
                'partida_id': match['id'],
                'inicio': time.time(),
            }
            ui.navigate.to('/question_random')
        except Exception as erro:
            show_error(erro)

    # layout da pagina (filtros + botao iniciar)
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header()

    ui.add_css(f'''
        .filtros-slider .q-slider__track-container {{
            color: {cps.COLOR_ACCENT} !important;
        }}
        .filtros-slider .q-slider__thumb {{
            color: {cps.COLOR_BLUE} !important;
        }}
        .filtros-switch .q-toggle__track {{
            opacity: 1 !important;
        }}
        .filtros-switch .q-toggle__inner--truthy .q-toggle__track {{
            background: {cps.COLOR_BLUE} !important;
        }}
        .filtros-switch .q-toggle__inner--truthy .q-toggle__thumb {{
            color: {cps.COLOR_BLUE} !important;
        }}
    ''')

    with ui.column().classes('w-full items-center').style(
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        'padding: 24px; '
        'box-sizing: border-box; '
        f'gap: {_BLOCK_GAP}px; '
        'overflow: hidden; '
        'justify-content: flex-start;'
    ):
        with ui.row().classes('w-full items-center justify-between shrink-0').style(
            'max-width: 960px;'
        ):
            with ui.row().classes('items-center').style('gap: 12px;'):
                cps.secondary_button('Voltar', lambda: ui.navigate.to('/homepage_student'))
                cps.secondary_button('Sair', layout.logout_user)
            with ui.row().classes('items-center').style('gap: 12px;'):
                render_preference_controls()
                cps.labquiz_brand()

        with ui.column().classes('w-full items-center shrink-0').style(
            f'gap: 8px; max-width: 720px;'
        ):
            with ui.row().classes('items-center').style(cps.pill_style()):
                ui.element('i').classes('fa-solid fa-sliders').style(
                    f'font-size: 16px; color: {cps.COLOR_BLUE};'
                )
                ui.label('Modo filtrado').style(cps.body_style(16, 500, cps.COLOR_BLUE))
            ui.label('Questões filtradas').style(
                cps.title_style(1, extra='text-align: center;')
            )
            ui.label('Escolha os filtros e defina quantas questões deseja responder.').style(
                cps.body_style(16, 300, extra='text-align: center;')
            )

        with ui.column().classes('w-full').style(
            f'flex: 1; min-height: 0; max-width: 960px; gap: {_SECTION_GAP}px; '
            'overflow-y: auto; overflow-x: hidden;'
        ):

            with ui.element('div').classes('w-full').style(_SECTION_CARD_STYLE):
                section_title('fa-solid fa-list-check', 'Tipo de questão')
                with ui.row().classes('flex-wrap').style(f'gap: {_SECTION_GAP}px; margin-top: {_SECTION_GAP}px;'):
                    for option in QUESTION_TYPES:
                        button = ui.button(
                            option,
                            on_click=lambda o=option: select_type(o),
                        ).props('no-caps')
                        type_buttons[option] = button
                    update_type_buttons()

            with ui.element('div').classes('w-full').style(_SECTION_CARD_STYLE):

                @ui.refreshable
                def difficulty_indicator():
                    indicator_pill(selection_text(DIFFICULTY_LEVELS, state['dificuldades']))

                with ui.row().classes('w-full items-center justify-between flex-wrap').style(
                    f'gap: {_SECTION_GAP}px;'
                ):
                    section_title('fa-solid fa-signal', 'Dificuldade')
                    difficulty_indicator()

                with ui.row().classes('flex-wrap').style(f'gap: {_SECTION_GAP}px; margin-top: {_SECTION_GAP}px;'):
                    for option in DIFFICULTY_LEVELS:
                        button = ui.button(
                            option,
                            on_click=lambda o=option: toggle_multi(
                                'dificuldades', o, DIFFICULTY_LEVELS, difficulty_buttons, difficulty_indicator
                            ),
                        ).props('no-caps')
                        difficulty_buttons[option] = button
                    update_multi_buttons(state['dificuldades'], difficulty_buttons)

            with ui.element('div').classes('w-full').style(_SECTION_CARD_STYLE):

                @ui.refreshable
                def themes_indicator():
                    indicator_pill(selection_text(theme_names, state['temas']))

                with ui.row().classes('w-full items-center justify-between flex-wrap').style(
                    f'gap: {_SECTION_GAP}px;'
                ):
                    section_title('fa-solid fa-book', 'Tema')
                    themes_indicator()

                if theme_names:
                    with ui.row().classes('flex-wrap').style(f'gap: {_SECTION_GAP}px; margin-top: {_SECTION_GAP}px;'):
                        for option in theme_names:
                            button = ui.button(
                                option,
                                on_click=lambda o=option: toggle_multi(
                                    'temas', o, theme_names, theme_buttons, themes_indicator
                                ),
                            ).props('no-caps')
                            theme_buttons[option] = button
                        update_multi_buttons(state['temas'], theme_buttons)
                else:
                    ui.label('Nenhum tema cadastrado no banco.').style(cps.body_style(16, 400))

            with ui.element('div').classes('w-full').style(_SECTION_CARD_STYLE):

                @ui.refreshable
                def question_count_indicator():
                    indicator_pill(str(state['num_questoes']))

                with ui.row().classes('w-full items-center justify-between flex-wrap').style(
                    f'gap: {_SECTION_GAP}px;'
                ):
                    section_title('fa-solid fa-circle-question', 'Número de questões')
                    question_count_indicator()

                with ui.column().classes('w-full').style(f'gap: 8px; margin-top: {_SECTION_GAP}px;'):
                    question_slider = ui.slider(
                        min=MIN_QUESTIONS,
                        max=MAX_QUESTIONS,
                        value=state['num_questoes'],
                        step=1,
                        on_change=lambda e: (
                            state.update(num_questoes=int(e.value)),
                            question_count_indicator.refresh(),
                        ),
                    ).classes('w-full filtros-slider').props('label-always')

                    with ui.row().classes('w-full justify-between'):
                        ui.label(str(MIN_QUESTIONS)).style(cps.body_style(16, 400))
                        ui.label(str(MAX_QUESTIONS)).style(cps.body_style(16, 400))

            with ui.element('div').classes('w-full').style(_SECTION_CARD_STYLE):
                with ui.row().classes('w-full items-center justify-between flex-wrap').style(
                    f'gap: {_SECTION_GAP}px;'
                ):
                    section_title('fa-solid fa-image', 'Perguntas com imagem')
                    image_switch = ui.switch(
                        value=state['com_imagem'],
                        on_change=lambda e: state.update(com_imagem=e.value),
                    ).classes('filtros-switch')

        with ui.row().classes('w-full items-center shrink-0 flex-wrap').style(
            f'gap: {_SECTION_GAP}px; max-width: 960px; justify-content: space-between;'
        ):
            with ui.button(on_click=clear_filters).props('flat no-caps').style(
                f'{cps.body_style(16, 500, cps.COLOR_BLUE)} text-transform: none; padding: 8px 16px;'
            ):
                with ui.row().classes('items-center').style('gap: 8px;'):
                    ui.element('i').classes('fa-solid fa-eraser').style(
                        f'font-size: 16px; color: {cps.COLOR_BLUE};'
                    )
                    ui.label('Limpar filtros').style(cps.body_style(16, 500, cps.COLOR_BLUE))
            with ui.row().classes('items-center flex-wrap').style(f'gap: {_SECTION_GAP}px;'):
                cps.outline_button('Cancelar', lambda: ui.navigate.to('/homepage_student'))
                cps.primary_button('Iniciar partida', start_match)
