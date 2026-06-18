import asyncio

from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared.errors import show_error

# opcoes que o aluno pode escolher (multipla escolha)
REPORT_REASONS_MC = [
    'Enunciado confuso ou incompleto',
    'Alternativa errada ou repetida',
    'Nenhuma alternativa parece correta',
    'Imagem não carrega ou está errada',
    'Explicação ou dica incorreta',
    'Outro problema',
]

# opcoes que o aluno pode escolher (associacao)
REPORT_REASONS_ASSOC = [
    'Enunciado confuso ou incompleto',
    'Termo ou definição incorreto',
    'Associação não faz sentido',
    'Imagem não carrega ou está errada',
    'Explicação incorreta',
    'Outro problema',
]


def reasons_for_question(question):
    # escolhe a lista certa conforme o tipo da questao
    if question.get('tipo') == 'associacao':
        return REPORT_REASONS_ASSOC
    return REPORT_REASONS_MC


async def submit_question_report(question, reason, match_id=None):
    # envia o reporte para a api (salva no banco)
    question_id = question.get('id')
    if not question_id:
        raise Exception('Não foi possível identificar a questão')

    payload = {
        'question_id': question_id,
        'question_type': question.get('tipo'),
        'reason': reason,
    }
    if match_id:
        payload['match_id'] = match_id

    await api_client.report_question_async(payload)
    return True


def open_report_dialog(question, match_id=None):
    # abre o popup para o aluno escolher o tipo de erro
    reasons = reasons_for_question(question)

    with ui.dialog() as dialog, ui.card().style(
        f'{cps.card_style()} width: min(420px, 92vw); gap: {cps.SECTION_GAP}px;'
    ):
        ui.label('Reportar problema').style(cps.title_style(3))
        ui.label('O que está errado nesta questão?').style(cps.body_style(16, 400))

        reason_select = ui.select(
            options=reasons,
            value=reasons[0],
            label='Tipo de problema',
        ).props('outlined dense').classes('w-full')

        with ui.row().classes('w-full items-center justify-end').style(f'gap: {cps.BLOCK_GAP}px;'):
            async def send_report():
                try:
                    await submit_question_report(
                        question,
                        reason_select.value,
                        match_id=match_id,
                    )
                    ui.notify('Problema reportado. Obrigado pelo feedback!', color='positive')
                    dialog.close()
                except Exception as error:
                    message = str(error)
                    if 'já reportou' in message.lower():
                        ui.notify(message, color='info')
                        dialog.close()
                    else:
                        show_error(error)

            def on_send_click():
                asyncio.create_task(send_report())

            cps.outline_button('Cancelar', dialog.close)
            ui.button('Enviar', on_click=on_send_click).props('no-caps unelevated').style(
                f'{cps.body_style(14, 500, cps.COLOR_WHITE)} '
                f'background-color: {cps.COLOR_RED} !important; '
                'border-radius: 8px; text-transform: none;'
            )

    dialog.open()


def report_icon_button(question, icon_style=None, match_id=None):
    # botao com icone de bandeira para reportar erro na questao
    style = icon_style or (
        'width: 36px; height: 36px; min-width: 36px; '
        f'border-radius: 8px; padding: 0; border: 2px solid {cps.COLOR_ACCENT};'
    )
    button = ui.button(
        on_click=lambda: open_report_dialog(question, match_id=match_id),
    ).props('flat round').style(style)
    button.tooltip('Reportar erro na questão')
    with button:
        ui.element('i').classes('fa-solid fa-flag').style(
            f'font-size: 15px; color: {cps.COLOR_BLUE};'
        )
    return button
