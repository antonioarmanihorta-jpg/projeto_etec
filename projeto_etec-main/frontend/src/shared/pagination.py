from nicegui import ui

from src import cps_style as cps
from src.shared.constants import ITEMS_PER_PAGE


def get_total_pages(total_items, per_page=ITEMS_PER_PAGE):
    # calcula quantas paginas a tabela precisa
    if total_items <= 0:
        return 1
    return (total_items + per_page - 1) // per_page


def paginate_rows(rows, page, per_page=ITEMS_PER_PAGE):
    # separa so as linhas da pagina atual
    if not rows:
        return []
    page = max(1, min(page, get_total_pages(len(rows), per_page)))
    start = (page - 1) * per_page
    return rows[start:start + per_page]


def page_button_style(selected):
    # botao azul quando e a pagina atual, branco nos demais
    if selected:
        return (
            f'background-color: {cps.COLOR_BLUE} !important; '
            f'color: {cps.COLOR_WHITE} !important; '
            f'border: 2px solid {cps.COLOR_BLUE} !important; '
            'border-radius: 8px; min-width: 32px; min-height: 32px; padding: 0 8px;'
        )
    return (
        f'background-color: {cps.COLOR_WHITE} !important; '
        f'color: {cps.COLOR_BLUE} !important; '
        f'border: 2px solid {cps.COLOR_BLUE} !important; '
        'border-radius: 8px; min-width: 32px; min-height: 32px; padding: 0 8px;'
    )


def render_pagination(area, current_page, total_items, on_page_click, per_page=ITEMS_PER_PAGE):
    # desenha os botoes 1, 2, 3... embaixo da tabela
    area.clear()
    pages = get_total_pages(total_items, per_page)
    current_page = min(current_page, pages)

    if pages <= 1:
        return current_page

    with area:
        for page_number in range(1, pages + 1):
            selected = page_number == current_page
            button = ui.button(
                str(page_number),
                on_click=lambda n=page_number: on_page_click(n),
            ).props('flat no-caps unelevated').classes(
                'btn-pagina btn-pagina-ativa' if selected else 'btn-pagina'
            )
            button.style(page_button_style(selected))
    return current_page
