from nicegui import ui

from src import cps_style as cps


def inject_homepage_css():
    # css compartilhado das homepages (hover nos cards e botoes)
    ui.add_css('''
        .area-central {
            display: flex;
            flex-direction: column;
            align-items: center;
            width: 100%;
            margin: 0 auto;
            gap: 28px;
        }
        .card-acao:hover {
            transform: translateY(-4px);
            box-shadow: 0 14px 36px var(--cps-shadow-hover) !important;
        }
        .btn-card:hover {
            background-color: #005C6D !important;
        }
        .btn-card .q-btn__content {
            color: #FFFFFF !important;
        }
        .btn-voltar .q-btn__content {
            color: var(--cps-outline-text) !important;
            font-size: 1.125rem;
        }
        .grade-cards {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            width: 100%;
        }
    ''')


def inject_student_homepage_css():
    # css extra da homepage do aluno (grade 4 colunas e responsivo)
    ui.add_css('''
        .painel-aluno .area-central {
            max-width: min(960px, 92vw);
            gap: clamp(12px, 2vh, 28px);
        }
        .painel-aluno .grade-cards {
            grid-template-columns: repeat(4, 1fr);
            gap: clamp(12px, 1.5vw, 20px);
        }
        @media (max-width: 900px) {
            .painel-aluno .grade-cards {
                grid-template-columns: repeat(2, 1fr);
            }
        }
        @media (max-width: 520px) {
            .painel-aluno .grade-cards {
                grid-template-columns: 1fr;
            }
        }
        @media (max-height: 720px) {
            .painel-aluno .card-acao {
                min-height: clamp(170px, 20vh, 220px);
            }
        }
    ''')


def create_action_card(icon, title, description, button_text, route, min_height='280px'):
    # monta um card branco com icone, texto e botao
    with ui.element('div').classes('card-acao').style(
        f'background: {cps.COLOR_SURFACE}; '
        'border-radius: 14px; '
        'padding: 24px; '
        'box-sizing: border-box; '
        'box-shadow: 0 6px 24px var(--cps-shadow); '
        'border: 1px solid var(--cps-border-soft); '
        'display: flex; '
        'flex-direction: column; '
        'align-items: flex-start; '
        'gap: 16px; '
        'height: 100%; '
        f'min-height: {min_height};'
    ):
        with ui.row().classes('items-center justify-center shrink-0').style(
            f'width: 64px; height: 64px; border-radius: 10px; '
            f'background-color: {cps.COLOR_NEUTRAL_BG}; '
            f'border: 2px solid {cps.COLOR_ACCENT};'
        ):
            ui.element('i').classes(icon).style(
                f'font-size: 30px; color: {cps.COLOR_BLUE};'
            )

        with ui.column().classes('w-full').style('gap: 8px; flex: 1;'):
            ui.label(title).style(cps.title_style(2))
            ui.label(description).style(cps.body_style(18, 400))

        def go_to_page():
            ui.navigate.to(route)

        ui.button(button_text, on_click=go_to_page).classes('w-full btn-card').props(
            'no-caps unelevated'
        ).style(
            f'background-color: {cps.COLOR_RED} !important; '
            f'{cps.body_style(18, 500, cps.COLOR_WHITE)} '
            'border-radius: 10px; '
            'padding: 10px 18px; '
            'min-height: 48px; '
            'margin-top: auto; '
            'text-transform: none;'
        )
