from nicegui import ui

from src import cps_style as cps
from src.shared.homepage import create_action_card, inject_homepage_css
from src.shared import page_layout as layout

page_width = cps.PAGE_WIDTH
cards_width = 900


@ui.page('/homepage_teacher')
def teacher_homepage():
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)
    inject_homepage_css()

    with ui.column().classes('w-full items-center').style(
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        'padding: 16px 24px; '
        'box-sizing: border-box; '
        'justify-content: center; '
        'overflow: hidden;'
    ):
        with ui.element('div').classes('area-central').style(
            f'max-width: {page_width}px; box-sizing: border-box;'
        ):
            def go_to_login():
                ui.navigate.to('/login')

            layout.page_toolbar(go_to_login)

            layout.page_title_block(
                'Painel do professor',
                'Gerencie tarefas, perguntas e acompanhe o desempenho dos alunos.',
            )

            with ui.element('div').style(
                f'max-width: {cards_width}px; width: 100%; box-sizing: border-box;'
            ):
                with ui.element('div').classes('grade-cards'):
                    create_action_card(
                        'fa-solid fa-tasks',
                        'Tarefas',
                        'Crie e acompanhe as atividades enviadas aos alunos.',
                        'Gerenciar tarefas',
                        '/manage_tasks',
                    )
                    create_action_card(
                        'fa-solid fa-circle-question',
                        'Questões',
                        'Cadastre e organize o banco de questões das suas turmas.',
                        'Gerenciar questões',
                        '/manage_question',
                    )
                    create_action_card(
                        'fa-solid fa-chart-line',
                        'Desempenho',
                        'Consulte resultados e evolução dos alunos.',
                        'Ver desempenho',
                        '/student_report',
                    )
