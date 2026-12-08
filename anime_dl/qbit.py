import logging
import qbittorrentapi
import subprocess
import time

from . import config

logger = logging.getLogger(__name__)


def launch(settings):
    """Abre o qBittorrent se QBIT_EXE_PATH estiver definido. Devolve True se abriu."""
    if not settings.exe_path:
        return False

    subprocess.Popen(settings.exe_path)
    time.sleep(1)
    return True


def close():
    subprocess.run(['taskkill', '/IM', 'qbittorrent.exe', '/T', '/F'], capture_output=True)


def login(settings, retries=15, delay=2):
    qbit_client = qbittorrentapi.Client(
        host=settings.host,
        username=settings.username,
        password=settings.password,
    )

    for attempt in range(retries):
        try:
            qbit_client.auth_log_in()
            return qbit_client
        
        except qbittorrentapi.LoginFailed:
            # senha errada: tentar de novo não adianta
            raise config.ConfigError(
                'Usuário ou senha do qBittorrent recusados. Confira QBIT_USERNAME e QBIT_PASSWORD no .env.'
            ) from None

        except qbittorrentapi.APIConnectionError as error:
            if attempt == retries - 1:
                raise qbittorrentapi.APIConnectionError(
                    f'Não foi possível conectar em {settings.host}. '
                    'O qBittorrent está aberto e a Interface Web está ativada?'
                ) from error
            
            time.sleep(delay)


def delete_missing(client, category):
    """Remove torrents sem arquivos, só da categoria do programa."""
    to_delete = []

    for torrent in client.torrents_info(category=category):
        if torrent.state == 'missingFiles':
            to_delete.append(torrent.hash)

    if to_delete:
        logger.warning('Removendo %d torrent(s) com arquivos ausentes (categoria "%s")', len(to_delete), category)
        client.torrents_delete(torrent_hashes=to_delete, delete_files=True)


def add_torrent(client, magnets, category):
    client.torrents_add(urls=magnets, category=category)
    print(f'{len(magnets)} torrent(s) adicionado(s) à categoria "{category}"')
    logger.debug('Magnets adicionados: %s', magnets)


def check_progress(client, category:str) -> float | bool:
    torrents = client.torrents_info(category=category)
    progress = 0

    torrents = [torrent for torrent in torrents if torrent.progress < 1 ]

    if len(torrents) > 0:
        for torrent in torrents:
                    progress += torrent.progress

        return progress / len(torrents)

    return True
                    

def wait_for_downloads(client, category, timeout=2):
    progress = None

    while not progress == True:
        progress = check_progress(client, category)
        print(progress)
        sleep(timeout)


def download(magnets, category=None, on_added=None):
    """Adiciona os magnets e espera terminar.

    on_added: chamado logo depois que os torrents foram adicionados ao qBittorrent,
    antes de esperar os downloads (usado para atualizar o cache).
    """
    settings = config.get_qbit_settings()  # falha cedo, antes de abrir qualquer coisa
    category = category or settings.category

    launched = launch(settings)
    client = login(settings)
    delete_missing(client, category)
    add_torrent(client, magnets, category)

    if on_added:
        on_added()

    sleep(2)

    wait_for_downloads(client, category)

    # só fecha o qBittorrent se foi este programa que o abriu
    if launched:
        close()

    return True


# EXCLUIR ISSO. SÓ SERVE PARA FAZER FUNÇÕES NOVAS
from time import sleep
if __name__ == '__main__':
    qbit_client = login(config.get_qbit_settings())

    magnet = []
    
    add_torrent(qbit_client, magnet, 'test')


    while True:
        torrents = qbit_client.torrents_info(category='test')
        for torrent in torrents:
                if torrent.progress < 1:
                    progress = torrent.progress * 100
                    print(f'{torrent.name}: {progress:.2f}%')

        sleep(3)