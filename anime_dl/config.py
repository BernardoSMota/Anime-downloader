import os
from dataclasses import dataclass, field
import logging

from dotenv import find_dotenv, load_dotenv


load_dotenv(find_dotenv(usecwd=True))

LOG_LEVELS = ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')

def setup_logging():
    """Configura o logging do programa a partir de LOG_LEVEL (padrão: WARNING).

    O nível vale só para os módulos do anime_dl. As bibliotecas de terceiros
    (urllib3, requests...) continuam em WARNING.
    """
    requested = os.getenv('LOG_LEVEL')
    name = (requested or 'WARNING').upper()
    valid = name in LOG_LEVELS

    logging.basicConfig(format='%(levelname)s %(name)s: %(message)s')
    logging.getLogger('anime_dl').setLevel(getattr(logging, name if valid else 'WARNING'))

    if not valid:
        logging.getLogger(__name__).warning(
            'LOG_LEVEL inválido (%r); usando WARNING. Valores aceitos: %s',
            requested, ', '.join(LOG_LEVELS),
        )


class ConfigError(Exception):
    """Configuração ausente ou inválida."""


@dataclass(frozen=True)
class QbitSettings:
    host: str
    username: str
    password: str = field(repr=False)  # fora do repr, para não vazar em logs
    category: str
    exe_path: str | None


def get_qbit_settings():
    required = ('QBIT_USERNAME', 'QBIT_PASSWORD')
    missing = [name for name in required if not os.getenv(name)]

    if missing:
        raise ConfigError(
            f"Variáveis ausentes: {', '.join(missing)}. "
            'Copie o .env.example para .env e preencha os valores.'
        )

    return QbitSettings(
        host=os.getenv('QBIT_HOST') or 'http://localhost:8080',
        username=os.environ['QBIT_USERNAME'],
        password=os.environ['QBIT_PASSWORD'],
        category=os.getenv('QBIT_CATEGORY') or 'Animes',
        exe_path=os.getenv('QBIT_EXE_PATH') or None,
    )
