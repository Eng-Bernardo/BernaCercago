"""Funções utilitárias para carregar dados fake em JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Union

from flask import current_app

PathLike = Union[str, Path]

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_json_data(*relative_path: PathLike) -> Dict[str, Any]:
    """Carrega um arquivo JSON do diretório de dados fake.

    Args:
        *relative_path: Partes do caminho até o arquivo dentro de ``flask_app/data``.

    Returns:
        dict: Conteúdo do JSON carregado. Retorna um dicionário vazio caso o arquivo
        não exista ou não seja possível carregar o conteúdo.
    """

    file_path = DATA_DIR.joinpath(*map(str, relative_path))

    if not file_path.exists():
        current_app.logger.warning("Arquivo de dados não encontrado: %s", file_path)
        return {}

    try:
        with file_path.open("r", encoding="utf-8") as fp:
            return json.load(fp)
    except json.JSONDecodeError as exc:
        current_app.logger.error("Falha ao carregar JSON %s: %s", file_path, exc)
        return {}


def list_json_files(directory: PathLike) -> List[str]:
    """Retorna uma lista com todos os arquivos JSON disponíveis em um diretório."""

    target_dir = DATA_DIR.joinpath(str(directory))
    if not target_dir.exists():
        return []
    return [item.name for item in target_dir.glob("*.json")]
