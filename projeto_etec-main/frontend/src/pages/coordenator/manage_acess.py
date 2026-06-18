import inspect

from nicegui import ui

from src import api_client
from src import cps_style as cps
from src.shared import page_layout as layout
from src.shared.panel_styles import inject_manage_panel_css
from src.shared.constants import ITEMS_PER_PAGE
from src.shared.errors import show_error
from src.shared import pagination as pag
from src.shared.panel_controls import (
    apply_tab_button_style,
    create_new_button,
    create_tab_button,
)
from src.shared.table_slots import SLOT_ACTIONS, SLOT_STATUS
from src.shared.table_utils import bind_table_event

# opcoes de abas no topo
TAB_OPTIONS = ['Alunos', 'Professores', 'Turmas']
TAB_ICONS = {
    'Alunos': 'fa-user-graduate',
    'Professores': 'fa-chalkboard-user',
    'Turmas': 'fa-user-group',
}

# tamanhos e espacamentos da pagina
section_gap = cps.SECTION_GAP
page_width = cps.PAGE_WIDTH

# mensagens da tabela vazia
EMPTY_TABLE_MESSAGES = {
    'students': 'Nenhum aluno cadastrado.',
    'teachers': 'Nenhum professor cadastrado.',
    'classes': 'Nenhuma turma cadastrada.',
}
EMPTY_SEARCH_MESSAGE = 'Nenhum resultado encontrado para a pesquisa.'

# dominios de email por perfil
STUDENT_DOMAIN = '@aluno.cps.sp.gov.br'
STAFF_DOMAIN = '@cps.sp.gov.br'


def domain_without_at(domain):
    return domain.lstrip('@')


def extract_email_user(email, domain):
    if not email.endswith(domain):
        return ''
    return email[:-len(domain)].rstrip('@')


def is_invalid_email_user(user, domain):
    if not user or not user.strip():
        return True
    user = user.strip().lower()
    clean_domain = domain_without_at(domain)
    if user in (clean_domain, domain, f'@{clean_domain}'):
        return True
    if user.replace('@', '') == clean_domain:
        return True
    return False


def build_email(value, domain):
    value = value.strip().lower()
    if not value:
        return ''
    clean_domain = domain_without_at(domain)
    if value in (domain, clean_domain, f'@{clean_domain}'):
        return domain
    if value.endswith(domain):
        return value
    if value.endswith('@'):
        local_part = value.rstrip('@')
        if not local_part or is_invalid_email_user(local_part, domain):
            return domain
        return f'{local_part}{domain}'
    if '@' not in value:
        if is_invalid_email_user(value, domain):
            return domain
        return f'{value}{domain}'
    return value


def get_email_local_part(email, domain):
    email = email.strip().lower()
    if email.endswith(domain):
        return extract_email_user(email, domain)
    if '@' in email:
        return email.split('@', 1)[0]
    return email


def validate_email_input(value, domain):
    clean_value = (value or '').strip().lower()
    if not clean_value or clean_value == '@':
        return 'Preencha todos os campos'
    clean_domain = domain_without_at(domain)
    if clean_value in (domain, clean_domain, f'@{clean_domain}'):
        return 'Preencha todos os campos'
    email = build_email(clean_value, domain)
    if not email.endswith(domain):
        return f'O e-mail deve terminar com {domain}.'
    user = extract_email_user(email, domain)
    if is_invalid_email_user(user, domain):
        return 'Preencha todos os campos'
    return None



def get_row_id(row):
    return int(row['id'])


def create_email_field(label, domain):
    # campo de email com dominio fixo ao lado
    with ui.row().classes('w-full items-end no-wrap').style(f'gap: {section_gap}px;'):
        input_field = ui.input(label).props('outlined dense placeholder="usuario"').classes(
            'flex-grow manage-acess-campo'
        )
        ui.label(domain).style(
            cps.body_style(16, 500, cps.COLOR_BLUE, extra='white-space: nowrap; padding-bottom: 10px;')
        )
    return input_field


CARD_STYLE = (
    f'background: {cps.COLOR_WHITE}; '
    'border-radius: clamp(10px, 1.2vh, 14px); '
    'padding: clamp(16px, 2vh, 24px); '
    'width: 100%; '
    'box-sizing: border-box; '
    'box-shadow: 0 6px 24px rgba(0, 92, 109, 0.12); '
    'border: 1px solid rgba(0, 92, 109, 0.10);'
)


def rows_with_status(rows, labels=('Ativo', 'Inativo'), editing_id=None):
    active_label, inactive_label = labels
    return [
        {
            **row,
            'status': active_label if row['ativo'] else inactive_label,
            'destaque': editing_id is not None and row['id'] == editing_id,
        }
        for row in rows
    ]


def create_table_panel(
    title,
    button_text,
    columns,
    on_toggle_status,
    on_edit,
    on_delete,
    on_create,
    empty_type,
    extra_class='',
):
    table_classes = 'w-full manage-acess-table'
    if extra_class:
        table_classes = f'{table_classes} {extra_class}'

    # card branco da tabela
    with ui.element('div').classes('w-full manage-acess-card-tabela').style(CARD_STYLE):
        with ui.element('div').classes('manage-acess-card-topo w-full'):
            with ui.row().classes('w-full items-center justify-between flex-wrap').style(
                f'gap: {section_gap}px;'
            ):
                ui.label(title).style(
                    cps.title_style(3, extra='font-size: clamp(16px, 2vh, 20px); line-height: 1.3;')
                )
                create_new_button(button_text, on_create)

        with ui.element('div').classes('manage-acess-card-corpo w-full'):
            table = ui.table(
                columns=columns,
                rows=[],
                row_key='id',
            ).classes(table_classes).props(
                ':row-class="(row) => row.destaque ? \'linha-editando\' : \'\'" '
                f'no-data-label="{EMPTY_TABLE_MESSAGES[empty_type]}"'
            )
            table.add_slot('body-cell-status', SLOT_STATUS)
            table.add_slot('body-cell-acoes', SLOT_ACTIONS)
            bind_table_event(table, 'alternar_status', on_toggle_status)
            bind_table_event(table, 'editar', on_edit)
            bind_table_event(table, 'excluir', on_delete)

        pagination_row = ui.row().classes(
            'w-full items-center justify-center manage-acess-paginacao shrink-0'
        )
        return table, pagination_row


def filter_rows(rows, search):
    if not search:
        return rows
    term = search.lower()
    return [
        row for row in rows
        if any(
            term in str(value).lower()
            for key, value in row.items()
            if key not in ('id', 'ativo')
        )
    ]




def get_empty_table_message(search, empty_type):
    if search:
        return EMPTY_SEARCH_MESSAGE
    return EMPTY_TABLE_MESSAGES[empty_type]


def get_register_message(item_type, name, action):
    formatted_name = f'"{name}"'
    messages = {
        'student': {
            'created': f'Aluno {formatted_name} cadastrado',
            'updated': f'Aluno {formatted_name} atualizado',
            'removed': f'Aluno {formatted_name} removido',
        },
        'teacher': {
            'created': f'Professor {formatted_name} cadastrado',
            'updated': f'Professor {formatted_name} atualizado',
            'removed': f'Professor {formatted_name} removido',
        },
        'class': {
            'created': f'Turma {formatted_name} criada',
            'updated': f'Turma {formatted_name} atualizada',
            'removed': f'Turma {formatted_name} removida',
        },
    }
    return messages[item_type][action]


def get_toggle_status_message(item_type, row):
    formatted_name = f'"{row["nome"]}"'
    if item_type == 'class':
        if row.get('ativo', True):
            return f'Turma {formatted_name} inativada'
        return f'Turma {formatted_name} ativada'
    if item_type == 'teacher':
        if row.get('ativo', True):
            return f'Professor {formatted_name} inativado'
        return f'Professor {formatted_name} ativado'
    if row.get('ativo', True):
        return f'Aluno {formatted_name} inativado'
    return f'Aluno {formatted_name} ativado'


def set_empty_message(table, search, empty_type):
    table.props(f'no-data-label="{get_empty_table_message(search, empty_type)}"')


def normalize_error_message(error):
    text = str(error).strip()
    if 'professor vinculado' in text.lower():
        return 'Professor vinculado a turmas.'
    return text



@ui.page('/manage_acess')
async def manage_access_page():
    session_token = await api_client.carregar_token_sessao()
    if not session_token and not api_client.esta_logado():
        ui.navigate.to('/login')
        return

    # estado da pagina
    state = {
        'tab': 'Alunos',
        'search': '',
        'students': [],
        'teachers': [],
        'classes': [],
        'editing_id': None,
        'page': {'students': 1, 'teachers': 1, 'classes': 1},
    }
    tab_buttons = {}
    tab_type_map = {'Alunos': 'students', 'Professores': 'teachers', 'Turmas': 'classes'}
    search_placeholders = {
        'Alunos': 'Pesquisar aluno...',
        'Professores': 'Pesquisar professor...',
        'Turmas': 'Pesquisar turma...',
    }

    def get_page_token():
        return session_token or api_client.obter_token()

    def clear_editing():
        state['editing_id'] = None
        update_tables()

    def mark_editing(row_id):
        state['editing_id'] = row_id
        update_tables()

    def select_tab(tab):
        state['tab'] = tab
        state['search'] = ''
        search_input.set_value('')
        search_input.props(f'placeholder="{search_placeholders[tab]}"')
        for option, button in tab_buttons.items():
            apply_tab_button_style(button, option == state['tab'])
        students_panel.set_visibility(tab == 'Alunos')
        teachers_panel.set_visibility(tab == 'Professores')
        classes_panel.set_visibility(tab == 'Turmas')
        update_tables()

    def go_to_page(item_type, page_number):
        state['page'][item_type] = page_number
        update_tables()

    def update_pagination(pagination_area, item_type, total_items):
        pagination_area.clear()
        total_pages = pag.get_total_pages(total_items)
        current_page = min(state['page'][item_type], total_pages)
        state['page'][item_type] = current_page
        if total_pages <= 1:
            return
        with pagination_area:
            for number in range(1, total_pages + 1):
                selected = number == current_page
                button = ui.button(
                    str(number),
                    on_click=lambda n=number: go_to_page(item_type, n),
                ).props('flat no-caps unelevated').classes(
                    'btn-pagina btn-pagina-ativa' if selected else 'btn-pagina'
                )
                button.style(pag.page_button_style(selected))

    def update_tables():
        search = state['search']
        editing_id = state['editing_id']
        student_rows = filter_rows(state['students'], search)
        teacher_rows = filter_rows(state['teachers'], search)
        class_rows = filter_rows(state['classes'], search)

        students_table.rows = rows_with_status(
            pag.paginate_rows(student_rows, state['page']['students']),
            ('Ativo', 'Inativo'),
            editing_id if state['tab'] == 'Alunos' else None,
        )
        teachers_table.rows = rows_with_status(
            pag.paginate_rows(teacher_rows, state['page']['teachers']),
            ('Ativo', 'Inativo'),
            editing_id if state['tab'] == 'Professores' else None,
        )
        classes_table.rows = rows_with_status(
            pag.paginate_rows(class_rows, state['page']['classes']),
            ('Ativa', 'Inativa'),
            editing_id if state['tab'] == 'Turmas' else None,
        )

        set_empty_message(students_table, search, 'students')
        set_empty_message(teachers_table, search, 'teachers')
        set_empty_message(classes_table, search, 'classes')

        update_pagination(students_pagination, 'students', len(student_rows))
        update_pagination(teachers_pagination, 'teachers', len(teacher_rows))
        update_pagination(classes_pagination, 'classes', len(class_rows))

    async def load_data():
        try:
            token = get_page_token()
            if not token:
                raise Exception('Faça login novamente')
            state['students'] = await api_client.listar_alunos_async(token)
            state['teachers'] = await api_client.listar_professores_async(token)
            state['classes'] = await api_client.listar_turmas_async(token)
            update_tables()
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    def on_search(event):
        state['search'] = event.value
        state['page'][tab_type_map[state['tab']]] = 1
        update_tables()

    async def toggle_student_status(row):
        try:
            message = get_toggle_status_message('student', row)
            await api_client.alternar_status_usuario_async(get_row_id(row), get_page_token())
            await load_data()
            ui.notify(message, color='positive')
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    async def toggle_teacher_status(row):
        try:
            message = get_toggle_status_message('teacher', row)
            await api_client.alternar_status_usuario_async(get_row_id(row), get_page_token())
            await load_data()
            ui.notify(message, color='positive')
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    async def toggle_class_status(row):
        try:
            message = get_toggle_status_message('class', row)
            await api_client.alternar_status_turma_async(get_row_id(row), get_page_token())
            await load_data()
            ui.notify(message, color='positive')
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    def edit_student(row):
        open_student_dialog(row)

    async def delete_student(row):
        try:
            await api_client.excluir_usuario_async(get_row_id(row), get_page_token())
            await load_data()
            ui.notify(get_register_message('student', row['nome'], 'removed'), color='positive')
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    def edit_teacher(row):
        open_teacher_dialog(row)

    async def delete_teacher(row):
        try:
            await api_client.excluir_usuario_async(get_row_id(row), get_page_token())
            await load_data()
            ui.notify(get_register_message('teacher', row['nome'], 'removed'), color='positive')
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    def edit_class(row):
        open_class_dialog(row)

    async def delete_class(row):
        try:
            await api_client.excluir_turma_async(get_row_id(row), get_page_token())
            await load_data()
            ui.notify(get_register_message('class', row['nome'], 'removed'), color='positive')
        except Exception as error:
            show_error(error, normalize=normalize_error_message)

    # dialog de aluno
    with ui.dialog() as student_dialog, ui.card().classes('w-full dialog-aluno-card').style(
        f'{CARD_STYLE} max-width: 480px; gap: {section_gap}px;'
    ) as student_dialog_card:
        student_dialog_title = ui.label('Novo aluno').style(cps.title_style(3))
        student_name_input = ui.input('Nome').props('outlined dense').classes('w-full manage-acess-campo')
        student_email_input = create_email_field('E-mail', STUDENT_DOMAIN)
        student_password_input = ui.input('Senha').props(
            'outlined dense type=password'
        ).classes('w-full manage-acess-campo')
        student_class_select = ui.select([], label='Turma').props('outlined dense').classes(
            'w-full manage-acess-campo'
        )
        student_dialog_state = {'editing_id': None}

        async def save_student():
            name = student_name_input.value.strip()
            email_error = validate_email_input(student_email_input.value, STUDENT_DOMAIN)
            if email_error:
                ui.notify(email_error, color='warning')
                return

            email = build_email(student_email_input.value, STUDENT_DOMAIN)
            class_id = student_class_select.value
            password = student_password_input.value.strip()
            if not name or not email or not class_id or not password:
                ui.notify('Preencha todos os campos', color='warning')
                return

            try:
                token = get_page_token()
                data = {
                    'nome': name,
                    'email': email,
                    'turma_id': int(class_id),
                    'senha': password,
                }
                if student_dialog_state['editing_id']:
                    await api_client.atualizar_aluno_async(
                        student_dialog_state['editing_id'],
                        data,
                        token,
                    )
                    ui.notify(get_register_message('student', name, 'updated'), color='positive')
                else:
                    await api_client.criar_aluno_async(data, token)
                    ui.notify(get_register_message('student', name, 'created'), color='positive')
                student_dialog.close()
                clear_editing()
                await load_data()
            except Exception as error:
                show_error(error, normalize=normalize_error_message)

        def close_student_dialog():
            student_dialog.close()
            clear_editing()

        with ui.row().classes('w-full justify-end flex-wrap').style(f'gap: {section_gap}px;'):
            cps.outline_button('Cancelar', close_student_dialog)
            cps.primary_button('Salvar', save_student)

    def get_active_classes():
        return {item['id']: item['nome'] for item in state['classes'] if item.get('ativo', True)}

    def open_student_dialog(row=None):
        active_classes = get_active_classes()
        if not active_classes:
            ui.notify('Cadastre uma turma antes de adicionar alunos', color='warning')
            return

        if row:
            student_dialog_state['editing_id'] = row['id']
            mark_editing(row['id'])
            student_dialog_card.classes(add='dialogo-editando')
            student_dialog_title.set_text('Editar aluno')
            student_name_input.set_value(row['nome'])
            student_email_input.set_value(get_email_local_part(row['email'], STUDENT_DOMAIN))
            student_password_input.set_value('')
            class_id = next(
                (item['id'] for item in state['classes'] if item['nome'] == row.get('turma')),
                next(iter(active_classes)),
            )
        else:
            student_dialog_state['editing_id'] = None
            clear_editing()
            student_dialog_card.classes(remove='dialogo-editando')
            student_dialog_title.set_text('Novo aluno')
            student_name_input.set_value('')
            student_email_input.set_value('')
            student_password_input.set_value('')
            class_id = next(iter(active_classes))

        student_class_select.set_options(active_classes, value=class_id)
        student_dialog.open()

    def create_student():
        open_student_dialog()

    # dialog de professor
    with ui.dialog() as teacher_dialog, ui.card().classes('w-full dialog-professor-card').style(
        f'{CARD_STYLE} max-width: 480px; gap: {section_gap}px;'
    ) as teacher_dialog_card:
        teacher_dialog_title = ui.label('Novo professor').style(cps.title_style(3))
        teacher_name_input = ui.input('Nome').props('outlined dense').classes('w-full manage-acess-campo')
        teacher_email_input = create_email_field('E-mail', STAFF_DOMAIN)
        teacher_password_input = ui.input('Senha').props(
            'outlined dense type=password'
        ).classes('w-full manage-acess-campo')
        teacher_subject_input = ui.input('Disciplina').props('outlined dense').classes(
            'w-full manage-acess-campo'
        )
        teacher_dialog_state = {'editing_id': None}

        async def save_teacher():
            name = teacher_name_input.value.strip()
            email_error = validate_email_input(teacher_email_input.value, STAFF_DOMAIN)
            if email_error:
                ui.notify(email_error, color='warning')
                return

            email = build_email(teacher_email_input.value, STAFF_DOMAIN)
            subject = teacher_subject_input.value.strip()
            password = teacher_password_input.value.strip()
            if not name or not email or not subject or not password:
                ui.notify('Preencha todos os campos', color='warning')
                return

            try:
                token = get_page_token()
                data = {
                    'nome': name,
                    'email': email,
                    'disciplina': subject,
                    'senha': password,
                }
                if teacher_dialog_state['editing_id']:
                    await api_client.atualizar_professor_async(
                        teacher_dialog_state['editing_id'],
                        data,
                        token,
                    )
                    ui.notify(get_register_message('teacher', name, 'updated'), color='positive')
                else:
                    await api_client.criar_professor_async(data, token)
                    ui.notify(get_register_message('teacher', name, 'created'), color='positive')
                teacher_dialog.close()
                clear_editing()
                await load_data()
            except Exception as error:
                show_error(error, normalize=normalize_error_message)

        def close_teacher_dialog():
            teacher_dialog.close()
            clear_editing()

        with ui.row().classes('w-full justify-end flex-wrap').style(f'gap: {section_gap}px;'):
            cps.outline_button('Cancelar', close_teacher_dialog)
            cps.primary_button('Salvar', save_teacher)

    def open_teacher_dialog(row=None):
        if row:
            teacher_dialog_state['editing_id'] = row['id']
            mark_editing(row['id'])
            teacher_dialog_card.classes(add='dialogo-editando')
            teacher_dialog_title.set_text('Editar professor')
            teacher_name_input.set_value(row['nome'])
            teacher_email_input.set_value(get_email_local_part(row['email'], STAFF_DOMAIN))
            teacher_password_input.set_value('')
            teacher_subject_input.set_value(row.get('disciplina', ''))
        else:
            teacher_dialog_state['editing_id'] = None
            clear_editing()
            teacher_dialog_card.classes(remove='dialogo-editando')
            teacher_dialog_title.set_text('Novo professor')
            teacher_name_input.set_value('')
            teacher_email_input.set_value('')
            teacher_password_input.set_value('')
            teacher_subject_input.set_value('')
        teacher_dialog.open()

    def create_teacher():
        open_teacher_dialog()

    # dialog de turma
    with ui.dialog() as class_dialog, ui.card().classes('w-full dialog-turma-card').style(
        f'{CARD_STYLE} max-width: 480px; gap: {section_gap}px;'
    ) as class_dialog_card:
        class_dialog_title = ui.label('Nova turma').style(cps.title_style(3))
        class_name_input = ui.input('Nome da turma').props('outlined dense').classes('w-full manage-acess-campo')
        class_teacher_select = ui.select([], label='Professor responsável').props(
            'outlined dense'
        ).classes('w-full manage-acess-campo')
        class_dialog_state = {'editing_id': None}

        async def save_class():
            name = class_name_input.value.strip()
            teacher_id = class_teacher_select.value
            if not name or not teacher_id:
                ui.notify('Preencha todos os campos', color='warning')
                return

            try:
                token = get_page_token()
                data = {
                    'nome': name,
                    'professor_id': int(teacher_id),
                }
                if class_dialog_state['editing_id']:
                    await api_client.atualizar_turma_async(
                        class_dialog_state['editing_id'],
                        data,
                        token,
                    )
                    ui.notify(get_register_message('class', name, 'updated'), color='positive')
                else:
                    await api_client.criar_turma_async(data, token)
                    ui.notify(get_register_message('class', name, 'created'), color='positive')
                class_dialog.close()
                clear_editing()
                await load_data()
            except Exception as error:
                show_error(error, normalize=normalize_error_message)

        def close_class_dialog():
            class_dialog.close()
            clear_editing()

        with ui.row().classes('w-full justify-end flex-wrap').style(f'gap: {section_gap}px;'):
            cps.outline_button('Cancelar', close_class_dialog)
            cps.primary_button('Salvar', save_class)

    def get_active_teachers():
        return {item['id']: item['nome'] for item in state['teachers'] if item.get('ativo', True)}

    def open_class_dialog(row=None):
        active_teachers = get_active_teachers()
        if not active_teachers:
            ui.notify('Cadastre um professor antes de adicionar turmas', color='warning')
            return

        if row:
            class_dialog_state['editing_id'] = row['id']
            mark_editing(row['id'])
            class_dialog_card.classes(add='dialogo-editando')
            class_dialog_title.set_text('Editar turma')
            class_name_input.set_value(row['nome'])
            teacher_id = next(
                (item['id'] for item in state['teachers'] if item['nome'] == row.get('professor')),
                next(iter(active_teachers)),
            )
        else:
            class_dialog_state['editing_id'] = None
            clear_editing()
            class_dialog_card.classes(remove='dialogo-editando')
            class_dialog_title.set_text('Nova turma')
            class_name_input.set_value('')
            teacher_id = next(iter(active_teachers))

        class_teacher_select.set_options(active_teachers, value=teacher_id)
        class_dialog.open()

    def create_class():
        open_class_dialog()

    # aplica fundo e cabecalho padrao
    cps.apply_page_background(no_scroll=True)
    cps.institutional_header(show_labquiz=False)

    inject_manage_panel_css(page_width)

    with ui.column().classes('w-full items-center painel-manage-acess').style(
        f'margin-top: {cps.HEADER_HEIGHT}px; '
        f'height: calc(100vh - {cps.HEADER_HEIGHT}px); '
        'padding: 16px 24px; '
        'box-sizing: border-box; '
        'overflow: hidden; '
        'display: flex; flex-direction: column; '
        'justify-content: flex-start; '
        'gap: 28px;'
    ):
        with ui.element('div').classes('area-central').style(
            f'max-width: {page_width}px; box-sizing: border-box; width: 100%; shrink: 0;'
        ):
            def go_to_coordinator():
                ui.navigate.to('/coordenator')

            layout.page_toolbar(go_to_coordinator)


            layout.page_title_block('Gerenciar acesso', 'Cadastre e administre alunos, professores e turmas da unidade.')

        # barra com abas e busca
        with ui.element('div').classes('area-central-conteudo w-full').style(
            'box-sizing: border-box; flex: 1; min-height: 0; '
            'display: flex; flex-direction: column; gap: 28px;'
        ):
            with ui.row().classes('w-full shrink-0 flex-wrap items-center barra-ferramentas').style(
                f'gap: {section_gap}px;'
            ):
                with ui.element('div').classes('barra-abas-segmento shrink-0'):
                    for option in TAB_OPTIONS:
                        button = create_tab_button(
                            option,
                            option == state['tab'],
                            lambda opt=option: select_tab(opt),
                            TAB_ICONS[option],
                        )
                        tab_buttons[option] = button

                with ui.element('div').classes('barra-busca-manage'):
                    search_input = ui.input(
                        placeholder=search_placeholders[state['tab']],
                        value=state['search'],
                        on_change=on_search,
                    ).props('outlined dense').classes('w-full manage-acess-campo manage-acess-busca')
                    with search_input.add_slot('prepend'):
                        ui.element('i').classes('fa-solid fa-magnifying-glass')

            # area das 3 tabelas
            with ui.column().classes('w-full secao-tabelas'):
                with ui.element('div').classes('w-full manage-acess-painel') as students_panel:
                    students_table, students_pagination = create_table_panel(
                        'Alunos',
                        'Novo aluno',
                        [
                            {'name': 'nome', 'label': 'Nome', 'field': 'nome', 'align': 'left'},
                            {'name': 'email', 'label': 'E-mail', 'field': 'email', 'align': 'left'},
                            {'name': 'turma', 'label': 'Turma', 'field': 'turma', 'align': 'left'},
                            {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                            {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
                            {'name': 'acoes', 'label': 'Ações', 'field': 'acoes', 'align': 'left', 'classes': 'coluna-acoes', 'headerClasses': 'coluna-acoes'},
                        ],
                        toggle_student_status,
                        edit_student,
                        delete_student,
                        create_student,
                        'students',
                    )

                with ui.element('div').classes('w-full manage-acess-painel') as teachers_panel:
                    teachers_panel.set_visibility(False)
                    teachers_table, teachers_pagination = create_table_panel(
                        'Professores',
                        'Novo professor',
                        [
                            {'name': 'nome', 'label': 'Nome', 'field': 'nome', 'align': 'left'},
                            {'name': 'email', 'label': 'E-mail', 'field': 'email', 'align': 'left'},
                            {'name': 'disciplina', 'label': 'Disciplina', 'field': 'disciplina', 'align': 'left'},
                            {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
                            {'name': 'acoes', 'label': 'Ações', 'field': 'acoes', 'align': 'left', 'classes': 'coluna-acoes', 'headerClasses': 'coluna-acoes'},
                        ],
                        toggle_teacher_status,
                        edit_teacher,
                        delete_teacher,
                        create_teacher,
                        'teachers',
                    )

                with ui.element('div').classes('w-full manage-acess-painel') as classes_panel:
                    classes_panel.set_visibility(False)
                    classes_table, classes_pagination = create_table_panel(
                        'Turmas',
                        'Nova turma',
                        [
                            {'name': 'nome', 'label': 'Turma', 'field': 'nome', 'align': 'left'},
                            {'name': 'professor', 'label': 'Professor', 'field': 'professor', 'align': 'left'},
                            {'name': 'alunos', 'label': 'Alunos', 'field': 'alunos', 'align': 'center'},
                            {'name': 'status', 'label': 'Status', 'field': 'status', 'align': 'left'},
                            {
                                'name': 'acoes',
                                'label': 'Ações',
                                'field': 'acoes',
                                'align': 'left',
                                'classes': 'coluna-acoes',
                                'headerClasses': 'coluna-acoes',
                            },
                        ],
                        toggle_class_status,
                        edit_class,
                        delete_class,
                        create_class,
                        'classes',
                        extra_class='manage-acess-table-turmas',
                    )

        await load_data()
