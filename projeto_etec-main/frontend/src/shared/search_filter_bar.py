from nicegui import ui

# classes CSS usadas em paginas com btn-filters-banco (EN)
FILTER_CLASSES_EN = {
    'bar': 'barra-busca-filters',
    'wrap': 'btn-filters-banco-wrap',
    'btn': 'btn-filters-banco',
    'badge': 'badge-filters-ativos',
}

# classes CSS usadas em paginas com btn-filtros-banco (PT)
FILTER_CLASSES_PT = {
    'bar': 'barra-busca-filtros',
    'wrap': 'btn-filtros-banco-wrap',
    'btn': 'btn-filtros-banco',
    'badge': 'badge-filtros-ativos',
}


def build_search_filter_bar(build_search, on_open_filters, classes=None):
    # monta barra de busca com botao de filtros (classes EN ou PT)
    css = classes or FILTER_CLASSES_EN
    with ui.element('div').classes(css['bar']):
        with ui.element('div').classes('barra-busca-manage'):
            build_search()
        with ui.element('div').classes(css['wrap']):
            filters_btn = ui.button(on_click=on_open_filters).props(
                'flat no-caps unelevated'
            ).classes(css['btn'])
            filters_btn.tooltip('Filtros')
            with filters_btn:
                ui.element('i').classes('fa-solid fa-sliders')
            filters_badge = ui.label('0').classes(css['badge'])
            filters_badge.set_visibility(False)
    return filters_btn, filters_badge
