# CSS dos paineis com tabela (manage, historico, relatorios).
# Nao precisa ler este arquivo: nas paginas, chame inject_manage_panel_css(page_width).

from nicegui import ui

from src import cps_style as cps


def filters_body_style(block_gap=None):
    # estilo da caixa de filtros no dialog
    gap = block_gap if block_gap is not None else cps.BLOCK_GAP
    return (
        f'display: flex; flex-direction: column; gap: {gap}px; '
        f'width: 100%; padding: 18px; box-sizing: border-box; '
        f'border-radius: 10px; background-color: {cps.COLOR_NEUTRAL_BG}; '
        f'border: 1px solid rgba(0, 92, 109, 0.12);'
    )


def inject_manage_panel_css(page_width=cps.PAGE_WIDTH, extra_css=''):
    block_gap = cps.BLOCK_GAP
    section_gap = cps.SECTION_GAP
    option_row_height = 40
    text_field_height = 96

    # css compartilhado dos paineis com tabela (manage, historico, relatorios)
    ui.add_css(f"""

        .painel-manage-acess .area-central {{
            display: flex;
            flex-direction: column;
            align-items: center;
            width: 100%;
            margin: 0 auto;
            gap: 28px;
        }}
        .painel-manage-acess .area-central-conteudo {{
            flex: 1;
            min-height: 0;
            width: min({page_width}px, 92vw);
            display: flex;
            flex-direction: column;
        }}
        .painel-manage-acess .secao-tabelas {{
            flex: 1;
            min-height: 0;
            width: 100%;
            display: flex;
            flex-direction: column;
            align-items: center;
            overflow: hidden;
        }}
        .painel-manage-acess .manage-acess-painel {{
            width: 100%;
            flex: 1;
            min-height: 0;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }}
        .painel-manage-acess .manage-acess-card-tabela {{
            display: flex;
            flex-direction: column;
            flex: 1;
            min-height: 0;
            height: 100%;
            overflow: hidden;
        }}
        .painel-manage-acess .manage-acess-card-topo {{
            flex-shrink: 0;
            margin-bottom: clamp(6px, 1vh, 10px);
        }}
        .painel-manage-acess .manage-acess-card-corpo {{
            flex: 1 1 auto;
            min-height: 0;
            width: 100%;
            overflow: hidden;
        }}
        .painel-manage-acess .manage-acess-table .q-table__container,
        .painel-manage-acess .manage-acess-table .q-table__middle {{
            overflow: visible !important;
            max-height: none !important;
        }}
        .painel-manage-acess .barra-ferramentas {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: clamp(8px, 1.2vh, 12px);
            width: 100%;
        }}
        .painel-manage-acess .barra-busca-manage {{
            flex: 1 1 260px;
            min-width: min(100%, 220px);
            width: auto;
        }}
        .painel-manage-acess .barra-busca-filtros {{
            display: flex;
            flex: 1 1 260px;
            align-items: center;
            gap: clamp(8px, 1.2vh, 10px);
            min-width: min(100%, 220px);
        }}
        .painel-manage-acess .barra-busca-filtros .barra-busca-manage {{
            flex: 1 1 auto;
            min-width: 0;
        }}
        .painel-manage-acess .btn-filtros-banco-wrap {{
            position: relative;
            flex-shrink: 0;
        }}
        .painel-manage-acess .btn-filtros-banco {{
            min-width: 40px !important;
            min-height: 40px !important;
            width: 40px !important;
            height: 40px !important;
            padding: 0 !important;
            border-radius: 10px !important;
            text-transform: none !important;
            box-shadow: none !important;
            background-color: {cps.COLOR_WHITE} !important;
            border: 2px solid {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .btn-filtros-banco.btn-filtros-ativo {{
            border-color: {cps.COLOR_RED} !important;
            background-color: rgba(178, 0, 0, 0.08) !important;
        }}
        .painel-manage-acess .btn-filtros-banco .fa-solid {{
            font-size: 15px;
            color: {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .badge-filtros-ativos {{
            position: absolute;
            top: -6px;
            right: -6px;
            z-index: 1;
            pointer-events: none;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 18px;
            height: 18px;
            padding: 0 5px;
            border-radius: 9px;
            background-color: {cps.COLOR_RED};
            color: {cps.COLOR_WHITE};
            font-family: Roboto, sans-serif;
            font-size: 11px;
            font-weight: 600;
            line-height: 1;
            border: 2px solid {cps.COLOR_WHITE};
        }}
        .dialog-filtros-card {{
            min-width: min(480px, 92vw);
        }}
        .dialog-filtros-corpo {{
            display: flex;
            flex-direction: column;
            gap: {block_gap}px;
            width: 100%;
            box-sizing: border-box;
            padding: 18px;
            border-radius: 10px;
            background-color: {cps.COLOR_NEUTRAL_BG};
            border: 2px solid {cps.COLOR_ACCENT};
            box-shadow: 0 2px 8px rgba(0, 92, 109, 0.08);
        }}
        .dialog-filtros-corpo .linha-filtros-dupla {{
            display: flex;
            flex-wrap: wrap;
            gap: {block_gap}px;
            width: 100%;
        }}
        .dialog-filtros-corpo .campo-filtro {{
            display: flex;
            flex-direction: column;
            gap: 8px;
            flex: 1 1 200px;
            min-width: 0;
        }}
        .dialog-filtros-corpo .campo-filtro-largo {{
            flex: 1 1 100%;
            width: 100%;
        }}
        .dialog-filtros-corpo .manage-acess-campo {{
            min-width: 0;
        }}
        .dialog-filtros-corpo .manage-acess-campo .q-field__label {{
            color: {cps.COLOR_TEXT} !important;
            font-family: Roboto, sans-serif;
            font-size: 14px;
        }}
        .dialog-filtros-corpo .manage-acess-campo .q-field__native,
        .dialog-filtros-corpo .manage-acess-campo input {{
            font-family: Roboto, sans-serif;
            font-size: 14px;
            color: {cps.COLOR_BLUE};
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}
        .dialog-filtros-rodape {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: clamp(8px, 1.2vh, 12px);
            width: 100%;
        }}
        .painel-manage-acess .cabecalho-banco-acoes {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: flex-end;
            gap: clamp(8px, 1.2vh, 12px);
        }}
        .painel-manage-acess .cabecalho-banco-linha {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: clamp(8px, 1.2vh, 12px);
            width: 100%;
        }}
        .painel-manage-acess .manage-acess-busca .q-field__prepend {{
            padding-left: 10px;
            color: {cps.COLOR_BLUE};
            display: flex;
            align-items: center;
        }}
        .painel-manage-acess .manage-acess-busca .q-field__prepend .fa-magnifying-glass {{
            font-size: clamp(14px, 1.5vh, 16px);
            color: {cps.COLOR_BLUE};
            line-height: 1;
        }}
        .painel-manage-acess .btn-novo-manage {{
            padding: 8px 14px !important;
            min-height: 40px !important;
        }}
        .painel-manage-acess .btn-novo-manage .q-btn__content {{
            font-size: clamp(14px, 1.6vh, 16px) !important;
        }}
        .painel-manage-acess .barra-abas-segmento {{
            display: inline-flex;
            align-items: stretch;
            overflow: hidden;
            border: 2px solid {cps.COLOR_BLUE};
            border-radius: 8px;
            background: {cps.COLOR_WHITE};
        }}
        .painel-manage-acess .barra-abas-segmento .btn-aba-segmento:not(:last-child) {{
            border-right: 2px solid {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .btn-aba-segmento {{
            min-width: clamp(108px, 13vw, 132px) !important;
            min-height: clamp(36px, 4.2vh, 40px) !important;
            padding: 8px 14px !important;
            border-radius: 0 !important;
            transition: background 0.2s ease, color 0.2s ease;
        }}
        .painel-manage-acess .btn-aba-segmento .ico-aba-segmento {{
            font-size: clamp(13px, 1.5vh, 15px);
            color: {cps.COLOR_BLUE};
            transition: color 0.2s ease;
        }}
        .painel-manage-acess .btn-aba-segmento .texto-aba-segmento {{
            color: {cps.COLOR_BLUE};
            transition: color 0.2s ease;
        }}
        .painel-manage-acess .btn-aba-segmento.btn-aba-selecionada .ico-aba-segmento,
        .painel-manage-acess .btn-aba-segmento.btn-aba-selecionada .texto-aba-segmento {{
            color: {cps.COLOR_WHITE} !important;
        }}
        .painel-manage-acess .btn-aba-segmento:hover:not(.btn-aba-selecionada) {{
            background-color: rgba(0, 92, 109, 0.08) !important;
        }}
        .painel-manage-acess .btn-card {{
            transition: background 0.2s ease;
        }}
        .painel-manage-acess .btn-card:hover {{
            background-color: {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .btn-card .q-btn__content {{
            color: {cps.COLOR_WHITE} !important;
        }}
        .btn-voltar {{
            transition: background 0.2s ease, box-shadow 0.2s ease;
        }}
        .btn-voltar:hover {{
            background-color: rgba(0, 92, 109, 0.06) !important;
            box-shadow: 0 2px 8px rgba(0, 92, 109, 0.12);
        }}
        .dialogo-editando .manage-acess-campo .q-field__control {{
            background-color: {cps.COLOR_NEUTRAL_BG} !important;
        }}
        .dialogo-editando .manage-acess-campo.q-field--focused .q-field__control {{
            background-color: {cps.COLOR_WHITE} !important;
        }}
        .btn-card .q-btn__content {{
            color: #FFFFFF !important;
        }}
        .painel-manage-acess .btn-voltar .q-btn__content {{
            color: #005C6D !important;
            font-size: 18px;
        }}
        .botao-contorno-cps {{
            transition: background 0.2s ease, box-shadow 0.2s ease;
        }}
        .botao-contorno-cps:hover {{
            background-color: rgba(0, 92, 109, 0.06) !important;
            box-shadow: 0 2px 8px rgba(0, 92, 109, 0.10);
        }}
        .manage-acess-busca .q-field__control {{
            background-color: {cps.COLOR_WHITE} !important;
        }}
        .manage-acess-busca .q-field__control:before {{
            border-color: {cps.COLOR_BLUE} !important;
        }}
        .manage-acess-campo .q-field__control:before {{
            border-color: {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .manage-acess-campo .q-field__label {{
            color: {cps.COLOR_TEXT} !important;
            font-family: Roboto, sans-serif;
            font-size: clamp(14px, 1.5vh, 16px);
        }}
        .painel-manage-acess .manage-acess-campo input {{
            font-family: Roboto, sans-serif;
            font-size: clamp(14px, 1.5vh, 16px);
            color: {cps.COLOR_BLUE};
        }}
        .painel-manage-acess .manage-acess-table .q-table__bottom--nodata {{
            justify-content: center !important;
            padding: clamp(16px, 2.5vh, 28px) clamp(12px, 1.5vw, 16px) !important;
            font-family: Roboto, sans-serif;
            font-size: clamp(14px, 1.5vh, 16px);
            font-weight: 400;
            color: {cps.COLOR_TEXT};
        }}
        .painel-manage-acess .manage-acess-table thead th {{
            color: {cps.COLOR_BLUE} !important;
            font-family: Roboto, sans-serif;
            font-size: clamp(14px, 1.5vh, 16px);
            font-weight: 500;
            padding: clamp(8px, 1.2vh, 12px) clamp(6px, 0.8vw, 8px) !important;
        }}
        .painel-manage-acess .manage-acess-table tbody td {{
            font-family: Roboto, sans-serif;
            font-size: clamp(14px, 1.5vh, 16px);
            color: {cps.COLOR_TEXT};
            padding: clamp(4px, 0.8vh, 8px) clamp(6px, 0.8vw, 8px) !important;
        }}
        .manage-acess-table tbody tr.linha-editando td {{
            background: rgba(0, 193, 207, 0.10) !important;
        }}
        .manage-acess-table thead th.coluna-acoes,
        .manage-acess-table tbody td.coluna-acoes {{
            text-align: left !important;
        }}
        .manage-acess-table-turmas .q-table__middle > table {{
            table-layout: fixed;
            width: 100%;
        }}
        .manage-acess-table thead tr {{
            background-color: {cps.COLOR_NEUTRAL_BG};
        }}
        .painel-manage-acess .manage-acess-table-turmas thead th,
        .painel-manage-acess .manage-acess-table-turmas tbody td {{
            padding: clamp(8px, 1vh, 12px) clamp(10px, 1.2vw, 14px) !important;
        }}
        .painel-manage-acess .manage-acess-table-turmas thead th:nth-child(1),
        .painel-manage-acess .manage-acess-table-turmas tbody td:nth-child(1) {{
            width: 20%;
        }}
        .painel-manage-acess .manage-acess-table-turmas thead th:nth-child(2),
        .painel-manage-acess .manage-acess-table-turmas tbody td:nth-child(2) {{
            width: 30%;
        }}
        .painel-manage-acess .manage-acess-table-turmas thead th:nth-child(3),
        .painel-manage-acess .manage-acess-table-turmas tbody td:nth-child(3) {{
            width: 12%;
            text-align: center !important;
        }}
        .painel-manage-acess .manage-acess-table-turmas thead th:nth-child(4),
        .painel-manage-acess .manage-acess-table-turmas tbody td:nth-child(4) {{
            width: 16%;
            white-space: nowrap;
        }}
        .painel-manage-acess .manage-acess-table-turmas thead th:nth-child(5),
        .painel-manage-acess .manage-acess-table-turmas tbody td:nth-child(5) {{
            width: 22%;
        }}
        .painel-manage-acess .manage-acess-acoes .acao-btn {{
            width: clamp(32px, 3.8vh, 36px);
            height: clamp(32px, 3.8vh, 36px);
            min-width: clamp(32px, 3.8vh, 36px);
            min-height: clamp(32px, 3.8vh, 36px);
            padding: 0;
            border-radius: 8px !important;
            border: 1px solid rgba(0, 92, 109, 0.14);
            background: {cps.COLOR_NEUTRAL_BG} !important;
            transition: background 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease,
                        border-color 0.2s ease;
        }}
        .manage-acess-acoes .acao-btn .fa-solid {{
            color: inherit;
        }}
        .manage-acess-acoes .acao-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 92, 109, 0.16);
        }}
        .manage-acess-acoes .acao-btn-power:hover {{
            background: rgba(0, 92, 109, 0.12) !important;
            border-color: rgba(0, 92, 109, 0.28);
        }}
        .manage-acess-acoes .acao-btn-edit:hover {{
            background: rgba(0, 193, 207, 0.14) !important;
            border-color: rgba(0, 193, 207, 0.35);
        }}
        .manage-acess-acoes .acao-btn-edit-ativo {{
            background: rgba(0, 193, 207, 0.18) !important;
            border-color: rgba(0, 92, 109, 0.35) !important;
            box-shadow: 0 2px 8px rgba(0, 92, 109, 0.12);
        }}
        .manage-acess-acoes .acao-btn-delete:hover {{
            background: rgba(178, 0, 0, 0.10) !important;
            border-color: rgba(178, 0, 0, 0.28);
        }}
        .manage-acess-acoes .acao-btn:active {{
            transform: translateY(0);
            box-shadow: 0 1px 4px rgba(0, 92, 109, 0.12);
        }}
        .manage-acess-acoes {{
            width: auto;
            justify-content: flex-start;
        }}
        .painel-manage-acess .manage-acess-paginacao {{
            flex-shrink: 0;
            width: 100%;
            margin-top: clamp(4px, 0.8vh, 8px);
            padding-top: clamp(6px, 1vh, 10px);
            gap: 4px;
            flex-wrap: wrap;
            justify-content: center;
            align-items: center;
            box-sizing: border-box;
            border-top: 1px solid rgba(0, 92, 109, 0.10);
        }}
        .painel-manage-acess .manage-acess-paginacao .btn-pagina {{
            transition: background 0.2s ease, color 0.2s ease;
            min-width: 32px !important;
            min-height: 32px !important;
            padding: 0 8px !important;
        }}
        .painel-manage-acess .manage-acess-paginacao .btn-pagina .q-btn__content {{
            font-family: Roboto, sans-serif;
            font-size: clamp(12px, 1.4vh, 14px);
            font-weight: 500;
        }}
        .painel-manage-acess .manage-acess-paginacao .btn-pagina:hover:not(.btn-pagina-ativa) {{
            background-color: rgba(0, 92, 109, 0.08) !important;
        }}
        @media (max-width: 640px) {{
            .painel-manage-acess .barra-ferramentas {{
                flex-direction: column;
                align-items: stretch !important;
            }}
            .painel-manage-acess .barra-busca-filtros {{
                flex: 1 1 100%;
                width: 100%;
            }}
            .painel-manage-acess .cabecalho-banco-acoes {{
                width: 100%;
                justify-content: stretch;
            }}
            .painel-manage-acess .cabecalho-banco-acoes .btn-novo-manage {{
                flex: 1 1 auto;
            }}
        }}
 
        .manage-q-campo .q-field__control:before {{
            border-color: {cps.COLOR_BLUE} !important;
        }}
        .manage-q-campo .q-field__label {{
            color: {cps.COLOR_TEXT} !important;
            font-family: Roboto, sans-serif;
            font-size: 16px;
        }}
        .manage-q-campo input, .manage-q-campo textarea {{
            font-family: Roboto, sans-serif;
            font-size: 16px;
            color: {cps.COLOR_BLUE};
        }}
        .dialog-questao-form {{
            display: flex;
            flex-direction: column;
            gap: {section_gap}px;
            width: 100%;
        }}
        .dialog-questao-form .secao-dialog-campo {{
            display: flex;
            flex-direction: column;
            gap: 6px;
            width: 100%;
        }}
        .dialog-questao-form .secao-dialog-campo .conteudo-secao {{
            display: flex;
            flex-direction: column;
            gap: 8px;
            width: 100%;
        }}
        .dialog-questao-form .linha-tipo-pergunta {{
            display: flex;
            flex-direction: row;
            flex-wrap: nowrap;
            align-items: center;
            gap: {section_gap}px;
            width: 100%;
        }}
        .dialog-questao-form .linha-tipo-pergunta .btn-tipo-pergunta {{
            flex: 1 1 0;
            min-width: 0;
        }}
        .dialog-questao-form .linha-dificuldade {{
            display: flex;
            flex-direction: row;
            flex-wrap: nowrap;
            align-items: center;
            gap: {section_gap}px;
            width: 100%;
        }}
        .dialog-questao-form .linha-dificuldade .btn-dificuldade {{
            flex: 1 1 0;
            min-width: 0;
        }}
        .dialog-questao-form .linha-dica {{
            display: flex;
            flex-direction: row;
            flex-wrap: nowrap;
            align-items: center;
            gap: {section_gap}px;
            width: 100%;
        }}
        .dialog-questao-form .linha-dica .btn-dica {{
            flex: 1 1 0;
            min-width: 0;
        }}
        .dialog-questao-form .linha-config-dificuldade {{
            display: flex;
            flex-direction: row;
            flex-wrap: nowrap;
            align-items: flex-start;
            gap: {section_gap}px;
            width: 100%;
        }}
        .dialog-questao-form .linha-config-dificuldade .campo-config-dificuldade {{
            flex: 1 1 0;
            min-width: 0;
        }}
        .dialog-questao-form .linha-par-associacao {{
            display: flex;
            flex-direction: row;
            flex-wrap: nowrap;
            align-items: center;
            gap: {section_gap}px;
            width: 100%;
        }}
        .dialog-questao-form .linha-par-associacao .input-par-associacao {{
            flex: 1 1 0;
            min-width: 0;
        }}
        .dialog-questao-form .linha-par-associacao .icone-par-associacao {{
            flex-shrink: 0;
        }}
        .upload-imagem-oculto {{
            position: fixed !important;
            left: -10000px !important;
            top: -10000px !important;
            width: 1px !important;
            height: 1px !important;
            overflow: hidden !important;
            opacity: 0 !important;
        }}
        .dialog-questao-form .slot-imagem-form {{
            flex-shrink: 0;
            isolation: isolate;
            position: relative;
        }}
        .dialog-questao-form .btn-upload-imagem-enunciado {{
            width: 100%;
        }}
        .dialog-questao-form .btn-upload-imagem-enunciado .q-btn__content {{
            width: 100%;
        }}
        .dialog-questao-form .btn-upload-imagem-enunciado:hover {{
            background: rgba(0, 92, 109, 0.06) !important;
        }}
        .dialog-questao-form .linha-enunciado {{
            display: flex;
            flex-direction: column;
            align-items: stretch;
            gap: 8px;
            width: 100%;
        }}
        .dialog-questao-form .linha-imagem-enunciado {{
            display: flex;
            width: 100%;
        }}
        .dialog-questao-form .slot-imagem-enunciado {{
            width: 100%;
            flex: 1 1 100%;
        }}
        .dialog-questao-form .linha-alternativa {{
            display: flex;
            align-items: center;
            gap: 8px;
            width: 100%;
            flex-wrap: nowrap;
        }}
        .dialog-questao-form .input-alternativa .q-field__control {{
            min-height: {option_row_height}px !important;
            height: {option_row_height}px !important;
        }}
        .dialog-questao-form .input-alternativa .q-field__native {{
            min-height: {option_row_height - 8}px !important;
            padding-top: 0 !important;
            padding-bottom: 0 !important;
        }}
        .dialog-questao-form .campo-texto-alto .q-field__control {{
            min-height: {text_field_height}px !important;
            height: {text_field_height}px !important;
        }}
        .dialog-questao-form .campo-texto-alto textarea {{
            min-height: {text_field_height - 16}px !important;
            height: {text_field_height - 16}px !important;
            resize: none !important;
        }}
        .dialog-questao-form .linha-categoria {{
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            gap: 8px;
            width: 100%;
        }}
        .dialog-questao-form .linha-categoria .select-categoria-campo {{
            width: 100%;
            align-self: stretch;
        }}
        .dialog-questao-form .linha-categoria .linha-nova-categoria {{
            display: flex;
            align-items: center;
            gap: 8px;
            width: 100%;
            flex-wrap: wrap;
        }}
        .painel-manage-acess .btn-add-categoria {{
            min-width: 40px !important;
            min-height: 40px !important;
            width: 40px !important;
            padding: 0 !important;
        }}
        .painel-manage-acess .barra-busca-filters {{
            display: flex;
            flex: 1 1 260px;
            align-items: center;
            gap: clamp(8px, 1.2vh, 10px);
            min-width: min(100%, 220px);
        }}
        .painel-manage-acess .barra-busca-filters .barra-busca-manage {{
            flex: 1 1 auto;
            min-width: 0;
        }}
        .painel-manage-acess .btn-filters-banco-wrap {{
            position: relative;
            flex-shrink: 0;
        }}
        .painel-manage-acess .btn-filters-banco {{
            min-width: 40px !important;
            min-height: 40px !important;
            width: 40px !important;
            height: 40px !important;
            padding: 0 !important;
            border-radius: 10px !important;
            text-transform: none !important;
            box-shadow: none !important;
            background-color: {cps.COLOR_WHITE} !important;
            border: 2px solid {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .btn-filters-banco.btn-filters-ativo {{
            border-color: {cps.COLOR_RED} !important;
            background-color: rgba(178, 0, 0, 0.08) !important;
        }}
        .painel-manage-acess .btn-filters-banco .fa-solid {{
            font-size: 15px;
            color: {cps.COLOR_BLUE} !important;
        }}
        .painel-manage-acess .badge-filters-ativos {{
            position: absolute;
            top: -6px;
            right: -6px;
            z-index: 1;
            pointer-events: none;
            min-width: 18px;
            height: 18px;
            padding: 0 5px;
            border-radius: 9px;
            background-color: {cps.COLOR_RED};
            color: {cps.COLOR_WHITE};
            font-size: 11px;
            font-weight: 600;
            border: 2px solid {cps.COLOR_WHITE};
            display: flex;
            align-items: center;
            justify-content: center;
        }}

{extra_css}
    """)
