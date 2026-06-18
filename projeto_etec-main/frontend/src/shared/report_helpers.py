from nicegui import ui

from src import cps_style as cps


def filter_by_topic(items, topic_name, field_name='categoria'):
    # filtra pelo conteudo escolhido
    if topic_name in ('Todas os temas', 'Todos os temas'):
        return items
    return [item for item in items if item.get(field_name) == topic_name]


def filter_students(students, filters, search_text):
    # filtra alunos por turma, nome ou busca
    result = students
    if filters['class_name'] != 'Todas as turmas':
        result = [s for s in result if s['turma'] == filters['class_name']]
    if filters['student'] != 'Todos os alunos':
        result = [s for s in result if s['aluno'] == filters['student']]
    if search_text:
        termo = search_text.lower()
        result = [s for s in result if termo in s['aluno'].lower()]
    return result


def average_hit_rate(questions):
    # media de acerto das questoes em %
    rates = []
    for question in questions:
        hit = question.get('acerto', '—')
        if hit and hit != '—' and hit.endswith('%'):
            rates.append(int(hit.replace('%', '')))
    if not rates:
        return None
    return round(sum(rates) / len(rates))


def recalculate_student_metrics(students):
    # recalcula media, VS media e faixas do grafico com os alunos filtrados
    if not students:
        return 0, [0, 0, 0, 0, 0], []

    with_matches = [s for s in students if s.get('partidas', 0) > 0]
    if with_matches:
        class_average = round(
            sum(s['pontuacao_media'] for s in with_matches) / len(with_matches)
        )
    else:
        class_average = 0

    buckets = [0, 0, 0, 0, 0]
    updated = []
    for student in students:
        row = {**student}
        if row.get('partidas', 0) > 0:
            diff = row['pontuacao_media'] - class_average
            row['vs_media'] = f'{diff:+d}'
            score = row['pontuacao_media']
            if score <= 20:
                buckets[0] += 1
            elif score <= 40:
                buckets[1] += 1
            elif score <= 60:
                buckets[2] += 1
            elif score <= 80:
                buckets[3] += 1
            else:
                buckets[4] += 1
        else:
            row['vs_media'] = '—'
        updated.append(row)

    return class_average, buckets, updated


def count_student_report_filters(filters):
    # conta filtros diferentes do padrao "Todos"
    total = 0
    if filters['class_name'] != 'Todas as turmas':
        total += 1
    if filters['student'] != 'Todos os alunos':
        total += 1
    if filters['topic'] not in ('Todas os temas', 'Todos os temas'):
        total += 1
    if filters['assessment'] != 'Todos os tipos':
        total += 1
    if filters.get('date_from') or filters.get('date_to'):
        total += 1
    return total


def filter_by_teacher(items, teacher_name):
    # se nao escolheu professor, devolve tudo
    if teacher_name == 'Todos os professores':
        return items
    return [item for item in items if item['professor'] == teacher_name]


def teachers_summary(questions, tasks, problem_questions):
    # conta quantas questoes, tarefas e professores aparecem no relatorio
    teacher_names = set()
    for question in questions:
        teacher_names.add(question['professor'])
    for task in tasks:
        teacher_names.add(task['professor'])
    for question in problem_questions:
        teacher_names.add(question['professor'])
    return {
        'total': len(questions),
        'professores': len(teacher_names),
        'tarefas': len(tasks),
        'problemas': len(problem_questions),
    }


def task_delivery_rate(tasks):
    submitted = sum(task['enviados'] for task in tasks)
    total = sum(task['total'] for task in tasks)
    if total == 0:
        return '—', None
    percent = round(submitted / total * 100)
    return f'{percent}% ({submitted}/{total})', percent


def average_task_score(tasks):
    scores = []
    for task in tasks:
        if task.get('desempenho_medio') is not None and task['status'] != 'Rascunho':
            scores.append(task['desempenho_medio'])
    if not scores:
        return None
    return round(sum(scores) / len(scores))


def build_teacher_rows(questions, problem_questions, tasks, teacher_names=None):
    if teacher_names is None:
        teacher_names = sorted(
            task['professor']
            for task in tasks
            if task.get('professor') and task['professor'] != '—'
        )

    rows = []
    if questions:
        hit_rate = average_hit_rate(questions)
        rows.append({
            'professor': 'Banco de questões',
            'questoes': len(questions),
            'Múltipla escolha': sum(1 for q in questions if q['tipo'] == 'Múltipla escolha'),
            'Associação': sum(1 for q in questions if q['tipo'] == 'Associação'),
            'acerto_medio': f'{hit_rate}%' if hit_rate is not None else '—',
            'problemas': len(problem_questions),
            'tarefas': 0,
            'entrega': '—',
            'desempenho': '—',
        })

    for teacher in teacher_names:
        teacher_tasks = [task for task in tasks if task['professor'] == teacher]
        delivery, _ = task_delivery_rate(teacher_tasks)
        score = average_task_score(teacher_tasks)
        rows.append({
            'professor': teacher,
            'questoes': 0,
            'Múltipla escolha': 0,
            'Associação': 0,
            'acerto_medio': '—',
            'problemas': 0,
            'tarefas': len(teacher_tasks),
            'entrega': delivery,
            'desempenho': f'{score}%' if score is not None else '—',
        })

    if len(rows) > 1:
        hit_rate = average_hit_rate(questions)
        delivery, _ = task_delivery_rate(tasks)
        score = average_task_score(tasks)
        rows.append({
            'professor': 'Total',
            'questoes': len(questions),
            'Múltipla escolha': sum(1 for q in questions if q['tipo'] == 'Múltipla escolha'),
            'Associação': sum(1 for q in questions if q['tipo'] == 'Associação'),
            'acerto_medio': f'{hit_rate}%' if hit_rate is not None else '—',
            'problemas': len(problem_questions),
            'tarefas': len(tasks),
            'entrega': delivery,
            'desempenho': f'{score}%' if score is not None else '—',
        })
    return rows


def aggregate_by_field(questions, field_name, values=None):
    # agrupa questoes por um campo (conteudo, dificuldade, etc.)
    if values is None:
        values = sorted({
            question[field_name]
            for question in questions
            if question.get(field_name) and question[field_name] != '—'
        })
    if not values:
        return [], values

    row = {'professor': 'Banco de questões', 'total': len(questions)}
    for value in values:
        count = 0
        for question in questions:
            if question.get(field_name) == value:
                count += 1
        row[value] = count
    return [row], values


def field_columns(values):
    # cria colunas dinamicas para a tabela (ex.: cada conteudo vira uma coluna)
    columns = []
    for value in values:
        columns.append({
            'name': value.replace(' ', '_').lower(),
            'label': value,
            'field': value,
            'align': 'center',
        })
    return columns


def count_coordinator_report_filters(filters):
    # conta filtros diferentes do padrao "Todos" (relatorio do coordenador)
    total = 0
    if filters['teacher'] != 'Todos os professores':
        total += 1
    if filters['class_name'] != 'Todas as turmas':
        total += 1
    if filters['student'] != 'Todos os alunos':
        total += 1
    if filters['topic'] not in ('Todas os temas', 'Todos os temas'):
        total += 1
    if filters['assessment'] != 'Todos os tipos':
        total += 1
    if filters.get('date_from') or filters.get('date_to'):
        total += 1
    return total


def topic_chart_options(topics):
    # opcoes do grafico de barras por conteudo
    return {
        'chart': {'type': 'bar'},
        'title': {'text': ''},
        'xAxis': {'categories': topics, 'labels': {'style': {'fontSize': '12px'}}},
        'yAxis': {'title': {'text': 'Taxa de acerto (%)'}, 'max': 100},
        'series': [{'name': 'Acerto', 'data': []}],
        'colors': [cps.COLOR_BLUE],
        'legend': {'enabled': False},
    }
