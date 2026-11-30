from corretor.sintaxe import sanitizar_includes, verificar_sintaxe
from tests.conftest import CODIGO_OK, CODIGO_SEM_PONTO_E_VIRGULA, tem_gcc


@tem_gcc
def test_codigo_correto_sem_erros():
    r = verificar_sintaxe(CODIGO_OK)
    assert r.disponivel and not r.erros_sintaxe and not r.outros_erros


@tem_gcc
def test_detecta_ponto_e_virgula_faltando():
    r = verificar_sintaxe(CODIGO_SEM_PONTO_E_VIRGULA)
    assert r.tem_erro_sintaxe
    assert "expected" in r.erros_sintaxe[0]


def test_remove_includes_que_leem_arquivos_do_servidor():
    codigo = '#include <stdio.h>\n#include "/etc/passwd"\n#include <../../etc/shadow>\n'
    limpo = sanitizar_includes(codigo)
    assert "#include <stdio.h>" in limpo
    assert "passwd" not in limpo and "shadow" not in limpo


def test_sem_gcc_retorna_indisponivel(monkeypatch):
    monkeypatch.setattr("corretor.sintaxe.shutil.which", lambda _: None)
    r = verificar_sintaxe(CODIGO_OK)
    assert not r.disponivel
    assert "indisponível" in r.resumo()
