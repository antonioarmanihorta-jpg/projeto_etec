import inspect


def get_table_row(event):
    # pega a linha clicada na tabela (formato do evento do NiceGUI)
    args = event.args
    if isinstance(args, dict) and 'row' in args:
        return args['row']
    if isinstance(args, dict):
        return args
    if isinstance(args, list) and args:
        first = args[0]
        if isinstance(first, dict) and 'row' in first:
            return first['row']
        return first
    return args


def bind_table_event(table, event_name, handler):
    # liga clique da tabela na funcao certa (sync ou async)
    if inspect.iscoroutinefunction(handler):
        async def wrapper(event):
            await handler(get_table_row(event))
        table.on(event_name, wrapper)
    else:
        def wrapper(event):
            handler(get_table_row(event))
        table.on(event_name, wrapper)
