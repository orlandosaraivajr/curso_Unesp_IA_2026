"""Aplicação Flask do Corretor Automático de Exercícios.

Fluxo: upload dos 3 PDFs → avaliação automática → revisão pelo professor → download.
Os arquivos de cada correção ficam numa pasta temporária, excluída pelo botão
"Concluir" ou automaticamente após TEMPO_RETENCAO segundos.
"""

import json
import os
import re
import shutil
import tempfile
import time
import uuid
from pathlib import Path

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_file, url_for)

from corretor.anotador import anotar_pdf, calcular_totais, gerar_csv
from corretor.avaliador import Avaliador
from corretor.extracao import ErroExtracao
from corretor.llm import ClienteOpenRouter, ErroLLM, ia_configurada
from corretor.modelos import Avaliacao, formatar_nota
from corretor.pipeline import preparar
from corretor.segmentacao import ErroSegmentacao, extrair_niveis

CAMPOS = {
    "lista": "Lista de exercícios",
    "criterios": "Critérios de avaliação",
    "tarefas": "Tarefas entregues",
}
_RE_JOB = re.compile(r"^[0-9a-f]{32}$")


def create_app(config: dict = None, fabrica_cliente=None) -> Flask:
    """Cria a aplicação. `fabrica_cliente` permite injetar um cliente LLM simulado nos testes."""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY") or os.urandom(32),
        MAX_CONTENT_LENGTH=20 * 1024 * 1024,
        PASTA_TRABALHO=os.environ.get(
            "CORRETOR_PASTA_TRABALHO", os.path.join(tempfile.gettempdir(), "corretor_jobs")),
        TEMPO_RETENCAO=3600,
    )
    if config:
        app.config.update(config)
    fabrica_cliente = fabrica_cliente or ClienteOpenRouter.do_ambiente
    app.jinja_env.filters["nota"] = formatar_nota

    def pasta_job(job: str) -> Path:
        if not _RE_JOB.match(job):
            abort(404)
        pasta = Path(app.config["PASTA_TRABALHO"]) / job
        if not pasta.is_dir():
            abort(404)
        return pasta

    def carregar(job: str) -> dict:
        return json.loads((pasta_job(job) / "correcao.json").read_text(encoding="utf-8"))

    def salvar(job: str, dados: dict) -> None:
        (pasta_job(job) / "correcao.json").write_text(
            json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    @app.before_request
    def limpar_antigos():
        """LGPD: descarta correções antigas que não foram concluídas pelo professor."""
        raiz = Path(app.config["PASTA_TRABALHO"])
        if not raiz.is_dir():
            return
        limite = time.time() - app.config["TEMPO_RETENCAO"]
        for pasta in raiz.iterdir():
            if pasta.is_dir() and _RE_JOB.match(pasta.name) and pasta.stat().st_mtime < limite:
                shutil.rmtree(pasta, ignore_errors=True)

    @app.get("/")
    def index():
        return render_template("index.html", campos=CAMPOS, ia_ok=ia_configurada(),
                               modelo=os.environ.get("OPENROUTER_MODEL", ""))

    @app.post("/corrigir")
    def corrigir():
        arquivos = {}
        for campo, rotulo in CAMPOS.items():
            arq = request.files.get(campo)
            if arq is None or not arq.filename:
                flash(f"Envie o arquivo: {rotulo}.")
                return redirect(url_for("index"))
            if not arq.filename.lower().endswith(".pdf") or arq.stream.read(5) != b"%PDF-":
                flash(f"'{rotulo}' não é um PDF válido.")
                return redirect(url_for("index"))
            arq.stream.seek(0)
            arquivos[campo] = arq

        usar_ia = request.form.get("usar_ia") == "on"
        cliente = None
        if usar_ia:
            try:
                cliente = fabrica_cliente()
            except ErroLLM as exc:
                flash(f"IA indisponível: {exc} Use o modo sem IA ou configure o OpenRouter.")
                return redirect(url_for("index"))

        job = uuid.uuid4().hex
        pasta = Path(app.config["PASTA_TRABALHO"]) / job
        pasta.mkdir(parents=True)
        caminhos = {c: pasta / f"{c}.pdf" for c in CAMPOS}
        for campo, arq in arquivos.items():
            arq.save(caminhos[campo])

        try:
            entradas = preparar(caminhos["lista"], caminhos["criterios"], caminhos["tarefas"])
            avaliador = Avaliador(cliente)
            avaliacoes = avaliador.avaliar_todas(
                entradas.folhas, entradas.enunciados, entradas.criterios)
        except (ErroExtracao, ErroSegmentacao) as exc:
            shutil.rmtree(pasta, ignore_errors=True)
            flash(str(exc))
            return redirect(url_for("index"))

        # Enunciados e critérios não são mais necessários: apaga já.
        caminhos["lista"].unlink()
        caminhos["criterios"].unlink()

        salvar(job, {
            "modo": avaliador.modo,
            "niveis": {str(e): extrair_niveis(c) for e, c in entradas.criterios.items()},
            "codigos": {str(f.pagina): f.codigo for f in entradas.folhas},
            "avaliacoes": [a.to_dict() for a in avaliacoes],
        })
        return redirect(url_for("revisao", job=job))

    @app.get("/revisao/<job>")
    def revisao(job):
        dados = carregar(job)
        avaliacoes = [Avaliacao.from_dict(a) for a in dados["avaliacoes"]]
        return render_template("revisao.html", job=job, dados=dados, avaliacoes=avaliacoes)

    @app.post("/revisao/<job>")
    def confirmar(job):
        dados = carregar(job)
        novas = []
        for a in map(Avaliacao.from_dict, dados["avaliacoes"]):
            niveis = dados["niveis"][str(a.exercicio)]
            bruto = request.form.get(f"nota_{a.pagina}", "")
            nota = None
            if bruto != "":
                try:
                    nota = float(bruto)
                except ValueError:
                    abort(400)
                if nota not in niveis:
                    abort(400)
            justificativa = request.form.get(f"justificativa_{a.pagina}", a.justificativa).strip()
            if nota != a.nota or justificativa != a.justificativa:
                a.origem = "professor"
            a.nota, a.justificativa = nota, justificativa[:1000]
            a.precisa_revisao = nota is None
            novas.append(a)

        dados["avaliacoes"] = [a.to_dict() for a in novas]
        salvar(job, dados)
        pasta = pasta_job(job)
        anotar_pdf(pasta / "tarefas.pdf", novas, pasta / "tarefas_corrigidas.pdf", dados["modo"])
        (pasta / "notas.csv").write_text(gerar_csv(novas), encoding="utf-8-sig")
        return redirect(url_for("resultado", job=job))

    @app.get("/resultado/<job>")
    def resultado(job):
        dados = carregar(job)
        avaliacoes = [Avaliacao.from_dict(a) for a in dados["avaliacoes"]]
        if not (pasta_job(job) / "tarefas_corrigidas.pdf").exists():
            return redirect(url_for("revisao", job=job))
        return render_template("resultado.html", job=job, totais=calcular_totais(avaliacoes),
                               pendentes=sum(a.nota is None for a in avaliacoes))

    @app.get("/download/<job>/<tipo>")
    def download(job, tipo):
        nomes = {"pdf": "tarefas_corrigidas.pdf", "csv": "notas.csv"}
        if tipo not in nomes:
            abort(404)
        arquivo = pasta_job(job) / nomes[tipo]
        if not arquivo.exists():
            abort(404)
        return send_file(arquivo, as_attachment=True, download_name=nomes[tipo])

    @app.post("/excluir/<job>")
    def excluir(job):
        shutil.rmtree(pasta_job(job), ignore_errors=True)
        flash("Correção concluída. Os arquivos enviados foram excluídos do servidor.")
        return redirect(url_for("index"))

    return app


app = create_app()
