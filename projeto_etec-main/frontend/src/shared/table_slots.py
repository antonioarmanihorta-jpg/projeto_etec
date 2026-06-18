from src import cps_style as cps

SLOT_STATUS = f'''
    <q-td :props="props">
        <span :style="props.row.ativo
            ? 'border: 2px solid {cps.COLOR_BLUE}; color: {cps.COLOR_BLUE}; border-radius: 8px; '
              + 'padding: 4px 12px; font-family: Roboto, sans-serif; font-size: 16px; font-weight: 500;'
            : 'border: 2px solid {cps.COLOR_RED}; color: {cps.COLOR_RED}; border-radius: 8px; '
              + 'padding: 4px 12px; font-family: Roboto, sans-serif; font-size: 16px; font-weight: 500;'">
            {{{{ props.row.status }}}}
        </span>
    </q-td>
'''

SLOT_ACTIONS_TASK = f'''
    <q-td :props="props">
        <div class="row no-wrap items-center justify-start q-gutter-sm manage-acess-acoes">
            <q-btn flat dense unelevated
                   class="acao-btn acao-btn-edit"
                   style="color: {cps.COLOR_BLUE};"
                   @click.stop="$parent.$emit('visualizar', props.row)">
                <i class="fa-solid fa-eye" style="font-size: 15px;"></i>
                <q-tooltip>Visualizar</q-tooltip>
            </q-btn>
        </div>
    </q-td>
'''


def slot_actions(highlight_field='destaque'):
    # acoes da linha (ativar, editar, excluir) com campo de destaque configuravel
    return f'''
    <q-td :props="props">
        <div class="row no-wrap items-center justify-start q-gutter-sm manage-acess-acoes">
            <q-btn flat dense unelevated
                   class="acao-btn acao-btn-power"
                   :style="props.row.ativo
                       ? 'color: {cps.COLOR_BLUE};'
                       : 'color: {cps.COLOR_TEXT};'"
                   @click.stop="$parent.$emit('alternar_status', props.row)">
                <i class="fa-solid fa-power-off" style="font-size: 15px;"></i>
                <q-tooltip>{{{{ props.row.ativo ? 'Inativar' : 'Ativar' }}}}</q-tooltip>
            </q-btn>
            <q-btn flat dense unelevated
                   class="acao-btn acao-btn-edit"
                   :class="{{'acao-btn-edit-ativo': props.row.{highlight_field}}}"
                   style="color: {cps.COLOR_BLUE};"
                   @click.stop="$parent.$emit('editar', props.row)">
                <i class="fa-solid fa-pen" style="font-size: 15px;"></i>
                <q-tooltip>Editar</q-tooltip>
            </q-btn>
            <q-btn flat dense unelevated
                   class="acao-btn acao-btn-delete"
                   style="color: {cps.COLOR_RED};"
                   @click.stop="$parent.$emit('excluir', props.row)">
                <i class="fa-solid fa-trash" style="font-size: 15px;"></i>
                <q-tooltip>Excluir</q-tooltip>
            </q-btn>
        </div>
    </q-td>
'''

# alias usado em manage_acess (campo destaque)
SLOT_ACTIONS = slot_actions('destaque')
