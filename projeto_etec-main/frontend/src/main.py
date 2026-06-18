from pathlib import Path

from nicegui import app, ui

from src.shared.ui_preferences import (
    preference_boot_script,
    preference_global_css,
    preference_helper_script,
)

STORAGE_SECRET = 'labquiz-storage-secret'

from src.pages import login
from src.pages.coordenator import coordenator, manage_acess, reports, manage_question
from src.pages.teacher import manage_question, student_report, homepage_teacher, manage_tasks
from src.pages.student import homepage_student, player_history, question_random, question_filtered, tasks


ui.add_head_html('''
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">

<link href="https://fonts.googleapis.com/css2?family=Roboto+Slab:wght@100;400;500;700&family=Roboto:wght@300;400;500;700&display=swap" rel="stylesheet">
''' + preference_boot_script() + preference_helper_script() + preference_global_css() + '''
<style>
body {
    font-family: 'Roboto', sans-serif;
    font-size: 1rem;
    line-height: 1.5;
    color: var(--cps-text);
}
.font-roboto { font-family: 'Roboto', sans-serif; }
.font-roboto-slab { font-family: 'Roboto Slab', serif; }
.botao-contorno-cps .q-btn__content {
    color: var(--cps-outline-text) !important;
    opacity: 1 !important;
    font-family: 'Roboto', sans-serif;
    font-size: 1rem;
    font-weight: 500;
    line-height: 1.5;
}
</style>
''', shared=True)


@ui.page('/')
def indice():
    ui.navigate.to('/login')


image_path = Path(__file__).resolve().parent.parent / 'image'
image_path.mkdir(parents=True, exist_ok=True)
app.add_static_files('/image', image_path)

if __name__ in {'__main__', '__mp_main__'}:
    ui.run(storage_secret=STORAGE_SECRET, reload=False, port=8080, host='127.0.0.1')
