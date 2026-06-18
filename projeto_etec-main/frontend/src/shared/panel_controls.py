from nicegui import ui

from src import cps_style as cps

_FILTER_BUTTON_STYLE = (
    f'{cps.body_style(16, 500)} '
    'border-radius: 8px; padding: 6px 12px; min-height: 36px; text-transform: none; letter-spacing: 0;'
)

FILTER_BUTTON_STYLE = _FILTER_BUTTON_STYLE


def get_tab_button_style(selected):
    # estilo azul quando a aba esta selecionada
    if selected:
        return (
            f'{_FILTER_BUTTON_STYLE} border-radius: 0; min-width: 120px; '
            f'background-color: {cps.COLOR_BLUE} !important; color: {cps.COLOR_WHITE} !important;'
        )
    return (
        f'{_FILTER_BUTTON_STYLE} border-radius: 0; min-width: 120px; '
        f'background-color: {cps.COLOR_WHITE} !important; color: {cps.COLOR_BLUE} !important;'
    )


def apply_tab_button_style(button, selected):
    # aplica estilo e classe da aba selecionada
    button.style(get_tab_button_style(selected))
    button.classes(
        replace='btn-aba-segmento btn-aba-selecionada' if selected else 'btn-aba-segmento'
    )


def create_tab_button(option, selected, on_click, icon):
    # botao de aba segmentada com icone
    button = ui.button(on_click=on_click).props('flat no-caps unelevated').classes(
        'btn-aba-segmento btn-aba-selecionada' if selected else 'btn-aba-segmento'
    )
    button.style(get_tab_button_style(selected))
    with button:
        with ui.row().classes('items-center no-wrap').style('gap: 8px;'):
            ui.element('i').classes(f'fa-solid {icon} ico-aba-segmento')
            ui.label(option).classes('texto-aba-segmento').style(
                cps.body_style(16, 500, extra='font-size: clamp(13px, 1.5vh, 16px);')
            )
    return button


def create_new_button(text, on_click):
    # botao vermelho para criar registro novo
    ui.button(text, on_click=on_click).props('no-caps unelevated').classes(
        'btn-card btn-novo-manage'
    ).style(
        f'background-color: {cps.COLOR_RED} !important; '
        f'{cps.body_style(16, 500, cps.COLOR_WHITE)} '
        'border-radius: 10px; '
        'text-transform: none; '
        'border: none; '
        'box-shadow: none; '
    )
