"""
Visão computacional do ZelaCidade (OpenCV).

1. Controle de qualidade da foto: nitidez (variância do Laplaciano) e brilho médio.
2. Segmentação de áreas danificadas no asfalto (buracos):
   cinza -> CLAHE (equaliza iluminação) -> filtro bilateral -> remoção do gradiente de
   iluminação (subtração de fundo por desfoque grande) -> limiarização de Otsu ->
   abertura/fechamento morfológico -> contornos filtrados por área.
3. Severidade: % da imagem danificada + nº de regiões -> escore 0..1.
4. LGPD: detecção de rostos (Haar Cascade) e desfoque antes de armazenar a imagem.

Limitação: a segmentação é clássica (sem rede neural treinada); funciona bem com
contraste buraco-escuro / asfalto-claro e foi validada em imagens SINTÉTICAS com gabarito.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import cv2
import numpy as np

_FACE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


@dataclass
class ResultadoVisao:
    nitidez: float
    brilho: float
    qualidade_ok: bool
    area_danificada_pct: float
    n_regioes: int
    severidade: float
    rostos_anonimizados: int

    def dict(self):
        return asdict(self)


def decodificar(conteudo: bytes) -> np.ndarray:
    arr = np.frombuffer(conteudo, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Arquivo enviado não é uma imagem válida")
    return img


def redimensionar(img: np.ndarray, largura: int = 640) -> np.ndarray:
    h, w = img.shape[:2]
    if w <= largura:
        return img
    return cv2.resize(img, (largura, int(h * largura / w)), interpolation=cv2.INTER_AREA)


def qualidade(img: np.ndarray) -> tuple[float, float]:
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(cinza, cv2.CV_64F).var()), float(cinza.mean())


def segmentar_buracos(img: np.ndarray) -> np.ndarray:
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(cinza)
    suave = cv2.bilateralFilter(clahe, 9, 50, 50)
    fundo = cv2.GaussianBlur(suave, (0, 0), sigmaX=60)            # iluminação de baixa frequência
    corrigida = cv2.normalize(cv2.subtract(fundo, suave), None, 0, 255, cv2.NORM_MINMAX)
    _, bin_ = cv2.threshold(corrigida, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    bin_ = cv2.morphologyEx(bin_, cv2.MORPH_OPEN, k, iterations=2)
    bin_ = cv2.morphologyEx(bin_, cv2.MORPH_CLOSE, k, iterations=2)
    # mantém só regiões grandes e realmente escuras no original
    mascara = np.zeros_like(bin_)
    area_min = 0.004 * bin_.size
    cnts, _ = cv2.findContours(bin_, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    media_global = cinza.mean()
    for c in cnts:
        if cv2.contourArea(c) < area_min:
            continue
        m = np.zeros_like(bin_)
        cv2.drawContours(m, [c], -1, 255, -1)
        if cinza[m > 0].mean() < 0.7 * media_global:
            mascara |= m
    return mascara


def anonimizar_rostos(img: np.ndarray) -> tuple[np.ndarray, int]:
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    rostos = _FACE.detectMultiScale(cinza, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    out = img.copy()
    for (x, y, w, h) in rostos:
        roi = out[y:y + h, x:x + w]
        out[y:y + h, x:x + w] = cv2.GaussianBlur(roi, (0, 0), sigmaX=max(w, h) / 4)
    return out, len(rostos)


def analisar(conteudo: bytes) -> tuple[ResultadoVisao, bytes, np.ndarray]:
    """Retorna (métricas, JPEG anonimizado para armazenar, máscara)."""
    img = redimensionar(decodificar(conteudo))
    nit, bri = qualidade(img)
    mascara = segmentar_buracos(img)
    area = float((mascara > 0).mean() * 100)
    n = len(cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0])
    sev = min(1.0, area / 15) * 0.8 + min(n, 4) / 4 * 0.2 if area > 0 else 0.0
    anon, n_rostos = anonimizar_rostos(img)
    ok, jpg = cv2.imencode(".jpg", anon, [cv2.IMWRITE_JPEG_QUALITY, 85])  # re-encode remove EXIF/GPS
    res = ResultadoVisao(round(nit, 1), round(bri, 1), nit > 50 and 40 < bri < 220,
                         round(area, 2), n, round(sev, 3), n_rostos)
    return res, jpg.tobytes(), mascara


def sobrepor(img: np.ndarray, mascara: np.ndarray) -> np.ndarray:
    """Imagem de evidência: contorno vermelho das áreas detectadas."""
    out = img.copy()
    cnts, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, cnts, -1, (0, 0, 255), 3)
    return out


def iou(pred: np.ndarray, gt: np.ndarray) -> float:
    p, g = pred > 0, gt > 0
    uniao = np.logical_or(p, g).sum()
    return 1.0 if uniao == 0 else float(np.logical_and(p, g).sum() / uniao)
