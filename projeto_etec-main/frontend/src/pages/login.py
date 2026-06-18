from pathlib import Path

from nicegui import ui

from src import api_client
from src.shared.ui_preferences import render_preference_controls

IMAGES_DIR = Path(__file__).resolve().parent.parent.parent / 'image'
FONT = 'Roboto, sans-serif'
COLOR_PRIMARY = '#337D8A'
COLOR_ACCENT = '#1AC7D4'
COLOR_SECONDARY = 'var(--cps-text)'
COLOR_BUTTON = '#B20000'
HEADER_HEIGHT = 110


def text_style(size: int, weight: int = 400, color: str = COLOR_PRIMARY, extra: str = '') -> str:
    # monta o estilo inline de um texto (usa rem para respeitar o tamanho global)
    rem_size = size / 16
    return (
        f'font-family: {FONT}; font-size: {rem_size}rem; font-weight: {weight}; '
        f'line-height: 1.4; color: {color}; {extra}'
    )


def image_url(filename: str) -> str:
    # monta a url da imagem com versao para evitar cache antigo
    path = IMAGES_DIR / filename
    version = int(path.stat().st_mtime) if path.exists() else 0
    return f'/image/{filename}?v={version}'


@ui.page('/login')
async def login_page():

    async def try_login():
        # valida campos e chama a api de autenticacao
        login = username_input.value.strip()
        password = password_input.value

        if not login or not password:
            error_message.set_text('Informe usuário e senha.')
            ui.notify('Informe usuário e senha', color='warning')
            return

        error_message.set_text('Entrando...')
        login_button.disable()
        try:
            session_data = await api_client.autenticar(login, password)
            token = session_data.get('access_token')
            if not token:
                raise Exception('Resposta de login inválida')

            api_client.salvar_token(token)

            user_type = (
                session_data.get('user_type')
                or api_client.tipo_usuario_do_token(token)
            )
            if not user_type:
                user = await api_client.usuario_logado_async(token)
                user_type = user.get('user_type')
            if not user_type:
                raise Exception('Não foi possível identificar o tipo de usuário')

            routes = {
                'ESTUDANTE': '/homepage_student',
                'PROFESSOR': '/homepage_teacher',
                'COORDENADOR': '/coordenator',
                'aluno': '/homepage_student',
                'professor': '/homepage_teacher',
                'coordenador': '/coordenator',
            }
            destination = routes.get(user_type)
            destination = routes.get(str(user_type).lower())
            if not destination:
                error_message.set_text('Tipo de usuário não reconhecido.')
                ui.notify('Tipo de usuário não reconhecido', color='negative')
                return

            error_message.set_text('')
            ui.navigate.to(destination)
        except Exception as error:
            error_message.set_text(str(error))
            ui.notify(str(error), color='negative', close_button=True, timeout=10000)
        finally:
            login_button.enable()

    async def login_on_key(event):
        # permite entrar apertando Enter
        if event.args.get('key') == 'Enter':
            await try_login()

    # fundo e layout da pagina
    ui.query('html').style('height: 100%; overflow: hidden;')
    ui.query('.nicegui-content').style(
        'padding: 0 !important; height: 100vh; overflow: hidden; box-sizing: border-box;'
    )
    ui.query('body').style(
        'background-color: #337D8A; '
        f'background-image: url("{image_url("background.png")}"); '
        'background-size: cover; '
        'background-position: center; '
        'background-repeat: no-repeat; '
        'height: 100vh; '
        'overflow: hidden; '
        'margin: 0; '
        f'font-family: {FONT};'
    )

    # faixa vermelha do topo com logos e preferencias de acessibilidade
    with ui.row().classes('fixed top-0 left-0 w-full z-20 items-center justify-between px-4').style(
        f'background-color: {COLOR_BUTTON}; height: {HEADER_HEIGHT}px; '
        'box-sizing: border-box; overflow: hidden;'
    ):
        ui.image(image_url('cps_logo.png')).props('no-spinner fit=contain').style(
            'width: 120px; height: 56px;'
        )
        render_preference_controls(compact=True, on_red_bar=True)
        ui.image(image_url('logo_sp_state.png')).props('no-spinner fit=contain').style(
            'width: 145px; height: 100px;'
        )

    # area central com o formulario de login
    with ui.column().classes('w-full items-center justify-center').style(
        f'height: calc(100vh - {HEADER_HEIGHT}px); '
        f'margin-top: {HEADER_HEIGHT}px; '
        'padding: 32px 24px; '
        'box-sizing: border-box; '
        'gap: 32px; '
        'overflow: hidden;'
    ):

        with ui.column().classes('items-center').style('gap: 12px;'):
            ui.element('i').classes('fa-solid fa-graduation-cap login-icon-box').style(
                f'font-size: 1.5rem; color: {COLOR_PRIMARY}; '
                'width: 56px; height: 56px; '
                'display: flex; align-items: center; justify-content: center; '
                'border-radius: 12px; background-color: var(--cps-login-icon-bg); border: 1px solid #ffcc00;'
            )
            ui.label('LabQuiz').style(text_style(32, 500))

        with ui.element('div').classes('w-full login-card').style(
            'width: clamp(320px, 92vw, 440px); '
            'background: var(--cps-login-card-bg); '
            'border-radius: 16px; '
            'padding: 32px; '
            'box-sizing: border-box; '
            'box-shadow: 0 12px 40px var(--cps-shadow);'
        ):
            with ui.column().classes('w-full').style('gap: 0;'):
                ui.label('Bem-vindo').style(text_style(24, 500, color='var(--cps-text)'))
                ui.label('Entre com o seu login e senha').style(
                    text_style(16, 300, color=COLOR_SECONDARY, extra='margin-top: 8px;')
                )

                with ui.column().classes('w-full').style('gap: 20px; margin-top: 32px;'):
                    username_input = ui.input(placeholder='Usuário ou e-mail').props(
                        'outlined dense'
                    ).classes('w-full').style(text_style(16, 400)).on('keydown', login_on_key)

                    password_input = ui.input(
                        placeholder='Senha', password=True, password_toggle_button=True
                    ).props('outlined dense').classes('w-full').style(text_style(16, 400)).on(
                        'keydown', login_on_key
                    )

                error_message = ui.label('').style(
                    text_style(14, 400, color=COLOR_BUTTON, extra='min-height: 20px; margin-top: 8px;')
                )

                login_button = ui.button('Entrar', on_click=try_login).props('type=button no-caps').classes('w-full').style(
                    f'background-color: {COLOR_BUTTON} !important; '
                    'color: white !important; '
                    f'{text_style(16, 500, color="white")} '
                    'border-radius: 8px; '
                    'padding: 12px 24px; '
                    'margin-top: 32px; '
                    'min-height: 48px; '
                    'text-transform: none; '
                    'letter-spacing: 0;'
                )
