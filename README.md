# Gerador Inteligente de Documentação

Fiz esse projeto para facilitar a vida de quem precisa documentar um código e não quer ler arquivo por arquivo. Você diz onde está o arquivo ou a pasta, o programa analisa tudo e depois pede para o Gemini, a IA do Google, escrever a documentação.

## O que ele faz

O programa lê arquivos `.py`, `.js`, `.html` e `.css` e mostra o que encontrou em cada um:

- Python: os imports, as funções (com os parâmetros) e as classes.
- JavaScript: os imports, as funções, os métodos e as classes.
- HTML: o título da página, as tags, os ids e as classes.
- CSS: os seletores e as propriedades.

Se você passar uma pasta, ele analisa todos os arquivos que estão dentro dela, menos o que não interessa, como `venv`, `node_modules` e `__pycache__`. No fim aparece um resumo com a quantidade de arquivos, linhas e funções.

Com a análise pronta, dá para clicar em **Gerar documentação**. O Gemini lê a análise e um pedaço do código de cada arquivo e escreve um texto em Markdown, que pode ser baixado.

## Como o projeto está organizado

```
gerador_documentacao/
├── README.md
├── requirements.txt
├── .env              (só no seu computador, você cria a partir do .env.example)
├── .env.example
├── .gitignore
├── app.py
├── src/
│   ├── __init__.py
│   ├── analisador.py
│   └── gerador_ia.py
├── exemplos/
│   ├── calculadora.py
│   ├── index.html
│   ├── style.css
│   └── app.js
└── .streamlit/
    └── config.toml
```

O `app.py` fica na raiz e é por ele que o programa começa. Ele cuida só da tela, feita com Streamlit, e o começo dele é o que faz o botão de play do VS Code abrir o programa sozinho. Dentro da pasta `src` ficam as partes que fazem o trabalho: o `analisador.py` tem as funções que analisam cada tipo de arquivo, e o `gerador_ia.py` é quem conversa com o Gemini. Na pasta `exemplos` deixei alguns arquivos para testar, e na `.streamlit` fica só a cor do tema.

## Como rodar

Primeiro instale as bibliotecas:

```
python -m pip install -r requirements.txt
```

Depois crie a sua chave do Gemini em https://aistudio.google.com/apikey, copie o `.env.example` com o nome `.env` e cole a chave depois do sinal de igual, sem espaços:

```
GEMINI_API_KEY=sua_chave_aqui
```

Para abrir o programa, dê play no `app.py` pelo VS Code ou rode:

```
python -m streamlit run app.py
```

Na tela, cole o caminho da pasta `exemplos` e clique em **Analisar** para ver funcionando. Se você mudar o `.env` com o programa aberto, não precisa reiniciar: é só clicar de novo.

## Cuidados com a chave do Gemini

A chave fica só no arquivo `.env`, e nunca dentro do código. Esse arquivo está no `.gitignore`, então o Git não envia ele para o GitHub. As mensagens de erro do programa também escondem a chave, caso ela apareça no texto.

Tem um detalhe importante: o `.gitignore` só funciona quando o envio é feito pelo Git, no terminal ou pelo VS Code. Se você mandar os arquivos arrastando pelo site do GitHub, ele não é respeitado e o `.env` iria junto. Nesse caso, selecione os arquivos um por um e deixe o `.env` de fora.

Antes de mandar o projeto compactado para alguém, como um professor, apague a chave de dentro do `.env` (ou nem inclua o arquivo). E depois de enviar para o GitHub, abra o repositório e confira se o `.env` não aparece na lista de arquivos.

Se a chave vazar, entre no Google AI Studio, gere outra e apague a antiga. Quem baixar o projeto do GitHub não vai receber o `.env`, então precisa criar um arquivo com esse nome a partir do `.env.example`.

Para gerar a documentação, o código dos arquivos é enviado para o Gemini. O programa troca por `[REMOVIDO]` os trechos que parecem senha ou chave (como `api_key = "..."` ou chaves que começam com `AIza` e `sk-`), mas essa checagem não pega tudo. Por isso não use o programa com código confidencial.

## O que ainda não faz bem

- A biblioteca que lê o JavaScript é antiga e não entende sintaxe muito nova, como o `?.`. Quando isso acontece o programa faz uma análise mais simples e avisa na tela.
- Para a IA vão no máximo 4000 caracteres de cada arquivo e 60000 no total. Em projetos grandes a documentação fica mais resumida.
- Para gerar a documentação é preciso ter internet e respeitar a cota gratuita da API. Se o nome do modelo mudar, dá para trocar com `GEMINI_MODELO=` no `.env`.
