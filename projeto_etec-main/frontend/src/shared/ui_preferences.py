from nicegui import ui

from src import cps_style as cps

# chaves usadas no localStorage do navegador
THEME_STORAGE_KEY = 'labquiz-theme'
FONT_SCALE_STORAGE_KEY = 'labquiz-font-scale'

# limites do tamanho da fonte (multiplicador sobre 16px)
FONT_SCALE_MIN = 0.875
FONT_SCALE_MAX = 1.25
FONT_SCALE_STEP = 0.0625
DEFAULT_FONT_SCALE = 1.0


def preference_boot_script():
    # roda antes da pagina aparecer: tema do sistema ou salvo + tamanho da fonte
    return f'''
<script>
(function () {{
  const themeKey = '{THEME_STORAGE_KEY}';
  const fontKey = '{FONT_SCALE_STORAGE_KEY}';
  const root = document.documentElement;

  let theme = localStorage.getItem(themeKey);
  if (theme !== 'light' && theme !== 'dark') {{
    theme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }}
  root.setAttribute('data-theme', theme);

  let scale = parseFloat(localStorage.getItem(fontKey));
  if (Number.isNaN(scale) || scale < {FONT_SCALE_MIN} || scale > {FONT_SCALE_MAX}) {{
    scale = {DEFAULT_FONT_SCALE};
  }}
  root.style.setProperty('--font-scale', String(scale));
}})();
</script>
'''


def preference_helper_script():
    # funcoes globais usadas pelos botoes de preferencia
    return f'''
<script>
window.labquizSetTheme = function (theme) {{
  const safeTheme = theme === 'dark' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-theme', safeTheme);
  localStorage.setItem('{THEME_STORAGE_KEY}', safeTheme);
}};

window.labquizToggleTheme = function () {{
  const current = document.documentElement.getAttribute('data-theme');
  window.labquizSetTheme(current === 'dark' ? 'light' : 'dark');
}};

window.labquizChangeFont = function (delta) {{
  const root = document.documentElement;
  let scale = parseFloat(getComputedStyle(root).getPropertyValue('--font-scale'));
  if (Number.isNaN(scale)) {{
    scale = parseFloat(localStorage.getItem('{FONT_SCALE_STORAGE_KEY}')) || {DEFAULT_FONT_SCALE};
  }}
  scale = Math.min({FONT_SCALE_MAX}, Math.max({FONT_SCALE_MIN}, scale + delta));
  root.style.setProperty('--font-scale', String(scale));
  localStorage.setItem('{FONT_SCALE_STORAGE_KEY}', String(scale));
}};
</script>
'''


def preference_global_css():
    # variaveis de tema e ajustes globais para modo escuro
    return '''
<style>
:root {
  --font-scale: 1;
  --cps-text: #666666;
  --cps-surface: #FFFFFF;
  --cps-neutral-bg: #F8F8F8;
  --cps-page-overlay: rgba(255, 255, 255, 0.72);
  --cps-shadow: rgba(0, 92, 109, 0.12);
  --cps-shadow-hover: rgba(0, 92, 109, 0.18);
  --cps-border-soft: rgba(0, 92, 109, 0.10);
  --cps-outline-bg: #FFFFFF;
  --cps-outline-text: #005C6D;
  --cps-outline-border: #005C6D;
  --cps-login-card-bg: rgba(255, 255, 255, 0.97);
  --cps-login-icon-bg: #99E6EC;
}

html {
  font-size: calc(16px * var(--font-scale));
}

[data-theme="dark"] {
  --cps-text: #E8E8E8;
  --cps-surface: #2A2A2A;
  --cps-neutral-bg: #383838;
  --cps-page-overlay: rgba(12, 20, 24, 0.86);
  --cps-shadow: rgba(0, 0, 0, 0.35);
  --cps-shadow-hover: rgba(0, 0, 0, 0.45);
  --cps-border-soft: rgba(125, 211, 224, 0.25);
  --cps-outline-bg: #2A2A2A;
  --cps-outline-text: #7DD3E0;
  --cps-outline-border: #7DD3E0;
  --cps-login-card-bg: rgba(42, 42, 42, 0.97);
  --cps-login-icon-bg: #1E4A52;
}

body {
  color: var(--cps-text);
}

.card-acao {
  background: var(--cps-surface) !important;
  border-color: var(--cps-border-soft) !important;
}

.card-acao .q-btn,
.btn-card {
  color: #FFFFFF !important;
}

.pref-control-btn {
  min-width: 36px !important;
  min-height: 36px !important;
  padding: 4px 10px !important;
  border-radius: 8px !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
}

.pref-controls-on-red .pref-theme-switch .q-toggle__inner,
.pref-controls-on-red .pref-theme-switch .q-toggle__label {
  color: #FFFFFF;
}

.pref-theme-switch .q-toggle__inner {
  font-size: 0.875rem;
  color: var(--cps-outline-text);
}

[data-theme="dark"] .pref-theme-switch .q-toggle__inner {
  color: var(--cps-outline-text);
}

[data-theme="dark"] .q-field--outlined .q-field__control {
  background: var(--cps-surface);
}

[data-theme="dark"] .q-field__native,
[data-theme="dark"] .q-field__label,
[data-theme="dark"] .q-field__prefix,
[data-theme="dark"] .q-field__suffix {
  color: var(--cps-text) !important;
}

[data-theme="dark"] .q-table {
  background: var(--cps-surface);
  color: var(--cps-text);
}

[data-theme="dark"] .q-table th,
[data-theme="dark"] .q-table td {
  color: var(--cps-text);
}

[data-theme="dark"] .q-table thead tr,
[data-theme="dark"] .q-table tbody td {
  border-color: var(--cps-border-soft);
}

[data-theme="dark"] .q-card,
[data-theme="dark"] .q-menu,
[data-theme="dark"] .q-dialog__inner > div {
  background: var(--cps-surface);
  color: var(--cps-text);
}

[data-theme="dark"] .login-card {
  background: var(--cps-login-card-bg) !important;
}

[data-theme="dark"] .login-icon-box {
  background-color: var(--cps-login-icon-bg) !important;
}
</style>
'''


def _control_button_style(compact=False, on_red_bar=False):
    # estilo dos botoes A- e A+
    font_size = '0.875rem' if compact else '1rem'
    if on_red_bar:
        return (
            'background-color: rgba(255, 255, 255, 0.15) !important; '
            'color: #FFFFFF !important; '
            'border: 2px solid rgba(255, 255, 255, 0.85) !important; '
            f'font-family: {cps.BODY_FONT}; '
            f'font-size: {font_size}; font-weight: 600; '
            'line-height: 1.25; text-transform: none; letter-spacing: 0;'
        )
    return (
        f'background-color: var(--cps-outline-bg) !important; '
        f'color: var(--cps-outline-text) !important; '
        f'border: 2px solid var(--cps-outline-border) !important; '
        f'font-family: {cps.BODY_FONT}; '
        f'font-size: {font_size}; font-weight: 600; '
        'line-height: 1.25; text-transform: none; letter-spacing: 0;'
    )


def _sync_theme_switch(theme_switch):
    # le o tema atual e ajusta o switch na abertura da pagina
    ui.run_javascript(f'''
        (function () {{
            const sw = getElement({theme_switch.id});
            if (!sw) return;
            sw.value = document.documentElement.getAttribute('data-theme') === 'dark';
        }})();
    ''')


def render_preference_controls(compact=False, on_red_bar=False):
    # controles de tema escuro e tamanho da fonte (A-/A+)
    gap = 'gap: 6px;' if compact else 'gap: 8px;'
    btn_style = _control_button_style(compact, on_red_bar=on_red_bar)
    switch_label = '' if compact else 'Modo escuro'
    row_classes = 'items-center pref-controls shrink-0'
    if on_red_bar:
        row_classes += ' pref-controls-on-red'

    with ui.row().classes(row_classes).style(gap):
        ui.button(
            'A−',
            on_click=lambda: ui.run_javascript(f'window.labquizChangeFont(-{FONT_SCALE_STEP})'),
        ).props('flat dense no-caps').classes('pref-control-btn').style(btn_style)

        ui.button(
            'A+',
            on_click=lambda: ui.run_javascript(f'window.labquizChangeFont({FONT_SCALE_STEP})'),
        ).props('flat dense no-caps').classes('pref-control-btn').style(btn_style)

        theme_switch = ui.switch(switch_label).props('dense').classes('pref-theme-switch')

        def on_theme_change(is_dark):
            theme = 'dark' if is_dark else 'light'
            ui.run_javascript(f'window.labquizSetTheme("{theme}")')

        theme_switch.on('update:model-value', on_theme_change)
        _sync_theme_switch(theme_switch)
