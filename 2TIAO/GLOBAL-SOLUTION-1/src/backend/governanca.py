"""
Governança e proteção de dados (LGPD - Lei 13.709/2018) no ZelaCidade.

Princípios aplicados:
- Minimização: o texto público da solicitação é armazenado com dados pessoais MASCARADOS.
- Finalidade/consentimento: o contato do cidadão só é guardado se houver consentimento
  explícito, e mesmo assim de forma pseudonimizada (hash com sal) + valor cifrado simples
  para notificação. (POC: cifra de demonstração; em produção usar KMS/Vault.)
- Segurança: fotos re-codificadas (remove EXIF/GPS) e rostos desfocados (ver visao.py).
- Transparência e rastreabilidade: trilha de auditoria de toda ação sobre a solicitação.
- Retenção: dados de contato expiram após o encerramento + prazo configurável.
- Qualidade dos dados: validação de coordenadas, tamanho do texto e categoria.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re

SAL = os.getenv("ZELA_SAL", "sal-demo-troque-em-producao").encode()
RETENCAO_CONTATO_DIAS = int(os.getenv("ZELA_RETENCAO_DIAS", "90"))

PADROES_PII = [
    ("CPF", re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    ("TELEFONE", re.compile(r"(\(?\d{2}\)?\s?)?9?\d{4}-?\d{4}\b")),
    ("PLACA", re.compile(r"\b[A-Z]{3}-?\d[A-Z0-9]\d{2}\b", re.IGNORECASE)),
]


def mascarar_pii(texto: str) -> tuple[str, list[str]]:
    """Substitui CPF, e-mail, telefone e placa por marcadores. Retorna (texto, tipos encontrados)."""
    encontrados = []
    for nome, padrao in PADROES_PII:
        if padrao.search(texto):
            encontrados.append(nome)
            texto = padrao.sub(f"[{nome} REMOVIDO]", texto)
    return texto, encontrados


def pseudonimizar(valor: str) -> str:
    return hmac.new(SAL, valor.strip().lower().encode(), hashlib.sha256).hexdigest()[:16]


def cifrar_demo(valor: str) -> str:
    """XOR + base64 — APENAS DEMONSTRAÇÃO de que o contato não fica em texto puro."""
    chave = hashlib.sha256(SAL).digest()
    b = bytes(c ^ chave[i % len(chave)] for i, c in enumerate(valor.encode()))
    return base64.urlsafe_b64encode(b).decode()


def decifrar_demo(valor: str) -> str:
    chave = hashlib.sha256(SAL).digest()
    b = base64.urlsafe_b64decode(valor.encode())
    return bytes(c ^ chave[i % len(chave)] for i, c in enumerate(b)).decode()


def validar_entrada(texto: str, lat: float, lng: float) -> list[str]:
    erros = []
    if not texto or len(texto.strip()) < 10:
        erros.append("Descreva o problema com pelo menos 10 caracteres.")
    if len(texto) > 2000:
        erros.append("Texto muito longo (máx. 2000 caracteres).")
    if not (-34 <= lat <= 6 and -74 <= lng <= -32):
        erros.append("Coordenadas fora do território brasileiro.")
    return erros
