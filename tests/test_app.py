import io
import json
import re
from pathlib import Path

import pytest

from app import create_app
from corretor.llm import ErroLLM
from tests.conftest import LLMSimulado


@pytest.fixture
def cliente_web(tmp_path):
    llm = LLMSimulado()
    app = create_app({"TESTING": True, "PASTA_TRABALHO": str(tmp_path / "jobs")},
                     fabrica_cliente=lambda: llm)
    return app.test_client(), tmp_path / "jobs", llm


def enviar(client, pdfs, usar_ia=False):
    dados = {c: (open(p, "rb"), f"{c}.pdf") for c, p in pdfs.items()}
    if usar_ia:
        dados["usar_ia"] = "on"
    return client.post("/corrigir", data=dados, content_type="multipart/form-data")


def job_de(resposta):
    return re.search(r"/revisao/([0-9a-f]{32})", resposta.headers["Location"]).group(1)


def test_pagina_inicial(cliente_web):
    client, _, _ = cliente_web
    assert "Nova correção" in client.get("/").get_data(as_text=True)


def test_rejeita_arquivo_que_nao_e_pdf(cliente_web, pdfs):
    client, _, _ = cliente_web
    dados = {c: (open(p, "rb"), f"{c}.pdf") for c, p in pdfs.items()}
    dados["lista"] = (io.BytesIO(b"texto qualquer"), "lista.pdf")
    r = client.post("/corrigir", data=dados, content_type="multipart/form-data",
                    follow_redirects=True)
    assert "não é um PDF válido" in r.get_data(as_text=True)


def test_fluxo_completo_sem_ia(cliente_web, pdfs):
    client, pasta, _ = cliente_web
    r = enviar(client, pdfs)
    assert r.status_code == 302
    job = job_de(r)

    # lista e critérios são apagados logo após a avaliação
    assert sorted(p.name for p in (pasta / job).iterdir()) == ["correcao.json", "tarefas.pdf"]
    assert "Revisão das notas" in client.get(f"/revisao/{job}").get_data(as_text=True)

    # professor atribui as notas
    form = {"nota_0": "2.5", "nota_1": "0.0", "nota_2": "2.0", "nota_3": "1.0"}
    r = client.post(f"/revisao/{job}", data=form)
    assert r.status_code == 302
    texto = client.get(f"/resultado/{job}").get_data(as_text=True)
    assert "2,5 / 5,0" in texto and "3,0 / 5,0" in texto

    pdf = client.get(f"/download/{job}/pdf")
    assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF")
    dados = json.loads((pasta / job / "correcao.json").read_text())
    assert {a["origem"] for a in dados["avaliacoes"]} == {"professor", "regra"}

    client.post(f"/excluir/{job}")
    assert not (pasta / job).exists()


def test_fluxo_com_ia_simulada(cliente_web, pdfs):
    client, pasta, llm = cliente_web
    job = job_de(enviar(client, pdfs, usar_ia=True))
    dados = json.loads((pasta / job / "correcao.json").read_text())
    assert dados["modo"] == "IA (modelo-simulado)"
    assert len(llm.chamadas) == 3          # a folha em branco não chama a IA


def test_ia_nao_configurada(tmp_path, pdfs):
    def falha():
        raise ErroLLM("OPENROUTER_API_KEY não configurada.")
    app = create_app({"TESTING": True, "PASTA_TRABALHO": str(tmp_path)}, fabrica_cliente=falha)
    r = enviar(app.test_client(), pdfs, usar_ia=True)
    assert r.headers["Location"].endswith("/")


def test_nota_fora_dos_niveis_e_rejeitada(cliente_web, pdfs):
    client, _, _ = cliente_web
    job = job_de(enviar(client, pdfs))
    assert client.post(f"/revisao/{job}", data={"nota_0": "9"}).status_code == 400


@pytest.mark.parametrize("url", ["/revisao/../../etc", "/revisao/" + "0" * 32,
                                 "/download/" + "0" * 32 + "/pdf"])
def test_job_invalido_ou_inexistente(cliente_web, url):
    client, _, _ = cliente_web
    assert client.get(url).status_code == 404
