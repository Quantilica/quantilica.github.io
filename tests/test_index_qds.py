"""A landing segue o QDS: tokens num bloco só, sem sombra nem elevação, HTML correto."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import gerar_cartoes as gc  # noqa: E402

FIM_TOKENS = "fim dos tokens do QDS"
HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")


def _partes() -> tuple[str, str, str]:
    """(HTML antes do <style>, CSS depois dos tokens, HTML depois do </style>)."""
    texto = gc.INDEX.read_text(encoding="utf-8")
    ini = texto.index("<style>") + len("<style>")
    fim = texto.index("</style>")
    css = texto[ini:fim]
    assert FIM_TOKENS in css, "bloco de tokens do QDS sem marcador de fim"
    return texto[:ini], css.split(FIM_TOKENS, 1)[1], texto[fim:]


class _Coleta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags: list[tuple[str, dict]] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def _tags() -> list[tuple[str, dict]]:
    p = _Coleta()
    p.feed(gc.INDEX.read_text(encoding="utf-8"))
    return p.tags


def test_hex_so_existe_no_bloco_de_tokens():
    _, css, corpo = _partes()
    assert not HEX.findall(css), HEX.findall(css)
    assert not HEX.findall(corpo), HEX.findall(corpo)


def test_sem_sombra_gradiente_nem_desfoque():
    _, css, _ = _partes()
    for proibido in ("box-shadow", "text-shadow", "gradient(", "backdrop-filter"):
        assert proibido not in css, proibido


def test_hover_so_troca_cor():
    _, css, _ = _partes()
    regras = re.findall(r"[^{}]*:hover[^{}]*\{[^}]*\}", css)
    assert regras, "nenhuma regra de hover encontrada"
    for regra in regras:
        for proibido in ("transform", "translate", "scale", "shadow", "transition"):
            assert proibido not in regra, regra


def test_sem_container_de_secao_alternado():
    texto = gc.INDEX.read_text(encoding="utf-8")
    assert "bg-light" not in texto
    assert "shadow-sm" not in texto


def test_modo_escuro_e_movimento_reduzido():
    texto = gc.INDEX.read_text(encoding="utf-8")
    assert "prefers-color-scheme: dark" in texto
    assert "prefers-reduced-motion: reduce" in texto


def test_um_h1_e_toda_imagem_tem_alt():
    tags = _tags()
    assert sum(1 for t, _ in tags if t == "h1") == 1
    sem_alt = [a.get("src") for t, a in tags if t == "img" and "alt" not in a]
    assert not sem_alt, sem_alt


def test_botao_do_menu_leva_o_estado_e_aponta_o_menu():
    tags = _tags()
    botao = next(a for t, a in tags if t == "button" and "nav-toggle" in a["class"])
    assert botao.get("aria-expanded") == "false"
    destino = botao["aria-controls"]
    assert any(a.get("id") == destino for _, a in tags)
    nav = next(a for t, a in tags if t == "nav")
    assert "aria-expanded" not in nav


def test_sem_estilo_inline_nos_elementos():
    assert not [a for _, a in _tags() if "style" in a]


def test_classes_emitidas_pelo_gerador_tem_estilo():
    fetcher = {
        "id": "x-y",
        "nome": "X",
        "orgao": "Órgão",
        "entry_point": "x-y",
        "distribution": "x-y-fetcher",
        "docs_pasta": "x",
        "repo": "https://github.com/Quantilica/x-y-fetcher",
    }
    html = gc.cartao(fetcher, {}, "")
    classes = set(re.findall(r'class="([^"]+)"', html))
    _, css, _ = _partes()
    for c in classes:
        assert f".{c}" in css, f"classe `{c}` emitida pelo gerador sem regra no CSS"
