"""
Autenticação do gestor (área restrita do painel).

- Senha guardada só como hash PBKDF2-SHA256 com sal (nunca em texto puro).
- Login devolve um token assinado com HMAC-SHA256 e validade de 8 horas.
- Limite de 5 tentativas erradas por minuto por endereço (proteção contra força bruta).
- Rotas restritas: listar a fila, alterar status/categoria e a auditoria completa.
  O cidadão continua acompanhando o próprio pedido só com o número do protocolo.

Credenciais de DEMONSTRAÇÃO (troque em produção pelas variáveis de ambiente):
  usuário: gestor   senha: zelacidade2026
  ZELA_GESTOR_USUARIO, ZELA_GESTOR_SENHA_HASH (gerado por gerar_hash()), ZELA_SEGREDO
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request

SEGREDO = os.getenv("ZELA_SEGREDO", "segredo-demo-troque-em-producao").encode()
USUARIO = os.getenv("ZELA_GESTOR_USUARIO", "gestor")
VALIDADE_S = 8 * 3600
_ITER = 200_000


def gerar_hash(senha: str, sal: bytes | None = None) -> str:
    sal = sal or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, _ITER)
    return f"pbkdf2${sal.hex()}${dk.hex()}"


def conferir(senha: str, guardado: str) -> bool:
    _, sal, dk = guardado.split("$")
    teste = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(sal), _ITER).hex()
    return hmac.compare_digest(teste, dk)


# hash da senha de demonstração "zelacidade2026" (sal fixo só para a POC)
SENHA_HASH = os.getenv("ZELA_GESTOR_SENHA_HASH") or gerar_hash("zelacidade2026", b"zelacidade-demo!")

_tentativas: dict[str, deque] = defaultdict(deque)


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def emitir_token(usuario: str) -> str:
    corpo = _b64(json.dumps({"u": usuario, "exp": int(time.time()) + VALIDADE_S}).encode())
    assinatura = _b64(hmac.new(SEGREDO, corpo.encode(), hashlib.sha256).digest())
    return f"{corpo}.{assinatura}"


def validar_token(token: str) -> str | None:
    try:
        corpo, assinatura = token.split(".")
        esperado = _b64(hmac.new(SEGREDO, corpo.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(esperado, assinatura):
            return None
        dados = json.loads(base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)))
        return dados["u"] if dados["exp"] > time.time() else None
    except Exception:
        return None


def login(usuario: str, senha: str, ip: str) -> dict:
    agora = time.time()
    fila = _tentativas[ip]
    while fila and agora - fila[0] > 60:
        fila.popleft()
    if len(fila) >= 5:
        raise HTTPException(429, "Muitas tentativas. Aguarde um minuto.")
    if usuario != USUARIO or not conferir(senha, SENHA_HASH):
        fila.append(agora)
        raise HTTPException(401, "Usuário ou senha incorretos.")
    fila.clear()
    return {"token": emitir_token(usuario), "usuario": usuario, "expira_em_s": VALIDADE_S}


def exigir_gestor(request: Request, authorization: str | None = Header(None)) -> str:
    """Dependência do FastAPI para as rotas restritas."""
    token = (authorization or "").removeprefix("Bearer ").strip()
    usuario = validar_token(token) if token else None
    if not usuario:
        raise HTTPException(401, "Área restrita ao gestor. Faça login.", headers={"WWW-Authenticate": "Bearer"})
    return usuario
