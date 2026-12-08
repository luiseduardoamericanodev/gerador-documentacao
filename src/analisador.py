from pathlib import Path
import ast
import os
import re
import esprima
from html.parser import HTMLParser


PASTAS_IGNORADAS = {".git", "venv", ".venv", "node_modules", "__pycache__", ".streamlit", ".idea", ".vscode"}

LIMITE_ARQUIVOS = 100


def ler_arquivo(caminho):
    try:
        dados = Path(caminho).read_bytes()
    except OSError as problema:
        return None, f"Não foi possível ler o arquivo: {problema}"

    # arquivos salvos no Windows às vezes não são UTF-8
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(codificacao), None
        except UnicodeDecodeError:
            pass

    return None, "Não foi possível ler o arquivo: a codificação não é reconhecida."


def listar_parametros(argumentos):
    nomes = [arg.arg for arg in argumentos.posonlyargs + argumentos.args]

    if argumentos.vararg:
        nomes.append("*" + argumentos.vararg.arg)

    nomes += [arg.arg for arg in argumentos.kwonlyargs]

    if argumentos.kwarg:
        nomes.append("**" + argumentos.kwarg.arg)

    return nomes


def analisar_python(caminho):
    caminho = Path(caminho)
    conteudo, problema = ler_arquivo(caminho)

    if problema:
        return {"arquivo": caminho.name, "erro": problema}

    try:
        arvore = ast.parse(conteudo)
    except (SyntaxError, ValueError) as problema:
        return {"arquivo": caminho.name, "erro": f"Erro de sintaxe: {problema}"}

    imports = []
    funcoes = []
    classes = []

    for elemento in ast.walk(arvore):

        if isinstance(elemento, ast.Import):
            for modulo in elemento.names:
                imports.append(modulo.name)

        elif isinstance(elemento, ast.ImportFrom):
            imports.append("." * elemento.level + (elemento.module or ""))

        elif isinstance(elemento, (ast.FunctionDef, ast.AsyncFunctionDef)):
            parametros = listar_parametros(elemento.args)
            funcoes.append(f"{elemento.name}({', '.join(parametros)})")

        elif isinstance(elemento, ast.ClassDef):
            classes.append(elemento.name)

    return {
        "arquivo": caminho.name,
        "linhas": len(conteudo.splitlines()),
        "imports": sorted(set(imports)),
        "funcoes": funcoes,
        "classes": classes,
    }


def nome_do_no(no):
    if not isinstance(no, dict):
        return None

    nome = no.get("name") or no.get("value")
    return str(nome) if nome else None


def analisar_js_com_esprima(conteudo):
    arvore = None
    for tentativa in (esprima.parseModule, esprima.parseScript):
        try:
            arvore = tentativa(conteudo).toDict()
            break
        except Exception:
            continue

    if arvore is None:
        return None

    imports = []
    funcoes = []
    classes = []

    # uso uma pilha em vez de recursão para não estourar em arquivos grandes
    pilha = [arvore]
    while pilha:
        elemento = pilha.pop()

        if isinstance(elemento, list):
            pilha.extend(reversed(elemento))
            continue

        if not isinstance(elemento, dict):
            continue

        tipo = elemento.get("type")

        if tipo == "ImportDeclaration":
            imports.append(elemento["source"]["value"])

        elif tipo == "FunctionDeclaration":
            nome = nome_do_no(elemento.get("id"))
            if nome:
                funcoes.append(nome)

        elif tipo == "ClassDeclaration":
            nome = nome_do_no(elemento.get("id"))
            if nome:
                classes.append(nome)

        elif tipo == "MethodDefinition":
            nome = nome_do_no(elemento.get("key"))
            if nome:
                funcoes.append(nome)

        elif tipo == "VariableDeclarator":
            inicializador = elemento.get("init")
            nome = nome_do_no(elemento.get("id"))
            if nome and isinstance(inicializador, dict):
                if inicializador.get("type") in ("ArrowFunctionExpression", "FunctionExpression"):
                    funcoes.append(nome)

        filhos = [v for v in elemento.values() if isinstance(v, (dict, list))]
        pilha.extend(reversed(filhos))

    return imports, funcoes, classes


def analisar_js_simplificado(conteudo):
    imports = re.findall(r"^\s*import\s+[^;]*?\sfrom\s+['\"]([^'\"]+)['\"]", conteudo, flags=re.MULTILINE)
    funcoes = re.findall(r"\bfunction\s*\*?\s*(\w+)\s*\(", conteudo)
    funcoes += re.findall(r"\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>", conteudo)
    classes = re.findall(r"^\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)", conteudo, flags=re.MULTILINE)
    return imports, funcoes, classes


def analisar_javascript(caminho):
    caminho = Path(caminho)
    conteudo, problema = ler_arquivo(caminho)

    if problema:
        return {"arquivo": caminho.name, "erro": problema}

    aviso = None
    encontrado = analisar_js_com_esprima(conteudo)

    if encontrado is None:
        aviso = "Sintaxe moderna demais para o esprima, análise feita de forma simplificada."
        encontrado = analisar_js_simplificado(conteudo)

    imports, funcoes, classes = encontrado

    resultado = {
        "arquivo": caminho.name,
        "linhas": len(conteudo.splitlines()),
        "imports": list(dict.fromkeys(imports)),
        "funcoes": list(dict.fromkeys(funcoes)),
        "classes": list(dict.fromkeys(classes)),
    }
    if aviso:
        resultado["aviso"] = aviso
    return resultado


class EstruturaHTML(HTMLParser):

    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = []
        self.classes = []
        self.titulo = ""
        self.dentro_do_titulo = False

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)

        if tag == "title":
            self.dentro_do_titulo = True

        for atributo, valor in attrs:
            if atributo == "id" and valor:
                self.ids.append(valor)
            elif atributo == "class" and valor:
                self.classes.extend(valor.split())

    def handle_endtag(self, tag):
        if tag == "title":
            self.dentro_do_titulo = False

    def handle_data(self, dados):
        if self.dentro_do_titulo:
            self.titulo += dados


def analisar_html(caminho):
    caminho = Path(caminho)
    conteudo, problema = ler_arquivo(caminho)

    if problema:
        return {"arquivo": caminho.name, "erro": problema}

    analisador = EstruturaHTML()

    try:
        analisador.feed(conteudo)
        analisador.close()
    except Exception as problema:
        return {"arquivo": caminho.name, "erro": f"Erro ao analisar HTML: {problema}"}

    return {
        "arquivo": caminho.name,
        "linhas": len(conteudo.splitlines()),
        "titulo": analisador.titulo.strip(),
        "tags": sorted(set(analisador.tags)),
        "ids": sorted(set(analisador.ids)),
        "classes": sorted(set(analisador.classes)),
    }


def analisar_css(caminho):
    caminho = Path(caminho)
    conteudo, problema = ler_arquivo(caminho)

    if problema:
        return {"arquivo": caminho.name, "erro": problema}

    sem_comentarios = re.sub(r"/\*.*?\*/", "", conteudo, flags=re.DOTALL)

    # tira @import e @charset, senão eles grudam no seletor seguinte e ele some da lista
    sem_comentarios = re.sub(r"@[\w-]+[^{};]*;", "", sem_comentarios)

    seletores = re.findall(r"([^{}]+)\{", sem_comentarios)
    blocos = re.findall(r"\{([^{}]*)\}", sem_comentarios)

    propriedades = []
    for bloco in blocos:
        for linha in bloco.split(";"):
            if ":" in linha:
                nome = linha.split(":")[0].strip()
                if re.fullmatch(r"-{0,2}[\w-]+", nome):
                    propriedades.append(nome)

    seletores = [
        seletor.strip()
        for seletor in seletores
        if seletor.strip() and not seletor.strip().startswith("@")
    ]

    return {
        "arquivo": caminho.name,
        "linhas": len(conteudo.splitlines()),
        "seletores": sorted(set(seletores)),
        "propriedades": sorted(set(propriedades)),
    }


ANALISADORES = {
    ".py": analisar_python,
    ".js": analisar_javascript,
    ".html": analisar_html,
    ".css": analisar_css,
}


def analisar_arquivo(caminho):
    caminho = Path(caminho)
    resultado = ANALISADORES[caminho.suffix.lower()](caminho)
    resultado["caminho"] = str(caminho)
    return resultado


def listar_arquivos(entrada):
    if not entrada:
        return [], "Digite o caminho de um arquivo ou de uma pasta."

    try:
        caminho = Path(entrada).expanduser()
        existe = caminho.exists()
    except (OSError, ValueError):
        return [], "Esse caminho não é válido. Confira se digitou certo."

    if not existe:
        return [], "Caminho não encontrado. Confira se digitou certo."

    if caminho.is_file():
        if caminho.suffix.lower() in ANALISADORES:
            return [caminho], None
        return [], "Extensão não suportada. Use arquivos .py, .js, .html ou .css."

    arquivos = []

    # os.walk deixa eu pular venv e node_modules sem entrar neles (o rglob entrava e ficava lento)
    for pasta, subpastas, nomes in os.walk(caminho):
        subpastas[:] = sorted(p for p in subpastas if p not in PASTAS_IGNORADAS)

        for nome in sorted(nomes):
            arquivo = Path(pasta) / nome
            if arquivo.suffix.lower() in ANALISADORES:
                arquivos.append(arquivo)

        if len(arquivos) >= LIMITE_ARQUIVOS:
            break

    arquivos = arquivos[:LIMITE_ARQUIVOS]

    if not arquivos:
        return [], "Nenhum arquivo .py, .js, .html ou .css foi encontrado nessa pasta."

    return arquivos, None
