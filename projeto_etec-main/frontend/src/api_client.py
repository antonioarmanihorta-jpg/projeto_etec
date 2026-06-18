import base64
import json

import httpx
from nicegui import app, ui

API = 'http://127.0.0.1:8000'
CHAVE_TOKEN = 'labquiz_token'
_tokens_por_cliente = {}
_http = httpx.Client(base_url=API, timeout=10.0)
_http_async = httpx.AsyncClient(base_url=API, timeout=10.0)


def _cliente_atual():
    try:
        return ui.context.client
    except Exception:
        return None


def salvar_token(token):
    cliente = _cliente_atual()
    if cliente:
        _tokens_por_cliente[cliente.id] = token
    try:
        app.storage.user['token'] = token
    except Exception:
        pass
    ui.run_javascript(
        f'localStorage.setItem({json.dumps(CHAVE_TOKEN)}, {json.dumps(token)})'
    )


def clear_session():
    # remove o token salvo (logout)
    cliente = _cliente_atual()
    if cliente:
        _tokens_por_cliente.pop(cliente.id, None)
    try:
        app.storage.user.pop('token', None)
    except Exception:
        pass
    ui.run_javascript(f'localStorage.removeItem({json.dumps(CHAVE_TOKEN)})')


async def carregar_token_sessao():
    return _obter_token()


def _obter_token():
    cliente = _cliente_atual()
    if cliente:
        token = _tokens_por_cliente.get(cliente.id)
        if token:
            return token
    try:
        return app.storage.user.get('token')
    except Exception:
        return None


def esta_logado():
    return bool(_obter_token())


def obter_token():
    return _obter_token()


def _cabecalho(token=None):
    token = token or _obter_token()
    if not token:
        raise Exception('Faça login novamente')
    return {'Authorization': f'Bearer {token}'}


def _limpar_mensagem_api(msg: str) -> str:
    msg = msg.strip()
    for prefixo in ('Value error, ', 'Assertion failed, '):
        if msg.startswith(prefixo):
            msg = msg[len(prefixo):]
    return msg


def _extrair_mensagem_erro(detail) -> str:
    if isinstance(detail, str):
        return _limpar_mensagem_api(detail)
    if isinstance(detail, list):
        partes = []
        for item in detail:
            if isinstance(item, dict):
                msg = item.get('msg', '')
                if msg:
                    partes.append(_limpar_mensagem_api(msg))
        if partes:
            return partes[0] if len(partes) == 1 else '; '.join(partes)
    return 'Erro na API'


def _tratar(resposta):
    if resposta.status_code >= 400:
        try:
            msg = _extrair_mensagem_erro(resposta.json().get('detail', 'Erro na API'))
        except Exception:
            msg = 'Erro na API'
        raise Exception(msg)
    if not resposta.content:
        return None
    return resposta.json()


def _erro_conexao():
    return Exception(
        'Não foi possível conectar à API. Verifique se o backend está rodando na porta 8000.'
    )


def tipo_usuario_do_token(token):
    try:
        parte = token.split('.')[1]
        parte += '=' * (-len(parte) % 4)
        dados = json.loads(base64.urlsafe_b64decode(parte))
        return dados.get('user_type')
    except Exception:
        return None


async def autenticar(usuario, senha):
    try:
        r = await _http_async.post(
            '/api/auth/login',
            json={'email': usuario.strip(), 'password': senha},
        )
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


def login(usuario, senha):
    try:
        r = _http.post(
            '/api/auth/login',
            json={'email': usuario.strip(), 'password': senha},
        )
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)['access_token']


def usuario_logado(token=None):
    if not token:
        token = _obter_token()
    if not token:
        raise Exception('Faça login novamente')
    try:
        r = _http.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'},
        )
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


async def usuario_logado_async(token=None):
    if not token:
        token = _obter_token()
    if not token:
        raise Exception('Faça login novamente')
    return await _get_async('/api/auth/me', token)


def listar_alunos():
    r = _http.get('/api/users/alunos', headers=_cabecalho())
    return _tratar(r)


def criar_aluno(dados):
    r = _http.post('/api/users/alunos', headers=_cabecalho(), json=dados)
    return _tratar(r)


def listar_professores():
    r = _http.get('/api/users/professores', headers=_cabecalho())
    return _tratar(r)


def criar_professor(dados):
    r = _http.post('/api/users/professores', headers=_cabecalho(), json=dados)
    return _tratar(r)


def alternar_status_usuario(user_id):
    r = _http.patch(f'/api/users/{user_id}/status', headers=_cabecalho())
    return _tratar(r)


def excluir_usuario(user_id):
    r = _http.delete(f'/api/users/{user_id}', headers=_cabecalho())
    _tratar(r)


def listar_turmas():
    r = _http.get('/api/school/turmas', headers=_cabecalho())
    return _tratar(r)


def criar_turma(dados):
    r = _http.post('/api/school/turmas', headers=_cabecalho(), json=dados)
    return _tratar(r)


def alternar_status_turma(turma_id):
    r = _http.patch(f'/api/school/turmas/{turma_id}/status', headers=_cabecalho())
    return _tratar(r)


def excluir_turma(turma_id):
    r = _http.delete(f'/api/school/turmas/{turma_id}', headers=_cabecalho())
    _tratar(r)


async def _get_async(path, token):
    try:
        r = await _http_async.get(path, headers=_cabecalho(token))
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


async def _post_async(path, token, dados):
    try:
        r = await _http_async.post(path, headers=_cabecalho(token), json=dados)
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


async def _patch_async(path, token):
    try:
        r = await _http_async.patch(path, headers=_cabecalho(token))
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


async def _delete_async(path, token):
    try:
        r = await _http_async.delete(path, headers=_cabecalho(token))
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


async def _put_async(path, token, dados):
    try:
        r = await _http_async.put(path, headers=_cabecalho(token), json=dados)
    except httpx.ConnectError as erro:
        raise _erro_conexao() from erro
    return _tratar(r)


async def atualizar_aluno_async(user_id, dados, token=None):
    return await _put_async(f'/api/users/alunos/{user_id}', token, dados)


async def atualizar_professor_async(user_id, dados, token=None):
    return await _put_async(f'/api/users/professores/{user_id}', token, dados)


async def atualizar_turma_async(turma_id, dados, token=None):
    return await _put_async(f'/api/school/turmas/{turma_id}', token, dados)


async def listar_alunos_async(token=None):
    return await _get_async('/api/users/alunos', token)


async def criar_aluno_async(dados, token=None):
    return await _post_async('/api/users/alunos', token, dados)


async def listar_professores_async(token=None):
    return await _get_async('/api/users/professores', token)


async def criar_professor_async(dados, token=None):
    return await _post_async('/api/users/professores', token, dados)


async def alternar_status_usuario_async(user_id, token=None):
    return await _patch_async(f'/api/users/{user_id}/status', token)


async def excluir_usuario_async(user_id, token=None):
    return await _delete_async(f'/api/users/{user_id}', token)


async def listar_turmas_async(token=None):
    return await _get_async('/api/school/turmas', token)


async def criar_turma_async(dados, token=None):
    return await _post_async('/api/school/turmas', token, dados)


async def alternar_status_turma_async(turma_id, token=None):
    return await _patch_async(f'/api/school/turmas/{turma_id}/status', token)


async def excluir_turma_async(turma_id, token=None):
    return await _delete_async(f'/api/school/turmas/{turma_id}', token)


async def listar_temas_async(token=None):
    return await _get_async('/api/themes/', token)


async def criar_tema_async(dados, token=None):
    return await _post_async('/api/themes/', token, dados)


async def listar_multipla_async(token=None):
    return await _get_async('/api/multiple-choice/', token)


async def buscar_multipla_async(questao_id, token=None):
    return await _get_async(f'/api/multiple-choice/{questao_id}', token)


async def criar_multipla_async(dados, token=None):
    return await _post_async('/api/multiple-choice/', token, dados)


async def atualizar_multipla_async(questao_id, dados, token=None):
    return await _put_async(f'/api/multiple-choice/{questao_id}', token, dados)


async def alternar_status_multipla_async(questao_id, token=None):
    return await _patch_async(f'/api/multiple-choice/{questao_id}/status', token)


async def excluir_multipla_async(questao_id, token=None):
    return await _delete_async(f'/api/multiple-choice/{questao_id}', token)


async def listar_associacao_async(token=None):
    return await _get_async('/api/association/', token)


async def buscar_associacao_async(questao_id, token=None):
    return await _get_async(f'/api/association/{questao_id}', token)


async def criar_associacao_async(dados, token=None):
    return await _post_async('/api/association/', token, dados)


async def atualizar_associacao_async(questao_id, dados, token=None):
    return await _put_async(f'/api/association/{questao_id}', token, dados)


async def alternar_status_associacao_async(questao_id, token=None):
    return await _patch_async(f'/api/association/{questao_id}/status', token)


async def excluir_associacao_async(questao_id, token=None):
    return await _delete_async(f'/api/association/{questao_id}', token)


async def listar_tarefas_professor_async(token=None):
    return await _get_async('/api/tasks/professor', token)


async def buscar_tarefa_professor_async(tarefa_id, token=None):
    return await _get_async(f'/api/tasks/professor/{tarefa_id}', token)


async def criar_tarefa_async(dados, token=None):
    return await _post_async('/api/tasks/', token, dados)


async def atualizar_tarefa_async(tarefa_id, dados, token=None):
    return await _put_async(f'/api/tasks/{tarefa_id}', token, dados)


async def excluir_tarefa_async(tarefa_id, token=None):
    return await _delete_async(f'/api/tasks/{tarefa_id}', token)


async def listar_tarefas_aluno_async(token=None):
    return await _get_async('/api/tasks/aluno', token)


async def buscar_tarefa_aluno_async(tarefa_id, token=None):
    return await _get_async(f'/api/tasks/aluno/{tarefa_id}', token)


async def preparar_jogo_tarefa_async(tarefa_id, token=None):
    return await _get_async(f'/api/tasks/aluno/{tarefa_id}/jogo', token)


async def registrar_tentativa_tarefa_async(tarefa_id, dados, token=None):
    return await _post_async(f'/api/tasks/aluno/{tarefa_id}/tentativa', token, dados)


async def relatorio_coordenador_async(token=None):
    return await _get_async('/api/reports/coordenador', token)


async def relatorio_professor_async(token=None):
    return await _get_async('/api/reports/professor', token)


async def listar_partidas_async(token=None):
    return await _get_async('/api/matches/', token)


async def resumo_partidas_async(token=None):
    return await _get_async('/api/matches/resumo', token)


async def iniciar_partida_async(dados, token=None):
    return await _post_async('/api/matches/', token, dados)


async def finalizar_partida_async(partida_id, dados, token=None):
    return await _put_async(f'/api/matches/{partida_id}/finalizar', token, dados)


async def report_question_async(dados, token=None):
    return await _post_async('/api/question-reports/', token, dados)
