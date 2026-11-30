"""Cliente do modelo de linguagem via OpenRouter (API compatível com a da OpenAI)."""

import os
from typing import List, Protocol

import requests

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
TIMEOUT_HTTP = 90  # segundos


class ErroLLM(Exception):
    """Falha de comunicação com o provedor ou resposta inválida."""


class ClienteLLM(Protocol):
    """Interface mínima usada pelo avaliador (permite usar um mock nos testes)."""

    modelo: str

    def completar(self, mensagens: List[dict]) -> str:
        ...


class ClienteOpenRouter:
    """Envia mensagens ao OpenRouter e devolve o texto da resposta."""

    def __init__(self, api_key: str, modelo: str, temperatura: float = 0.0):
        if not api_key:
            raise ErroLLM("OPENROUTER_API_KEY não configurada.")
        if not modelo:
            raise ErroLLM("OPENROUTER_MODEL não configurado.")
        self._api_key = api_key
        self.modelo = modelo
        self.temperatura = temperatura

    @classmethod
    def do_ambiente(cls) -> "ClienteOpenRouter":
        """Cria o cliente a partir das variáveis de ambiente."""
        return cls(
            api_key=os.environ.get("OPENROUTER_API_KEY", ""),
            modelo=os.environ.get("OPENROUTER_MODEL", ""),
        )

    def completar(self, mensagens: List[dict]) -> str:
        try:
            resposta = requests.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                    "X-Title": "Corretor Automatico de Exercicios",
                },
                json={
                    "model": self.modelo,
                    "messages": mensagens,
                    "temperature": self.temperatura,
                },
                timeout=TIMEOUT_HTTP,
            )
        except requests.RequestException as exc:
            raise ErroLLM(f"Falha de rede ao chamar o OpenRouter: {exc}") from exc

        if resposta.status_code != 200:
            raise ErroLLM(f"OpenRouter respondeu HTTP {resposta.status_code}: {resposta.text[:200]}")
        try:
            return resposta.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ErroLLM("Resposta do OpenRouter em formato inesperado.") from exc


def ia_configurada() -> bool:
    """True se as variáveis de ambiente do OpenRouter estiverem definidas."""
    return bool(os.environ.get("OPENROUTER_API_KEY")) and bool(os.environ.get("OPENROUTER_MODEL"))
