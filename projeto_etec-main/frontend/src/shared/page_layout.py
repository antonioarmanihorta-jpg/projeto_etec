from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared.ui_preferences import render_preference_controls

def _toolbar_button_style(responsive=False):
    # estilo dos botoes da barra superior (voltar e sair)
    if responsive:
        return (
            f'background-color: {cps.COLOR_OUTLINE_BG} !important; '
            f'color: {cps.COLOR_OUTLINE_TEXT} !important; '
            f'border: 2px solid {cps.COLOR_OUTLINE_BORDER} !important; '
            f'{cps.body_style(18, 500, cps.COLOR_OUTLINE_TEXT, extra="font-size: clamp(0.875rem, 1.6vh, 1.125rem);")} '
            'border-radius: clamp(8px, 1vh, 10px); '
            'padding: clamp(6px, 0.8vh, 8px) clamp(14px, 1.5vw, 18px); '
            'min-height: clamp(36px, 4.5vh, 44px); '
            'text-transform: none;'
        )
    return (
        f'background-color: {cps.COLOR_OUTLINE_BG} !important; '
        f'color: {cps.COLOR_OUTLINE_TEXT} !important; '
        f'border: 2px solid {cps.COLOR_OUTLINE_BORDER} !important; '
        f'{cps.body_style(18, 500, cps.COLOR_OUTLINE_TEXT)} '
        'border-radius: 10px; '
        'padding: 8px 18px; '
        'min-height: 44px; '
        'text-transform: none;'
    )


def logout_user():
    # encerra a sessao e volta para o login
    api_client.clear_session()
    ui.navigate.to('/login')


def page_toolbar(on_back, back_label='Voltar', responsive=False, show_logout=True):
    # linha de cima: voltar, sair (opcional) e marca LabQuiz
    row_height = 'min-height: clamp(36px, 4.5vh, 44px);' if responsive else 'min-height: 44px;'
    button_style = _toolbar_button_style(responsive)
    left_gap = 'gap: clamp(8px, 1vw, 12px);' if responsive else 'gap: 12px;'

    with ui.row().classes('w-full items-center justify-between').style(row_height):
        with ui.row().classes('items-center').style(left_gap):
            back_button = ui.button(back_label, on_click=on_back).props('no-caps').classes('btn-voltar')
            back_button.style(button_style)

            if show_logout:
                logout_button = ui.button('Sair', on_click=logout_user).props('no-caps').classes('btn-sair')
                logout_button.style(button_style)

        with ui.row().classes('items-center').style(
            'gap: clamp(8px, 1vw, 12px);' if responsive else 'gap: 12px;'
        ):
            render_preference_controls(compact=responsive)

            brand_gap = 'gap: clamp(6px, 0.8vw, 10px);' if responsive else 'gap: 10px;'
            with ui.row().classes('items-center').style(brand_gap):
                if responsive:
                    icon_box = (
                        f'width: clamp(36px, 4.5vh, 44px); height: clamp(36px, 4.5vh, 44px); '
                        f'border-radius: clamp(8px, 1vh, 10px); '
                        f'background-color: {cps.COLOR_SURFACE}; '
                        f'border: 2px solid {cps.COLOR_ACCENT};'
                    )
                    icon_size = f'font-size: clamp(1rem, 2vh, 1.25rem); color: {cps.COLOR_BLUE};'
                    label_style = cps.title_style(
                        3, color=cps.COLOR_BLUE, extra='font-size: clamp(1rem, 2vh, 1.25rem);'
                    )
                else:
                    icon_box = (
                        f'width: 44px; height: 44px; border-radius: 10px; '
                        f'background-color: {cps.COLOR_SURFACE}; '
                        f'border: 2px solid {cps.COLOR_ACCENT};'
                    )
                    icon_size = f'font-size: 1.25rem; color: {cps.COLOR_BLUE};'
                    label_style = cps.title_style(3, color=cps.COLOR_BLUE)

                with ui.row().classes('items-center justify-center shrink-0').style(icon_box):
                    ui.element('i').classes('fa-solid fa-graduation-cap').style(icon_size)
                ui.label('LabQuiz').style(label_style)


def page_title_block(title, subtitle=None, title_extra='text-align: center;', responsive=False):
    # titulo central da pagina com linha accent
    gap = 'gap: clamp(6px, 1vh, 10px);' if responsive else 'gap: 10px;'
    with ui.column().classes('w-full items-center').style(gap):
        ui.label(title).style(cps.title_style(1, extra=title_extra))
        accent = (
            f'width: clamp(40px, 5vw, 64px); height: clamp(3px, 0.4vh, 4px); '
            f'background: {cps.COLOR_ACCENT}; border-radius: 4px;'
            if responsive else
            f'width: 64px; height: 4px; background: {cps.COLOR_ACCENT}; border-radius: 4px;'
        )
        ui.element('div').style(accent)
        if subtitle:
            ui.label(subtitle).style(cps.body_style(18, 300, extra='text-align: center;'))
