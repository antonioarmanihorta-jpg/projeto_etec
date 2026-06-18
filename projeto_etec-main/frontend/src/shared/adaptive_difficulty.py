import random

from nicegui import ui

from src import cps_style as cps

# niveis em ordem crescente
DIFFICULTY_LEVELS = ['Fácil', 'Médio', 'Difícil']

# quantos acertos ou erros seguidos mudam o nivel
STREAK_THRESHOLD = 2

# cores do badge por nivel
BADGE_COLORS = {
    'Fácil': '#2E7D32',
    'Médio': '#F9A825',
    'Difícil': cps.COLOR_RED,
}


def create_adaptive_state(start_level='Médio'):
    # estado inicial da dificuldade adaptativa
    if start_level not in DIFFICULTY_LEVELS:
        start_level = 'Médio'
    return {
        'current_level': start_level,
        'consecutive_correct': 0,
        'consecutive_wrong': 0,
        'last_result': None,
    }


def register_adaptive_result(state, is_correct):
    # atualiza contadores e sobe/desce o nivel conforme as regras
    last_result = state['last_result']

    if last_result is not None and last_result != is_correct:
        if is_correct:
            state['consecutive_correct'] = 1
            state['consecutive_wrong'] = 0
        else:
            state['consecutive_wrong'] = 1
            state['consecutive_correct'] = 0
    elif is_correct:
        state['consecutive_correct'] += 1
        state['consecutive_wrong'] = 0
    else:
        state['consecutive_wrong'] += 1
        state['consecutive_correct'] = 0

    state['last_result'] = is_correct

    level_index = DIFFICULTY_LEVELS.index(state['current_level'])

    if state['consecutive_correct'] >= STREAK_THRESHOLD:
        if level_index < len(DIFFICULTY_LEVELS) - 1:
            state['current_level'] = DIFFICULTY_LEVELS[level_index + 1]
        state['consecutive_correct'] = 0
        state['consecutive_wrong'] = 0
    elif state['consecutive_wrong'] >= STREAK_THRESHOLD:
        if level_index > 0:
            state['current_level'] = DIFFICULTY_LEVELS[level_index - 1]
        state['consecutive_correct'] = 0
        state['consecutive_wrong'] = 0

    return state['current_level']


def question_matches_level(question, level):
    # verifica se a questao serve para o nivel pedido
    difficulty = question.get('dificuldade') or 'Médio'
    if difficulty == '—':
        return True
    return difficulty == level


def pick_question_for_level(pool, used_keys, target_level):
    # escolhe uma questao nao usada do nivel atual (com fallback se faltar)
    unused = [q for q in pool if q.get('pool_key') not in used_keys]
    if not unused:
        return None

    by_level = [q for q in unused if question_matches_level(q, target_level)]
    if by_level:
        return random.choice(by_level)

    return random.choice(unused)


def difficulty_badge_style(level):
    # estilo visual do badge de dificuldade
    color = BADGE_COLORS.get(level, cps.COLOR_BLUE)
    return (
        f'{cps.body_style(14, 600, cps.COLOR_WHITE)} '
        f'background-color: {color} !important; '
        'padding: 6px 12px; border-radius: 999px; text-transform: none; '
        'letter-spacing: 0; white-space: nowrap;'
    )


def render_difficulty_badge(level):
    # desenha o badge na tela da questao
    ui.label(level).style(difficulty_badge_style(level))
