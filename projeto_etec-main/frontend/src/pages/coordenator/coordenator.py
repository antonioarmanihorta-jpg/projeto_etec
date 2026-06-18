from nicegui import ui

from src import cps_style as cps
from src.shared.homepage import create_action_card, inject_homepage_css
from src.shared import page_layout as layout

# tamanhos usados para centralizar a pagina
page_width = cps.PAGE_WIDTH
cards_width = 900


@ui.page('/coordenator')
def coordinator_page():
    # deixa o fundo igual às outras telas
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_homepage_css()

    # coluna que ocupa a tela inteira (menos a faixa vermelha)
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

            layout.page_title_block('Painel do coordenador', 'Gerencie usuários, relatórios e o banco de questões.')

            # os 3 cards principais
            with ui.element('div').style(
                f'max-width: {cards_width}px; width: 100%; box-sizing: border-box;'
            ):
                with ui.element('div').classes('grade-cards'):
                    create_action_card(
                        'fa-solid fa-school',
                        'Gestão escolar',
                        'Cadastre professores, alunos e permissões de acesso.',
                        'Gerenciar usuários',
                        '/manage_acess',
                    )
                    create_action_card(
                        'fa-solid fa-chart-bar',
                        'Relatórios',
                        'Visualize indicadores consolidados da unidade.',
                        'Ver relatórios',
                        '/reports',
                    )
                    create_action_card(
                        'fa-solid fa-circle-question',
                        'Gestão de questões',
                        'Revise e mantenha o banco de questões da escola.',
                        'Gerenciar questões',
                        '/manage_question_coordinator',
                    )
