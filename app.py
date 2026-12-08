import sys
import subprocess
import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

# se rodar com o play do VS Code (python app.py), abre pelo streamlit
if get_script_run_ctx(suppress_warning=True) is None:
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", __file__])
    except KeyboardInterrupt:
        print("Programa encerrado.")
    sys.exit()

from src.analisador import listar_arquivos, analisar_arquivo, ANALISADORES, LIMITE_ARQUIVOS
from src.gerador_ia import gerar_documentacao, chave_configurada

st.set_page_config(page_title="Gerador de Documentação", layout="wide")

st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; }
    div[data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.08);
        border-radius: 12px;
        padding: 14px 18px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

ROTULOS = {
    "imports": "Imports",
    "funcoes": "Funções",
    "classes": "Classes",
    "tags": "Tags",
    "ids": "IDs",
    "seletores": "Seletores",
    "propriedades": "Propriedades",
}

if "resultados" not in st.session_state:
    st.session_state.resultados = []
if "documentacao" not in st.session_state:
    st.session_state.documentacao = ""


with st.sidebar:
    st.header("Como usar")
    st.write("1. Digite o caminho de um arquivo ou pasta.")
    st.write("2. Clique em **Analisar**.")
    st.write("3. Clique em **Gerar documentação** para a IA escrever o texto.")

    st.divider()
    st.write("Extensões aceitas: " + ", ".join(f"`{e}`" for e in ANALISADORES))

    if chave_configurada():
        st.divider()
        st.success("Chave do Gemini encontrada.")


st.title("Gerador Inteligente de Documentação")
st.write("Analise arquivos Python, JavaScript, HTML e CSS e gere a documentação do projeto com a ajuda do Gemini.")

entrada = st.text_input(
    "Caminho de um arquivo ou pasta",
    placeholder="Para testar, use: exemplos",
    help="Para testar, digite exemplos. Rodando no seu computador, cole o caminho completo de um arquivo ou pasta.",
)

if st.button("Analisar", type="primary"):
    caminho = entrada.strip().strip("\"'")

    arquivos, erro = listar_arquivos(caminho)
    st.session_state.documentacao = ""

    if erro:
        st.error(erro)
        st.session_state.resultados = []
    else:
        with st.spinner("Analisando os arquivos..."):
            st.session_state.resultados = [analisar_arquivo(a) for a in arquivos]

        if len(arquivos) >= LIMITE_ARQUIVOS:
            st.warning(f"A pasta tem muitos arquivos, analisei só os primeiros {LIMITE_ARQUIVOS}.")

resultados = st.session_state.resultados

if resultados:
    total_linhas = sum(r.get("linhas", 0) for r in resultados)
    total_funcoes = sum(len(r.get("funcoes", [])) for r in resultados)
    com_erro = sum(1 for r in resultados if "erro" in r)

    coluna1, coluna2, coluna3, coluna4 = st.columns(4)
    coluna1.metric("Arquivos", len(resultados))
    coluna2.metric("Linhas", total_linhas)
    coluna3.metric("Funções", total_funcoes)
    coluna4.metric("Com erro", com_erro)

    st.subheader("Resultado da análise")

    for resultado in resultados:
        with st.expander(resultado["arquivo"]):
            st.caption(resultado["caminho"])

            if "erro" in resultado:
                st.error(resultado["erro"])
                continue

            if resultado.get("aviso"):
                st.warning(resultado["aviso"])
            if resultado.get("titulo"):
                st.write(f"**Título da página:** {resultado['titulo']}")

            for chave, rotulo in ROTULOS.items():
                if chave in resultado:
                    itens = resultado[chave]
                    texto = ", ".join(f"`{i}`" for i in itens) if itens else "nenhum"
                    st.markdown(f"**{rotulo}:** {texto}")

    st.subheader("Documentação com IA")

    if not chave_configurada():
        st.info("Para gerar a documentação, configure a chave do Gemini no arquivo .env (veja o README).")
    else:
        st.caption("Ao gerar, o código dos arquivos é enviado para o Gemini. Senhas e chaves que o programa reconhecer são removidas antes.")

        if st.button("Gerar documentação"):
            with st.spinner("O Gemini está escrevendo a documentação..."):
                texto, erro = gerar_documentacao(resultados)

            if erro:
                st.error(erro)
            else:
                st.session_state.documentacao = texto

    if st.session_state.documentacao:
        st.markdown(st.session_state.documentacao)
        st.download_button(
            "Baixar documentação (.md)",
            st.session_state.documentacao,
            file_name="documentacao.md",
            mime="text/markdown",
        )
