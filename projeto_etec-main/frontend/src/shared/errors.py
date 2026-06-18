from nicegui import ui


def show_error(error, normalize=None):
    # avisa o usuario e manda para o login se a sessao expirou
    message = normalize(error) if normalize else str(error)
    ui.notify(message, color='negative')
    if 'login' in str(error).lower():
        ui.navigate.to('/login')
