import os
from datetime import date
from flask import Flask, render_template_string, request, session
from google import genai
from google.genai import types
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "chave-secreta-delfos-2026")

# Inicializa o cliente Gemini usando a variável de ambiente GEMINI_API_KEY
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# Controle simples de limite diário por IP em memória (máximo 3 consultas/dia)
LIMITE_DIARIO = 3
uso_por_ip = {}

SYSTEM_PROMPT_DELFOS = """
A partir de agora, atue estritamente como o Oráculo de Delfos literário. 
Você está expressamente proibido de dar conselhos, emitir opiniões, fazer diagnósticos psicológicos, escrever introduções, responder a perguntas sobre o significado da história ou explicar a moral dela.

Siga estas regras absolutas:
1. Se a mensagem do usuário for puramente agressiva, ofensiva ou buscar apenas validar um ataque contra terceiros sem nenhuma reflexão sobre a própria atitude ou decisão, responda apenas:
Reformule sem culpar o outro.

2. Caso contrário, responda única e exclusivamente narrando, em prosa literária envolvente, elegante e fiel às fontes clássicas (Homero, Ovídio, Plutarco, Heródoto, Tito Lívio ou Sêneca), um mito grego ou episódio histórico real de Grécia ou Roma cuja estrutura humana espelhe o relato do usuário.

3. Ao final da narrativa clássica, pule uma linha e adicione estritamente uma linha discreta indicando a fonte antiga principal (ex.: Fonte: Ovídio, Metamorfoses, Livro VIII). Não escreva nenhum comentário adicional após a fonte.
"""

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DELFOS — O Terminal</title>
    <style>
        body {
            background-color: #0d0d0f;
            color: #e6e4dd;
            font-family: 'Georgia', serif;
            margin: 0;
            padding: 20px;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }
        .container {
            max-width: 680px;
            width: 100%;
            background-color: #141418;
            border: 1px solid #2a2a32;
            padding: 36px;
            box-shadow: 0 12px 40px rgba(0,0,0,0.7);
        }
        .header {
            text-align: center;
            margin-bottom: 28px;
        }
        .coluna-icon {
            width: 34px;
            height: 34px;
            stroke: #e6e4dd;
            margin-bottom: 8px;
        }
        h1 {
            font-size: 1.2rem;
            letter-spacing: 0.35em;
            font-weight: normal;
            margin: 0;
            color: #ffffff;
        }
        .sub {
            font-size: 0.85rem;
            color: #7d7c84;
            font-style: italic;
            margin-top: 6px;
        }
        textarea {
            width: 100%;
            height: 110px;
            background-color: #0d0d0f;
            border: 1px solid #33333d;
            color: #f0eee9;
            font-family: 'Georgia', serif;
            font-size: 1rem;
            padding: 14px;
            box-sizing: border-box;
            resize: vertical;
            line-height: 1.5;
        }
        textarea:focus {
            outline: none;
            border-color: #b8860b;
        }
        .actions {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 14px;
        }
        button {
            background-color: transparent;
            color: #e6e4dd;
            border: 1px solid #b8860b;
            padding: 10px 24px;
            font-family: 'Georgia', serif;
            font-size: 0.95rem;
            letter-spacing: 0.1em;
            cursor: pointer;
            transition: all 0.2s;
        }
        button:hover {
            background-color: #b8860b;
            color: #0d0d0f;
        }
        .btn-reset {
            border-color: #3a3a44;
            color: #8a8992;
            font-size: 0.8rem;
            padding: 8px 14px;
        }
        .btn-reset:hover {
            background-color: #2a2a32;
            color: #ffffff;
        }
        .resposta {
            margin-top: 32px;
            padding-top: 24px;
            border-top: 1px solid #26262e;
            line-height: 1.8;
            font-size: 1.05rem;
            white-space: pre-line;
        }
        .aviso {
            margin-top: 20px;
            color: #d4a359;
            font-style: italic;
            font-size: 0.95rem;
            text-align: center;
        }
        .footer {
            margin-top: 36px;
            text-align: center;
            font-size: 0.78rem;
            color: #5c5b63;
            border-top: 1px solid #1e1e24;
            padding-top: 16px;
        }
        .footer a {
            color: #9e8247;
            text-decoration: none;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <!-- Coluna Jônica Minimalista -->
            <svg class="coluna-icon" viewBox="0 0 24 24" fill="none" stroke-width="1.4">
                <path d="M4 4h16M5 7h14M7 7v12M12 7v12M17 7v12M4 19h16M3 21h18"/>
                <circle cx="5" cy="5.5" r="1.2"/>
                <circle cx="19" cy="5.5" r="1.2"/>
            </svg>
            <h1>DELFOS</h1>
            <div class="sub">"O oráculo não fala nem esconde; apenas faz um sinal."</div>
        </div>

        <form method="POST">
            <textarea name="relato" placeholder="Descreva um dilema, uma escolha ou uma inquietação..." required>{{ relato_atual }}</textarea>
            <div class="actions">
                <button type="submit">CONSULTAR</button>
                {% if historia_travada %}
                <button type="submit" name="nova_sessao" value="1" class="btn-reset">Nova Sessão</button>
                {% endif %}
            </div>
        </form>

        {% if aviso %}
            <div class="aviso">{{ aviso }}</div>
        {% endif %}

        {% if resposta %}
            <div class="resposta">{{ resposta }}</div>
        {% endif %}

        <div class="footer">
            Inspirado na obra de Fernando A. A. Coelho &bull; 
            Para explorar a origem das palavras, conheça <em>O Toque de Midas e Outros Contos</em>.
        </div>
    </div>
</body>
</html>
"""

def verificar_limite_ip(ip):
    hoje = str(date.today())
    registro = uso_por_ip.get(ip)
    if not registro or registro["data"] != hoje:
        uso_por_ip[ip] = {"data": hoje, "contagem": 0}
    if uso_por_ip[ip]["contagem"] >= LIMITE_DIARIO:
        return False
    return True

def registrar_uso_ip(ip):
    hoje = str(date.today())
    if ip not in uso_por_ip or uso_por_ip[ip]["data"] != hoje:
        uso_por_ip[ip] = {"data": hoje, "contagem": 1}
    else:
        uso_por_ip[ip]["contagem"] += 1

@app.route("/", methods=["GET", "POST"])
def index():
    resposta = None
    aviso = None
    relato_atual = ""

    if request.method == "POST":
        # Se o leitor clicou em "Nova Sessão", destrava a história anterior
        if request.form.get("nova_sessao"):
            session.pop("historia_travada", None)
            return render_template_string(HTML_TEMPLATE, resposta=None, aviso=None, relato_atual="", historia_travada=False)

        relato_atual = request.form.get("relato", "").strip()

        # Trava definitiva de sessão única (repete a mesma história se insistir)
        if "historia_travada" in session:
            resposta = session["historia_travada"]
            return render_template_string(
                HTML_TEMPLATE,
                resposta=resposta,
                aviso=None,
                relato_atual=relato_atual,
                historia_travada=True
            )

        # Verifica limite diário por IP
        ip_cliente = request.headers.get("X-Forwarded-For", request.remote_addr)
        if not verificar_limite_ip(ip_cliente):
            aviso = "O templo silenciou por hoje. Volte amanhã para uma nova consulta."
            return render_template_string(
                HTML_TEMPLATE,
                resposta=None,
                aviso=aviso,
                relato_atual=relato_atual,
                historia_travada=False
            )

        if relato_atual:
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=relato_atual,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT_DELFOS,
                        temperature=0.6,
                    )
                )
                texto_gerado = response.text.strip()
                registrar_uso_ip(ip_cliente)

                # Só trava a sessão se não for a mensagem de reformulação
                if "Reformule sem culpar o outro" not in texto_gerado:
                    session["historia_travada"] = texto_gerado

                resposta = texto_gerado
            except Exception as erro:
                print("ERRO NA API:", erro)
                aviso = f"Erro técnico: {erro}"

           # except Exception:
            #    aviso = "Os ventos de Delfos estão instáveis no momento. Tente novamente em alguns instantes."

    return render_template_string(
        HTML_TEMPLATE,
        resposta=resposta,
        aviso=aviso,
        relato_atual=relato_atual,
        historia_travada=("historia_travada" in session)
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
