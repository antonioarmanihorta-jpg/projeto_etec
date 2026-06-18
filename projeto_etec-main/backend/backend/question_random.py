import asyncio
import random
import time

from nicegui import ui

from src import api_client
from src.shared import page_layout as layout
from src import cps_style as cps
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared.question_report import report_icon_button
from src.shared import pagination as pag
from src.shared.adaptive_difficulty import (
    create_adaptive_state,
    pick_question_for_level,
    register_adaptive_result,
    render_difficulty_badge,
)
from src.shared.ui_preferences import render_preference_controls

TIME_PER_QUESTION = 60
MC_COUNT = 8
ASSOCIATION_COUNT = 2

# estilos reutilizados durante a partida
_ESTILO_CARTAO = (
    f'background: {cps.COLOR_WHITE}; border-radius: 12px; padding: 16px; '
    'box-sizing: border-box; box-shadow: 0 8px 24px rgba(0, 92, 109, 0.12); '
    'width: 100%; height: 100%; max-height: 100%; '
    'display: flex; flex-direction: column; overflow: hidden;'
)

_ESTILO_BOTAO_DESTAQUE = (
    f'width: 100%; margin-top: 16px; {cps.body_style(16, 500, cps.COLOR_WHITE)} '
    f'background-color: {cps.COLOR_RED} !important; color: {cps.COLOR_WHITE} !important; '
    f'border: 2px solid {cps.COLOR_RED} !important; '
    'border-radius: 8px; text-transform: none; min-height: 48px;'
)

_ESTILO_BOTAO_OPCAO = (
    f'width: 100%; margin-top: 8px; {cps.body_style(16, 500, cps.COLOR_BLUE)} '
    f'background-color: {cps.COLOR_WHITE} !important; '
    f'color: {cps.COLOR_BLUE} !important; '
    f'border: 2px solid {cps.COLOR_BLUE} !important; '
    'border-radius: 8px; min-height: 44px; text-transform: none;'
)

_ESTILO_BOTAO_OPCAO_ERRADA = (
    f'width: 100%; margin-top: 8px; {cps.body_style(16, 500, cps.COLOR_RED)} '
    f'background-color: {cps.COLOR_WHITE} !important; '
    f'color: {cps.COLOR_RED} !important; '
    f'border: 2px solid {cps.COLOR_RED} !important; '
    'border-radius: 8px; min-height: 44px; text-transform: none;'
)

_ESTILO_BOTAO_OPCAO_INATIVA = (
    f'width: 100%; margin-top: 8px; {cps.body_style(16, 500, cps.COLOR_BLUE)} '
    f'background-color: {cps.COLOR_WHITE} !important; '
    f'color: {cps.COLOR_BLUE} !important; '
    f'border: 2px solid {cps.COLOR_BLUE} !important; '
    'border-radius: 8px; min-height: 44px; text-transform: none;'
)

_ESTILO_BOTAO_CORRETO = (
    f'width: 100%; margin-top: 8px; {cps.body_style(16, 500, cps.COLOR_WHITE)} '
    f'background-color: {cps.COLOR_BLUE} !important; color: {cps.COLOR_WHITE} !important; '
    f'border: 2px solid {cps.COLOR_BLUE} !important; border-radius: 8px; min-height: 44px;'
)

_ESTILO_ICONE_AJUDA = (
    'width: 36px; height: 36px; min-width: 36px; border-radius: 8px; padding: 0;'
)

_ESTILO_CAIXA_FEEDBACK = (
    'width: 100%; gap: 8px; padding: 12px 16px; border-radius: 8px; '
    f'background-color: {cps.COLOR_NEUTRAL_BG}; box-sizing: border-box;'
)



def multiple_choice_to_game(detail):
    # converte resposta da api para o formato usado no jogo
    return {
        'id': detail.get('id'),
        'tipo': 'multipla_escolha',
        'pergunta': detail['enunciado'],
        'opcoes': detail['opcoes'],
        'correta': detail['correta'],
        'dica': detail.get('dica') or 'Pense com calma sobre o enunciado.',
        'explicacao': detail.get('explicacao') or 'Sem explicação disponível.',
        'imagem_enunciado': detail.get('imagem_enunciado') or '',
        'descricao_imagem_enunciado': detail.get('descricao_imagem_enunciado') or '',
        'direitos_imagem_enunciado': detail.get('direitos_imagem_enunciado') or '',
        'imagens_opcoes': detail.get('imagens_opcoes') or [],
        'descricoes_imagens_opcoes': detail.get('descricoes_imagens_opcoes') or [],
        'direitos_imagens_opcoes': detail.get('direitos_imagens_opcoes') or [],
        'dificuldade': detail.get('dificuldade') or 'Médio',
        'pool_key': f"mc-{detail.get('id')}",
    }


def association_to_game(detail):
    # converte resposta da api para o formato usado no jogo
    return {
        'id': detail.get('id'),
        'tipo': 'associacao',
        'pergunta': detail['enunciado'],
        'pares': detail['pares'],
        'explicacao': detail.get('explicacao') or 'Sem explicação disponível.',
        'dificuldade': detail.get('dificuldade') or 'Médio',
        'pool_key': f"a-{detail.get('id')}",
    }


async def load_question_pool(token):
    # carrega o banco de questoes ativas com nivel de dificuldade
    mc_questions = [
        q for q in await api_client.listar_multipla_async(token)
        if q.get('status') == 'Ativa'
    ]
    association_questions = [
        q for q in await api_client.listar_associacao_async(token)
        if q.get('status') == 'Ativa'
    ]
    if not mc_questions and not association_questions:
        return []

    fetch_tasks = [api_client.buscar_multipla_async(q['id'], token) for q in mc_questions]
    fetch_tasks += [api_client.buscar_associacao_async(q['id'], token) for q in association_questions]
    details = await asyncio.gather(*fetch_tasks)

    pool = [multiple_choice_to_game(d) for d in details[:len(mc_questions)]]
    pool += [association_to_game(d) for d in details[len(mc_questions):]]
    random.shuffle(pool)
    return pool


async def load_match_questions(token):
    # compatibilidade: retorna um subconjunto fixo (nao usado no modo adaptativo)
    pool = await load_question_pool(token)
    if not pool:
        return []
    total = min(MC_COUNT + ASSOCIATION_COUNT, len(pool))
    return random.sample(pool, total)


def score_box(current_points: int):
    # caixa verde que aparece quando o aluno acerta
    with ui.row().classes('w-full shrink-0 items-center justify-center').style(
        f'{_ESTILO_CAIXA_FEEDBACK} border: 2px solid {cps.COLOR_BLUE};'
    ):
        ui.element('i').classes('fa-solid fa-circle-check').style(
            f'font-size: 16px; color: {cps.COLOR_BLUE};'
        )
        ui.label(f'+1 ponto! Pontuação: {current_points}').style(cps.body_style(16, 500, cps.COLOR_BLUE))


def explanation_box(text: str):
    # caixa vermelha com explicacao da questao
    with ui.column().classes('w-full shrink-0').style(
        f'{_ESTILO_CAIXA_FEEDBACK} border: 2px solid {cps.COLOR_RED};'
    ):
        ui.label('Explicação').style(cps.body_style(16, 500, cps.COLOR_RED))
        ui.label(text).style(cps.body_style(16, 400))


_LARGURA_PAINEL_AJUDA = 280
_ALTURA_ICONES_AJUDA = 36
_ALTURA_SLOT_DICA = 84


def performance_message(points: int, limit: int) -> tuple[str, str, str]:
    # titulo, subtitulo e cor do icone conforme o desempenho
    if limit == 0:
        return 'Partida concluída', '', cps.COLOR_BLUE
    pct = round(points / limit * 100)
    if pct == 100:
        return 'Excelente!', 'Todas as questões corretas.', cps.COLOR_BLUE
    if pct >= 70:
        return 'Muito bem!', 'Ótimo desempenho na partida.', cps.COLOR_BLUE
    if pct >= 50:
        return 'Bom trabalho!', 'Continue praticando.', cps.COLOR_ACCENT
    return 'Continue!', 'Revise o conteúdo e tente de novo.', cps.COLOR_RED


def footer_text(points: int, limit: int) -> tuple[str, str]:
    # texto do rodape da tela final
    pct = round(points / limit * 100) if limit else 0
    if pct == 100:
        return 'Parabéns!', 'Desempenho perfeito nesta partida.'
    if pct >= 70:
        return 'Muito bom!', 'Você mandou bem — continue assim.'
    if pct >= 50:
        return 'Boa partida!', 'Pratique mais para evoluir ainda mais.'
    return 'Partida concluída!', 'Revise o conteúdo e tente outra vez.'


def finished_quiz_screen(
    points: int,
    limit: int,
    task_mode: bool = False,
    task_result: dict | None = None,
) -> None:
    # monta a tela quando o aluno termina todas as questoes
    pct = round(points / limit * 100) if limit else 0
    title, subtitle, highlight_color = performance_message(points, limit)
    footer_title, footer_body = footer_text(points, limit)
    icon = 'fa-solid fa-trophy' if pct >= 70 else 'fa-solid fa-medal'

    with ui.column().classes('w-full h-full').style(
        'flex: 1; min-height: 0; display: flex; flex-direction: column; '
        'align-items: center; justify-content: space-between; '
        'padding: 12px 8px; box-sizing: border-box; overflow: hidden; gap: 20px;'
    ):
        with ui.column().classes('w-full items-center justify-center').style(
            'flex: 1; min-height: 0; gap: 24px;'
        ):
            with ui.row().classes('items-center').style('gap: 20px;'):
                with ui.element('div').classes('flex items-center justify-center shrink-0').style(
                    'width: 96px; height: 96px; border-radius: 50%; '
                    f'background: {cps.COLOR_NEUTRAL_BG}; '
                    f'border: 3px solid {cps.COLOR_ACCENT}; '
                    'box-shadow: 0 8px 20px rgba(0, 92, 109, 0.12);'
                ):
                    ui.element('i').classes(icon).style(f'font-size: 40px; color: {highlight_color};')
                with ui.column().style('gap: 6px;'):
                    end_title = 'Tarefa finalizada!' if task_mode else 'Quiz finalizado!'
                    ui.label(end_title).style(cps.title_style(1))
                    ui.label(title).style(cps.title_style(2, color=highlight_color))
                    if subtitle:
                        ui.label(subtitle).style(cps.body_style(16, 400))

            with ui.column().classes('w-full').style(
                f'gap: 16px; padding: 24px 28px; border-radius: 12px; '
                f'background-color: {cps.COLOR_NEUTRAL_BG}; '
                f'border: 2px solid {cps.COLOR_ACCENT}; box-sizing: border-box;'
            ):
                if task_mode and task_result:
                    max_score = task_result.get('nota_maxima') or limit
                    best_score = task_result.get('melhor_nota') or 0
                    attempt_score = task_result.get('nota_tentativa') or 0
                    remaining = task_result.get('tentativas_restantes') or 0
                    ui.label('Resultado da tarefa').style(
                        cps.title_style(3, color=cps.COLOR_BLUE, extra='text-align: center;')
                    )
                    with ui.row().classes('w-full items-baseline justify-center').style('gap: 10px;'):
                        ui.label(f'{best_score}').style(
                            cps.title_style(1, color=cps.COLOR_BLUE, extra='font-size: 48px; line-height: 52px;')
                        )
                        ui.label(f'/ {max_score}').style(cps.title_style(2, color=cps.COLOR_TEXT))
                    ui.label(f'Nota desta tentativa: {attempt_score}/{max_score}').style(
                        cps.body_style(16, 400, extra='text-align: center;')
                    )
                    ui.label(f'Acertos: {points} de {limit}').style(
                        cps.body_style(16, 400, extra='text-align: center;')
                    )
                    if remaining > 0:
                        ui.label(
                            f'Você ainda tem {remaining} tentativa(s). '
                            'A nota final será a da sua melhor tentativa.'
                        ).style(cps.body_style(14, 400, extra='text-align: center;'))
                    else:
                        ui.label(
                            'Tentativas esgotadas. A nota acima é a da sua melhor tentativa.'
                        ).style(cps.body_style(14, 500, cps.COLOR_BLUE, extra='text-align: center;'))
                else:
                    ui.label('Sua pontuação').style(
                        cps.title_style(3, color=cps.COLOR_BLUE, extra='text-align: center;')
                    )
                    with ui.row().classes('w-full items-baseline justify-center').style('gap: 10px;'):
                        ui.label(str(points)).style(
                            cps.title_style(1, color=cps.COLOR_BLUE, extra='font-size: 48px; line-height: 52px;')
                        )
                        ui.label(f'/ {limit}').style(cps.title_style(2, color=cps.COLOR_TEXT))
                        ui.label(f'({pct}%)').style(cps.body_style(18, 500, cps.COLOR_BLUE))
                    with ui.element('div').classes('w-full').style(
                        f'height: 12px; background-color: {cps.COLOR_WHITE}; '
                        'border-radius: 6px; overflow: hidden;'
                    ):
                        ui.element('div').style(
                            f'width: {pct}%; height: 100%; '
                            f'background: linear-gradient(90deg, {cps.COLOR_BLUE}, {cps.COLOR_ACCENT});'
                        )

        with ui.row().classes('w-full items-center shrink-0').style(
            f'gap: 20px; padding: 16px 20px; border-radius: 12px; box-sizing: border-box; '
            f'background-color: {cps.COLOR_NEUTRAL_BG}; border: 2px solid {cps.COLOR_BLUE};'
        ):
            with ui.column().classes('flex-grow min-w-0').style('gap: 6px;'):
                ui.label(footer_title).style(cps.title_style(3, color=cps.COLOR_BLUE))
                ui.label(footer_body).style(cps.body_style(16, 400))
            with ui.column().classes('shrink-0').style('gap: 10px; min-width: 180px;'):
                back_label = 'Voltar às tarefas' if task_mode else 'Voltar ao menu'
                back_url = '/tasks' if task_mode else '/homepage_student'
                ui.button(
                    back_label,
                    on_click=lambda: ui.navigate.to(back_url),
                ).classes('w-full').style(
                    f'background-color: {cps.COLOR_RED} !important; color: {cps.COLOR_WHITE} !important; '
                    f'{cps.body_style(16, 500, cps.COLOR_WHITE)} '
                    'border-radius: 8px; min-height: 48px; text-transform: none;'
                )
                if not task_mode:
                    ui.button(
                        'Jogar novamente',
                        on_click=lambda: ui.navigate.to('/question_random'),
                    ).classes('w-full').style(
                        f'{cps.body_style(16, 500, cps.COLOR_BLUE)} '
                        f'background-color: {cps.COLOR_WHITE} !important; '
                        f'border: 2px solid {cps.COLOR_BLUE} !important; '
                        'border-radius: 8px; min-height: 48px; text-transform: none;'
                    )


@ui.page('/question_random')
async def question_random_page():
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    token = session_token or api_client.obter_token()

    # destino do botao voltar (muda quando for tarefa)
    navigation = {'back': '/homepage_student'}
    task_mode = False
    task_title = ''
    time_limit_min = 30
    task_id = None
    final_task_result = None

    # controla se a partida esta em andamento (para confirmar saida)
    match_progress = {'active': False, 'finished': False}
    pending_leave_action = {'callback': None}

    def leave_to_back():
        ui.navigate.to(navigation['back'])

    def leave_and_logout():
        layout.logout_user()

    def apply_confirmed_leave():
        leave_match_dialog.close()
        callback = pending_leave_action['callback']
        pending_leave_action['callback'] = None
        if callback:
            callback()

    def cancel_leave():
        pending_leave_action['callback'] = None
        leave_match_dialog.close()

    def confirm_before_leave(callback):
        # pergunta antes de sair se a partida ainda nao foi salva
        if match_progress['active'] and not match_progress['finished']:
            pending_leave_action['callback'] = callback
            leave_match_dialog.open()
            return
        callback()

    with ui.dialog().props('persistent') as leave_match_dialog, ui.element('div').style(
        f'{cps.card_style()} max-width: 420px; width: 100%; '
        f'gap: {cps.BLOCK_GAP}px; display: flex; flex-direction: column;'
    ):
        ui.label('Sair da partida?').style(cps.title_style(3))
        ui.label(
            'Se você sair agora, a pontuação e o progresso desta partida não serão salvos.'
        ).style(cps.body_style(16, 400))
        with ui.row().classes('w-full justify-end items-center flex-nowrap').style(
            f'gap: {cps.SECTION_GAP}px;'
        ):
            cps.outline_button('Continuar jogando', cancel_leave)
            cps.primary_button('Sair mesmo assim', apply_confirmed_leave)

    cps.apply_page_background(no_scroll=True)
    cps.institutional_header()

    with ui.column().classes('w-full items-center').style(
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        'padding: 16px 24px 20px; '
        'box-sizing: border-box; '
        'gap: 16px; '
        'overflow: hidden; '
        'justify-content: flex-start;'
    ):
        with ui.row().classes('w-full items-center justify-between shrink-0').style(
            'max-width: 960px;'
        ):
            with ui.row().classes('items-center').style('gap: 12px;'):
                cps.secondary_button('Voltar', lambda: confirm_before_leave(leave_to_back))
                cps.secondary_button('Sair', lambda: confirm_before_leave(leave_and_logout))
            with ui.row().classes('items-center').style('gap: 12px;'):
                render_preference_controls()
                cps.labquiz_brand()

        with ui.column().classes('w-full').style(
            'flex: 1; min-height: 0; max-width: 960px; overflow: hidden; '
            'display: flex; flex-direction: column;'
        ):
            container = ui.column().classes('w-full').style(
                'flex: 1; min-height: 0; overflow: hidden;'
            )

    try:
        if not token:
            raise Exception('Faça login novamente')

        filtered_session = None
        try:
            from nicegui import app
            filtered_session = app.storage.user.pop('partida_jogo', None)
        except Exception:
            pass

        if filtered_session:
            match_questions = filtered_session['perguntas']
            match_id = filtered_session['partida_id']
            match_start = filtered_session.get('inicio', time.time())
            match_finished = False
            if filtered_session.get('tarefa_id'):
                task_mode = True
                task_id = filtered_session['tarefa_id']
                task_title = filtered_session.get('titulo_tarefa') or ''
                time_limit_min = int(filtered_session.get('tempo_limite') or 30)
                navigation['back'] = '/tasks'
        else:
            match_questions = []
            match_id = None
            match_start = time.time()
            match_finished = False

        use_adaptive = not task_mode
        question_pool = []
        used_pool_keys = set()
        adaptive_state = create_adaptive_state('Médio')

        if use_adaptive:
            if filtered_session:
                question_pool = list(match_questions)
                match_questions = []
            else:
                question_pool = await load_question_pool(token)
                if not question_pool:
                    container.clear()
                    with container:
                        with ui.element('div').style(_ESTILO_CARTAO):
                            ui.label('Nenhuma questão disponível no banco.').style(cps.body_style(16, 400))
                            ui.button(
                                'Voltar ao menu',
                                on_click=lambda: ui.navigate.to('/homepage_student'),
                            ).style(_ESTILO_BOTAO_DESTAQUE)
                    return

            match_type = (
                'Múltipla escolha'
                if sum(1 for q in question_pool if q['tipo'] == 'multipla_escolha')
                >= sum(1 for q in question_pool if q['tipo'] == 'associacao')
                else 'Associação'
            )
            if filtered_session:
                limit = len(question_pool)
            else:
                limit = min(MC_COUNT + ASSOCIATION_COUNT, len(question_pool))

            if not filtered_session:
                match_data = await api_client.iniciar_partida_async({
                    'modo': 'Aleatório',
                    'tipo': match_type,
                    'dificuldade': adaptive_state['current_level'],
                    'num_questoes': limit,
                }, token)
                match_id = match_data['id']
        else:
            if not filtered_session:
                match_questions = await load_match_questions(token)
                if not match_questions:
                    container.clear()
                    with container:
                        with ui.element('div').style(_ESTILO_CARTAO):
                            ui.label('Nenhuma questão disponível no banco.').style(cps.body_style(16, 400))
                            ui.button(
                                'Voltar ao menu',
                                on_click=lambda: ui.navigate.to('/homepage_student'),
                            ).style(_ESTILO_BOTAO_DESTAQUE)
                    return

                match_type = (
                    'Múltipla escolha'
                    if sum(1 for p in match_questions if p['tipo'] == 'multipla_escolha')
                    >= sum(1 for p in match_questions if p['tipo'] == 'associacao')
                    else 'Associação'
                )
                match_data = await api_client.iniciar_partida_async({
                    'modo': 'Aleatório',
                    'tipo': match_type,
                    'dificuldade': 'Médio',
                    'num_questoes': len(match_questions),
                }, token)
                match_id = match_data['id']
                match_start = time.time()
                match_finished = False

        if use_adaptive and not question_pool:
            container.clear()
            with container:
                with ui.element('div').style(_ESTILO_CARTAO):
                    ui.label('Nenhuma questão disponível no banco.').style(cps.body_style(16, 400))
                    ui.button(
                        'Voltar ao menu',
                        on_click=lambda: ui.navigate.to('/homepage_student'),
                    ).style(_ESTILO_BOTAO_DESTAQUE)
            return

        if not use_adaptive and not match_questions:
            container.clear()
            with container:
                with ui.element('div').style(_ESTILO_CARTAO):
                    ui.label('Nenhuma questão disponível no banco.').style(cps.body_style(16, 400))
                    ui.button(
                        'Voltar ao menu',
                        on_click=lambda: ui.navigate.to('/homepage_student'),
                    ).style(_ESTILO_BOTAO_DESTAQUE)
            return
    except Exception as error:
        show_error(error)
        container.clear()
        with container:
            with ui.element('div').style(_ESTILO_CARTAO):
                ui.label('Não foi possível iniciar a partida.').style(cps.body_style(16, 400))
        return

    points = 0
    current_timer = None
    global_timer_started = False
    index = 0
    if not use_adaptive:
        limit = len(match_questions)
    match_progress['active'] = True

    @ui.refreshable
    def difficulty_badge():
        if use_adaptive:
            render_difficulty_badge(adaptive_state['current_level'])

    def apply_adaptive_result(is_correct):
        if not use_adaptive:
            return
        register_adaptive_result(adaptive_state, is_correct)
        difficulty_badge.refresh()

    def remaining_total_time():
        if not task_mode:
            return TIME_PER_QUESTION
        total_seconds = time_limit_min * 60
        return max(0, total_seconds - int(time.time() - match_start))

    def format_time(seconds):
        if task_mode:
            minutes, remainder = divmod(seconds, 60)
            return f'{minutes}:{remainder:02d}'
        return f'{seconds}s'

    async def end_by_total_time():
        nonlocal index
        stop_timer()
        index = limit
        await show_question()

    async def finish_match():
        nonlocal match_finished, final_task_result
        if match_finished or not match_id:
            return
        try:
            tempo = max(1, int(time.time() - match_start))
            await api_client.finalizar_partida_async(
                match_id,
                {'pontos': points, 'tempo_segundos': tempo},
                token,
            )
            if task_mode and task_id:
                final_task_result = await api_client.registrar_tentativa_tarefa_async(
                    task_id,
                    {
                        'acertos': points,
                        'total_questoes': limit,
                        'tempo_segundos': tempo,
                    },
                    token,
                )
            match_finished = True
            match_progress['finished'] = True
        except Exception as error:
            ui.notify(f'Partida concluída, mas não foi salva: {error}', color='warning')

    def stop_timer():
        nonlocal current_timer
        if current_timer:
            current_timer.cancel()
            current_timer = None

    async def advance(correct):
        nonlocal index
        stop_timer()
        index += 1
        await show_question()

    def progress_bar():
        pct = round(index / limit * 100) if limit else 0
        with ui.element('div').classes('w-full').style(
            f'height: 6px; background-color: {cps.COLOR_NEUTRAL_BG}; '
            'border-radius: 4px; margin-top: 8px; margin-bottom: 10px;'
        ):
            ui.element('div').style(
                f'width: {pct}%; height: 100%; background-color: {cps.COLOR_ACCENT}; border-radius: 4px;'
            )

    def match_header(current_question):
        with ui.row().classes('w-full items-center justify-between flex-wrap').style('gap: 12px;'):
            with ui.column().style('gap: 4px;'):
                if task_mode and task_title:
                    ui.label(task_title).style(cps.body_style(14, 500, cps.COLOR_BLUE))
                with ui.row().classes('items-center').style('gap: 8px;'):
                    ui.element('i').classes('fa-solid fa-clock').style(
                        f'font-size: 16px; color: {cps.COLOR_BLUE};'
                    )
                    ui.label(f'Pergunta {index + 1} de {limit}').style(
                        cps.body_style(16, 500, cps.COLOR_BLUE)
                    )
            with ui.row().classes('items-center flex-wrap').style('gap: 16px;'):
                if use_adaptive:
                    difficulty_badge()
                # botao para reportar erro na questao atual
                report_icon_button(
                    current_question,
                    icon_style=_ESTILO_ICONE_AJUDA + f' border: 2px solid {cps.COLOR_ACCENT};',
                    match_id=match_id,
                )
                with ui.row().classes('items-center').style('gap: 8px;'):
                    time_icon = 'fa-hourglass-half' if not task_mode else 'fa-stopwatch'
                    ui.element('i').classes(f'fa-solid {time_icon}').style(
                        f'font-size: 16px; color: {cps.COLOR_BLUE};'
                    )
                    time_text = format_time(remaining_total_time())
                    time_label = ui.label(time_text).style(
                        cps.body_style(16, 500, cps.COLOR_BLUE)
                    )
                with ui.row().classes('items-center').style('gap: 8px;'):
                    ui.element('i').classes('fa-solid fa-medal').style(
                        f'font-size: 16px; color: {cps.COLOR_BLUE};'
                    )
                    label_points = ui.label(str(points)).style(
                        cps.body_style(16, 500, cps.COLOR_BLUE)
                    )
        progress_bar()
        return time_label, label_points

    def start_timer(time_label, on_expire):
        nonlocal current_timer, global_timer_started
        stop_timer()

        if task_mode:
            if global_timer_started:
                time_label.set_text(format_time(remaining_total_time()))
                return
            global_timer_started = True
            time_label.set_text(format_time(remaining_total_time()))

            def tick_total():
                restantes = remaining_total_time()
                time_label.set_text(format_time(restantes))
                if restantes <= 0:
                    stop_timer()
                    on_expire()

            current_timer = ui.timer(1.0, tick_total)
            return

        seconds_left = {'remaining': TIME_PER_QUESTION}
        time_label.set_text(format_time(seconds_left['remaining']))

        def tick():
            seconds_left['remaining'] -= 1
            time_label.set_text(format_time(seconds_left['remaining']))
            if seconds_left['remaining'] <= 0:
                stop_timer()
                on_expire()

        current_timer = ui.timer(1.0, tick)

    def show_multiple_choice(current_question):
        shuffled_options = list(current_question['opcoes'])
        random.shuffle(shuffled_options)
        question_state = {
            'hint_visible': False,
            'scissors_used': False,
            'time_expired': False,
            'locked': False,
            'answered': False,
            'is_correct': False,
            'options': shuffled_options,
            'chosen_answer': None,
        }

        @ui.refreshable
        def time_warning():
            if question_state['time_expired']:
                ui.label('Tempo esgotado! Resposta correta destacada.').classes('w-full text-center').style(
                    cps.body_style(16, 500, cps.COLOR_RED)
                )

        @ui.refreshable
        def next_button():
            if question_state['locked']:
                ui.button(
                    'Próxima questão',
                    on_click=lambda: advance(question_state['is_correct']),
                ).style(
                    _ESTILO_BOTAO_DESTAQUE.replace('margin-top: 16px;', 'margin-top: 4px;').replace(
                        'min-height: 48px;', 'min-height: 40px;'
                    )
                )

        @ui.refreshable
        def result_feedback():
            if not question_state['answered']:
                return
            if question_state['is_correct']:
                score_box(points)
            elif not question_state['is_correct']:
                explanation_box(current_question['explicacao'])

        def finish_question(is_correct):
            nonlocal points
            question_state['locked'] = True
            question_state['answered'] = True
            question_state['is_correct'] = is_correct
            if is_correct:
                points += 1
                label_points.set_text(str(points))
            apply_adaptive_result(is_correct)
            stop_timer()
            options_ui.refresh()
            result_feedback.refresh()
            next_button.refresh()
            middle_area.refresh()
            statement_block.refresh()

        def time_expired():
            if task_mode:
                asyncio.create_task(end_by_total_time())
                return
            question_state['time_expired'] = True
            question_state['is_correct'] = False
            time_warning.refresh()
            finish_question(False)

        def show_hint():
            if question_state['hint_visible'] or question_state['locked']:
                return
            question_state['hint_visible'] = True
            statement_block.refresh()

        def use_scissors():
            if question_state['scissors_used'] or question_state['locked']:
                return
            question_state['scissors_used'] = True
            
            original_options = current_question['opcoes']
            wrong_options = []
            for o in question_state['options']:
                try:
                    idx = original_options.index(o)
                    letra = ['A', 'B', 'C', 'D', 'E'][idx]
                except Exception:
                    idx = -1
                    letra = ''
                is_correct = (
                    o == current_question['correta'] 
                    or letra == current_question['correta']
                    or str(idx + 1) == str(current_question['correta'])
                )
                if not is_correct:
                    wrong_options.append(o)
                    
            to_remove = random.sample(wrong_options, min(2, len(wrong_options)))
            question_state['options'] = [o for o in question_state['options'] if o not in to_remove]
            options_ui.refresh()
            statement_block.refresh()

        @ui.refreshable
        def statement_block():
            gap = '4px' if question_state['locked'] else '8px'
            nivel_titulo = 4 if question_state['locked'] else 2
            extra_titulo = (
                'display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;'
                if question_state['locked']
                else ''
            )
            with ui.column().classes('w-full shrink-0').style(f'gap: {gap};'):
                with ui.row().classes('w-full items-start').style('gap: 12px;'):
                    with ui.column().classes('flex-grow min-w-0').style('gap: 8px;'):
                        ui.label(current_question['pergunta']).style(
                            cps.title_style(nivel_titulo, extra=extra_titulo)
                        )
                        if current_question.get('imagem_enunciado'):
                            cps.render_question_image_block(
                                current_question['imagem_enunciado'],
                                current_question.get('descricao_imagem_enunciado') or '',
                                current_question.get('direitos_imagem_enunciado') or '',
                                'width: 100%; max-height: 120px; object-fit: contain; border-radius: 6px;',
                            )
                    if not question_state['locked']:
                        altura_painel = _ALTURA_ICONES_AJUDA + (
                            8 + _ALTURA_SLOT_DICA if question_state['hint_visible'] else 0
                        )
                        with ui.column().classes('shrink-0').style(
                            f'width: {_LARGURA_PAINEL_AJUDA}px; '
                            f'min-height: {altura_painel}px; gap: 8px; box-sizing: border-box;'
                        ):
                            with ui.row().classes('w-full items-center justify-end shrink-0').style(
                                f'height: {_ALTURA_ICONES_AJUDA}px; gap: 8px;'
                            ):
                                with ui.button(on_click=use_scissors).props('flat round').style(
                                    f'{_ESTILO_ICONE_AJUDA} border: 2px solid {cps.COLOR_ACCENT}; '
                                    f'opacity: {"0.4" if question_state["scissors_used"] else "1"};'
                                ):
                                    ui.element('i').classes('fa-solid fa-scissors').style(
                                        f'font-size: 16px; color: {cps.COLOR_BLUE};'
                                    )
                                with ui.button(on_click=show_hint).props('flat round').style(
                                    f'{_ESTILO_ICONE_AJUDA} border: 2px solid {cps.COLOR_ACCENT}; '
                                    f'opacity: {"0.4" if question_state["hint_visible"] else "1"};'
                                ):
                                    ui.element('i').classes('fa-solid fa-lightbulb').style(
                                        f'font-size: 16px; color: {cps.COLOR_BLUE};'
                                    )
                            if question_state['hint_visible']:
                                with ui.column().classes('w-full shrink-0').style(
                                    f'height: {_ALTURA_SLOT_DICA}px; box-sizing: border-box; overflow: hidden; '
                                    f'padding: 8px 10px; border-radius: 8px; '
                                    f'border: 2px solid {cps.COLOR_BLUE}; '
                                    f'background-color: {cps.COLOR_NEUTRAL_BG};'
                                ):
                                    with ui.row().classes('items-center shrink-0').style('gap: 6px;'):
                                        ui.element('i').classes('fa-solid fa-lightbulb').style(
                                            f'font-size: 13px; color: {cps.COLOR_BLUE};'
                                        )
                                        ui.label('Dica').style(
                                            cps.body_style(13, 500, cps.COLOR_BLUE)
                                        )
                                    ui.label(current_question['dica']).style(
                                        cps.body_style(
                                            13,
                                            400,
                                            extra=(
                                                'display: -webkit-box; -webkit-line-clamp: 2; '
                                                '-webkit-box-orient: vertical; overflow: hidden;'
                                            ),
                                        )
                                    )
                time_warning()

        @ui.refreshable
        def options_ui():
            options_to_show = question_state['options']
            imagens_opcoes = current_question.get('imagens_opcoes') or []
            descricoes_opcoes = current_question.get('descricoes_imagens_opcoes') or []
            direitos_opcoes = current_question.get('direitos_imagens_opcoes') or []
            original_options = current_question['opcoes']

            def option_image(option):
                try:
                    index = original_options.index(option)
                except ValueError:
                    return ''
                return imagens_opcoes[index] if index < len(imagens_opcoes) else ''

            def option_image_description(option):
                try:
                    index = original_options.index(option)
                except ValueError:
                    return ''
                return descricoes_opcoes[index] if index < len(descricoes_opcoes) else ''

            def option_image_copyright(option):
                try:
                    index = original_options.index(option)
                except ValueError:
                    return ''
                return direitos_opcoes[index] if index < len(direitos_opcoes) else ''

            def option_button(
                texto,
                imagem,
                on_click,
                estilo,
                disabled=False,
                image_description='',
                image_copyright='',
            ):
                with ui.button(
                    on_click=on_click if not disabled else lambda: None,
                ).props('disable flat no-caps' if disabled else 'flat no-caps').style(estilo).classes('w-full'):
                    with ui.column().classes('w-full items-start').style('gap: 6px;'):
                        if imagem:
                            cps.render_question_image_block(
                                imagem,
                                image_description,
                                image_copyright,
                                'width: 100%; max-height: 72px; object-fit: contain; border-radius: 4px;',
                            )
                        ui.label(texto).style('white-space: normal; width: 100%; text-align: left;')

            def show_blocked_option(option, style, label=None, label_color=cps.COLOR_BLUE):
                if label:
                    estilo_flex = style.replace('width: 100%;', 'flex: 1; min-width: 0;')
                    with ui.row().classes('w-full items-center').style('gap: 12px;'):
                        with ui.element('div').classes('flex-grow min-w-0'):
                            option_button(
                                option,
                                option_image(option),
                                lambda: None,
                                estilo_flex,
                                disabled=True,
                                image_description=option_image_description(option),
                                image_copyright=option_image_copyright(option),
                            )
                        ui.label(label).classes('shrink-0').style(
                            cps.body_style(16, 500, label_color)
                        )
                else:
                    option_button(
                        option,
                        option_image(option),
                        lambda: None,
                        style,
                        disabled=True,
                        image_description=option_image_description(option),
                        image_copyright=option_image_copyright(option),
                    )

            if question_state['locked']:
                with ui.column().classes('w-full shrink-0'):
                    for option in options_to_show:
                        try:
                            idx = original_options.index(option)
                            letra = ['A', 'B', 'C', 'D', 'E'][idx]
                        except Exception:
                            idx = -1
                            letra = ''
                            
                        is_this_correct = (
                            option == current_question['correta'] 
                            or letra == current_question['correta']
                            or str(idx + 1) == str(current_question['correta'])
                        )
                        
                        if is_this_correct:
                            show_blocked_option(option, _ESTILO_BOTAO_CORRETO, 'Correta', cps.COLOR_BLUE)
                        elif option == question_state['chosen_answer']:
                            show_blocked_option(option, _ESTILO_BOTAO_OPCAO_ERRADA, 'Errada', cps.COLOR_RED)
                        else:
                            show_blocked_option(option, _ESTILO_BOTAO_OPCAO_INATIVA)
                return

            for option in options_to_show:
                def check_answer(option=option):
                    if question_state['locked']:
                        return
                    question_state['chosen_answer'] = option
                    try:
                        idx = original_options.index(option)
                        letra = ['A', 'B', 'C', 'D', 'E'][idx]
                    except Exception:
                        idx = -1
                        letra = ''
                    is_correct = (
                        option == current_question['correta'] 
                        or letra == current_question['correta']
                        or str(idx + 1) == str(current_question['correta'])
                    )
                    finish_question(is_correct)

                option_button(
                    option,
                    option_image(option),
                    check_answer,
                    _ESTILO_BOTAO_OPCAO,
                    image_description=option_image_description(option),
                    image_copyright=option_image_copyright(option),
                )

        @ui.refreshable
        def middle_area():
            if question_state['locked']:
                with ui.column().classes('w-full').style(
                    'flex: 1; min-height: 0; display: flex; flex-direction: column; '
                    'gap: 8px; overflow: hidden;'
                ):
                    options_ui()
                    result_feedback()
            else:
                with ui.column().classes('w-full').style(
                    'flex: 1; min-height: 0; overflow-y: auto;'
                ):
                    options_ui()

        with ui.column().classes('w-full').style(
            'flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 8px;'
        ):
            time_label, label_points = match_header(current_question)
            start_timer(time_label, time_expired)

            statement_block()

            middle_area()

            with ui.column().classes('w-full shrink-0'):
                next_button()

    def show_association(current_question):
        question_state = {
            'time_expired': False,
            'locked': False,
            'answered': False,
            'is_correct': False,
            'selected_term': None,
            'pair_matches': {},
        }

        @ui.refreshable
        def time_warning():
            if question_state['time_expired']:
                ui.label('Tempo esgotado! Resposta correta destacada.').classes('w-full text-center').style(
                    cps.body_style(16, 500, cps.COLOR_RED, extra='margin-top: 12px;')
                )

        @ui.refreshable
        def next_button():
            if question_state['locked']:
                ui.button(
                    'Próxima questão',
                    on_click=lambda: advance(question_state['is_correct']),
                ).style(_ESTILO_BOTAO_DESTAQUE)

        def finish_question(is_correct):
            nonlocal points
            question_state['locked'] = True
            question_state['answered'] = True
            question_state['is_correct'] = is_correct
            if is_correct:
                points += 1
                label_points.set_text(str(points))
            apply_adaptive_result(is_correct)
            stop_timer()
            pairs_ui.refresh()
            association_feedback.refresh()
            association_actions.refresh()
            association_middle_area.refresh()
            association_top_block.refresh()

        @ui.refreshable
        def association_feedback():
            if not question_state['answered']:
                return
            if question_state['is_correct']:
                score_box(points)
            elif not question_state['is_correct']:
                explanation_box(current_question['explicacao'])

        def time_expired():
            if task_mode:
                asyncio.create_task(end_by_total_time())
                return
            question_state['time_expired'] = True
            question_state['is_correct'] = False
            time_warning.refresh()
            finish_question(False)

        terms = random.sample([par['termo'] for par in current_question['pares']], len(current_question['pares']))
        definitions = random.sample(
            [par['definicao'] for par in current_question['pares']],
            len(current_question['pares']),
        )
        correct_pairs = {par['termo']: par['definicao'] for par in current_question['pares']}
        imagem_termo_por_texto = {
            par['termo']: par.get('imagem_termo') or '' for par in current_question['pares']
        }
        imagem_def_por_texto = {
            par['definicao']: par.get('imagem_definicao') or '' for par in current_question['pares']
        }
        descricao_termo_por_texto = {
            par['termo']: par.get('descricao_imagem_termo') or '' for par in current_question['pares']
        }
        descricao_def_por_texto = {
            par['definicao']: par.get('descricao_imagem_definicao') or ''
            for par in current_question['pares']
        }
        direitos_termo_por_texto = {
            par['termo']: par.get('direitos_imagem_termo') or '' for par in current_question['pares']
        }
        direitos_def_por_texto = {
            par['definicao']: par.get('direitos_imagem_definicao') or ''
            for par in current_question['pares']
        }

        def association_button(
            texto,
            imagem,
            on_click,
            estilo,
            disabled=False,
            image_description='',
            image_copyright='',
        ):
            with ui.button(
                on_click=on_click if not disabled else lambda: None,
            ).props('disable flat no-caps' if disabled else 'flat no-caps').style(estilo).classes('w-full'):
                with ui.column().classes('w-full items-start').style('gap: 6px;'):
                    if imagem:
                        cps.render_question_image_block(
                            imagem,
                            image_description,
                            image_copyright,
                            'width: 100%; max-height: 72px; object-fit: contain; border-radius: 4px;',
                        )
                    ui.label(texto).style('white-space: normal; width: 100%; text-align: left;')

        def item_style(selected, matched, correct=None, wrong=False):
            base = (
                f'width: 100%; text-align: left; padding: 12px 16px; border-radius: 8px; '
                f'min-height: 48px; {cps.body_style(16, 500)} text-transform: none;'
            )
            if question_state['locked']:
                if correct:
                    return (
                        f'{base} background-color: {cps.COLOR_BLUE} !important; '
                        f'color: {cps.COLOR_WHITE} !important; '
                        f'border: 2px solid {cps.COLOR_BLUE} !important;'
                    )
                if wrong:
                    return (
                        f'{base} background-color: {cps.COLOR_WHITE} !important; '
                        f'color: {cps.COLOR_RED} !important; '
                        f'border: 2px solid {cps.COLOR_RED} !important;'
                    )
                return (
                    f'{base} background-color: {cps.COLOR_WHITE} !important; '
                    f'color: {cps.COLOR_BLUE} !important; '
                    f'border: 2px solid {cps.COLOR_BLUE} !important;'
                )
            if selected:
                return (
                    f'{base} background-color: {cps.COLOR_BLUE} !important; '
                    f'color: {cps.COLOR_WHITE} !important; '
                    f'border: 2px solid {cps.COLOR_BLUE} !important;'
                )
            if matched:
                return (
                    f'{base} background-color: {cps.COLOR_BLUE} !important; '
                    f'color: {cps.COLOR_WHITE} !important; '
                    f'border: 2px solid {cps.COLOR_BLUE} !important;'
                )
            return (
                f'{base} background-color: {cps.COLOR_WHITE} !important; '
                f'color: {cps.COLOR_BLUE} !important; '
                f'border: 2px solid {cps.COLOR_BLUE} !important;'
            )

        def show_blocked_item(
            text,
            image,
            style,
            label=None,
            label_color=cps.COLOR_BLUE,
            image_description='',
            image_copyright='',
        ):
            if label:
                style_flex = style.replace('width: 100%;', 'flex: 1; min-width: 0;')
                with ui.row().classes('w-full items-center').style('gap: 8px;'):
                    with ui.element('div').classes('flex-grow').style(style_flex):
                        association_button(
                            text,
                            image,
                            lambda: None,
                            style_flex,
                            disabled=True,
                            image_description=image_description,
                            image_copyright=image_copyright,
                        )
                    ui.label(label).classes('shrink-0').style(cps.body_style(14, 500, label_color))
            else:
                association_button(
                    text,
                    image,
                    lambda: None,
                    style,
                    disabled=True,
                    image_description=image_description,
                    image_copyright=image_copyright,
                )

        def select_term(termo):
            if question_state['locked']:
                return
            if question_state['selected_term'] == termo:
                question_state['selected_term'] = None
            else:
                question_state['selected_term'] = termo
            pairs_ui.refresh()

        def match_definition(definicao):
            if question_state['locked']:
                return
            termo = question_state['selected_term']
            if not termo:
                ui.notify('Selecione um termo à esquerda primeiro', color='warning')
                return
            for outro_termo, outra_def in list(question_state['pair_matches'].items()):
                if outra_def == definicao:
                    del question_state['pair_matches'][outro_termo]
            question_state['pair_matches'][termo] = definicao
            question_state['selected_term'] = None
            pairs_ui.refresh()

        @ui.refreshable
        def pairs_ui():
            pair_matches = question_state['pair_matches']
            selected_term = question_state['selected_term']
            matched_definitions = set(pair_matches.values())

            if not question_state['locked']:
                ui.label(f'{len(pair_matches)}/{len(terms)} associados').classes(
                    'w-full text-center'
                ).style(cps.body_style(16, 400, extra='margin-top: 16px; margin-bottom: 8px;'))

            with ui.row().classes('w-full items-start').style('gap: 16px; margin-top: 8px;'):
                with ui.column().classes('flex-1').style('gap: 12px;'):
                    ui.label('Termos').style(cps.title_style(4, color=cps.COLOR_BLUE))
                    for term in terms:
                        matched = term in pair_matches
                        if question_state['locked']:
                            assoc = pair_matches.get(term)
                            is_correct = assoc == correct_pairs[term]
                            is_wrong = term in pair_matches and not is_correct
                            label = 'Correto' if is_correct else ('Errada' if is_wrong else None)
                            label_color = cps.COLOR_BLUE if is_correct else cps.COLOR_RED
                            show_blocked_item(
                                term,
                                imagem_termo_por_texto.get(term, ''),
                                item_style(False, False, is_correct, is_wrong),
                                label,
                                label_color,
                                descricao_termo_por_texto.get(term, ''),
                                direitos_termo_por_texto.get(term, ''),
                            )
                        else:
                            association_button(
                                term,
                                imagem_termo_por_texto.get(term, ''),
                                lambda t=term: select_term(t),
                                item_style(term == selected_term, matched, False),
                                image_description=descricao_termo_por_texto.get(term, ''),
                                image_copyright=direitos_termo_por_texto.get(term, ''),
                            )

                with ui.column().classes('flex-1').style('gap: 12px;'):
                    ui.label('Definições').style(cps.title_style(4, color=cps.COLOR_BLUE))
                    for definition in definitions:
                        matched_def = definition in matched_definitions
                        if question_state['locked']:
                            is_correct = definition in correct_pairs.values()
                            is_wrong = matched_def and not is_correct
                            label = 'Correto' if is_correct else ('Errada' if is_wrong else None)
                            label_color = cps.COLOR_BLUE if is_correct else cps.COLOR_RED
                            show_blocked_item(
                                definition,
                                imagem_def_por_texto.get(definition, ''),
                                item_style(False, False, is_correct, is_wrong),
                                label,
                                label_color,
                                descricao_def_por_texto.get(definition, ''),
                                direitos_def_por_texto.get(definition, ''),
                            )
                        else:
                            association_button(
                                definition,
                                imagem_def_por_texto.get(definition, ''),
                                lambda d=definition: match_definition(d),
                                item_style(False, matched_def, False),
                                image_description=descricao_def_por_texto.get(definition, ''),
                                image_copyright=direitos_def_por_texto.get(definition, ''),
                            )

        @ui.refreshable
        def association_middle_area():
            if question_state['locked']:
                with ui.column().classes('w-full').style(
                    'flex: 1; min-height: 0; display: flex; flex-direction: column; '
                    'gap: 8px; overflow: hidden;'
                ):
                    with ui.column().classes('w-full').style(
                        'flex: 1; min-height: 0; overflow-y: auto;'
                    ):
                        pairs_ui()
                    association_feedback()
            else:
                with ui.column().classes('w-full').style(
                    'flex: 1; min-height: 0; overflow-y: auto;'
                ):
                    pairs_ui()

        @ui.refreshable
        def association_actions():
            if question_state['locked']:
                next_button()
            else:
                ui.button('Confirmar associações', on_click=confirm_association).style(_ESTILO_BOTAO_DESTAQUE)

        def confirm_association():
            if question_state['locked']:
                return
            if len(question_state['pair_matches']) < len(terms):
                ui.notify('Complete todas as associações antes de confirmar', color='warning')
                return

            is_correct = all(
                question_state['pair_matches'].get(par['termo']) == par['definicao']
                for par in current_question['pares']
            )
            finish_question(is_correct)

        @ui.refreshable
        def association_top_block():
            with ui.column().classes('w-full shrink-0').style('gap: 8px;'):
                ui.label(current_question['pergunta']).classes('w-full text-center').style(
                    cps.title_style(2, extra='margin-top: 8px;')
                )
                if not question_state['locked']:
                    ui.label(
                        'Clique em um termo à esquerda e depois na definição correspondente à direita.'
                    ).classes('w-full text-center').style(cps.body_style(16, 300, extra='margin-top: 8px;'))
                time_warning()

        with ui.column().classes('w-full').style(
            'flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 12px;'
        ):
            time_label, label_points = match_header(current_question)
            start_timer(time_label, time_expired)

            association_top_block()

            association_middle_area()

            with ui.column().classes('w-full shrink-0'):
                association_actions()

    async def show_question():
        nonlocal index

        stop_timer()
        container.clear()

        if index >= limit:
            await finish_match()
            with container:
                with ui.element('div').style(_ESTILO_CARTAO):
                    finished_quiz_screen(
                        points,
                        limit,
                        task_mode=task_mode,
                        task_result=final_task_result,
                    )
            return

        current_question = match_questions[index] if not use_adaptive else None
        if use_adaptive:
            picked = pick_question_for_level(
                question_pool,
                used_pool_keys,
                adaptive_state['current_level'],
            )
            if not picked:
                index = limit
                await show_question()
                return
            used_pool_keys.add(picked['pool_key'])
            current_question = picked

        with container:
            with ui.element('div').style(_ESTILO_CARTAO):
                if current_question['tipo'] == 'associacao':
                    show_association(current_question)
                else:
                    show_multiple_choice(current_question)

    await show_question()
