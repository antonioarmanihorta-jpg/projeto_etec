from nicegui import ui

from src import cps_style as cps
from src.shared.panel_styles import filters_body_style


def create_filter_dialog(on_clear, card_style, build_body, section_gap=None, manage_style=False):
    # shell do dialogo Filtros: titulo, corpo, Limpar e Fechar
    gap = section_gap if section_gap is not None else cps.SECTION_GAP
    if manage_style:
        with ui.dialog() as dialog, ui.element('div').classes('dialog-filtros-card').style(
            f'{card_style} max-width: 520px; width: 100%; '
            f'display: flex; flex-direction: column; gap: {gap}px;'
        ):
            ui.label('Filtros').style(cps.title_style(3))
            with ui.element('div').classes('dialog-filtros-corpo'):
                build_body()
            with ui.element('div').classes('dialog-filtros-rodape'):
                clear_btn = ui.button(
                    'Limpar filtros',
                    on_click=on_clear,
                ).props('flat no-caps').style(
                    f'{cps.body_style(14, 500, cps.COLOR_RED)} text-transform: none;'
                )
                clear_btn.set_visibility(False)
                cps.outline_button('Fechar', dialog.close)
        return dialog, clear_btn

    with ui.dialog() as dialog, ui.card().style(
        f'{card_style} width: min(480px, 92vw); gap: {gap}px;'
    ):
        ui.label('Filtros').style(cps.title_style(3))
        with ui.element('div').style(filters_body_style()):
            build_body()
        with ui.row().classes('w-full items-center justify-between'):
            clear_btn = ui.button(
                'Limpar filtros',
                on_click=on_clear,
            ).props('flat no-caps').style(
                f'{cps.body_style(14, 500, cps.COLOR_RED)} text-transform: none;'
            )
            clear_btn.set_visibility(False)
            cps.outline_button('Fechar', dialog.close)
    return dialog, clear_btn
