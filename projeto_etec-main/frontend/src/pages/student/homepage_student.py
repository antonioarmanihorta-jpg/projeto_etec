from nicegui import ui

from src import cps_style as cps
from src.shared.homepage import create_action_card, inject_homepage_css, inject_student_homepage_css
from src.shared import page_layout as layout

page_width = cps.PAGE_WIDTH
cards_width = 900


@ui.page('/homepage_student')
def student_homepage():
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)
    inject_homepage_css()
    inject_student_homepage_css()

    with ui.column().classes('w-full items-center painel-aluno').style(
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        'padding: clamp(12px, 1.5vh, 16px) clamp(16px, 3vw, 24px); '
        'box-sizing: border-box; '
        'justify-content: center; '
        'overflow: auto;'
    ):
        with ui.element('div').classes('area-central'):
            def go_to_login():
                ui.navigate.to('/login')

            layout.page_toolbar(go_to_login, responsive=True)

            layout.page_title_block(
                'Painel do aluno',
                'Escolha um modo de jogo ou acesse suas tarefas e histórico de partidas.',
                title_extra='text-align: center; font-size: clamp(24px, 3.2vh, 36px); line-height: 1.2;',
                responsive=True,
            )

            with ui.element('div').style(
                f'max-width: {cards_width}px; width: 100%; box-sizing: border-box;'
            ):
                with ui.element('div').classes('grade-cards'):
                    create_action_card(
                        'fa-solid fa-shuffle',
                        'Aleatório',
                        'Responda questões sorteadas aleatoriamente e teste seus conhecimentos.',
                        'Jogar',
                        '/question_random',
                        min_height='clamp(200px, 24vh, 280px)',
                    )
                    create_action_card(
                        'fa-solid fa-sliders',
                        'Filtrado',
                        'Escolha tema e dificuldade para praticar do seu jeito.',
                        'Selecionar',
                        '/question_filtered',
                        min_height='clamp(200px, 24vh, 280px)',
                    )
                    create_action_card(
                        'fa-solid fa-list-check',
                        'Tarefas',
                        'Veja e resolva as atividades enviadas pelos seus professores.',
                        'Ver tarefas',
                        '/tasks',
                        min_height='clamp(200px, 24vh, 280px)',
                    )
                    create_action_card(
                        'fa-solid fa-clock-rotate-left',
                        'Histórico',
                        'Consulte suas partidas anteriores e acompanhe seu progresso.',
                        'Ver histórico',
                        '/player_history',
                        min_height='clamp(200px, 24vh, 280px)',
                    )
