import json
import logging
import os
from .anilist import get_anime_info

logger = logging.getLogger(__name__)


def ensure_watchlist(watchlist_path):
    """Cria a pasta e uma watchlist vazia na primeira execução.

    Devolve True se precisou criar (ou seja, não há nada para buscar ainda).
    """
    if os.path.exists(watchlist_path):
        return False

    save_json(watchlist_path, [])
    return True


def sync_watchlist(watchlist_path, final_database_path):
    with open(watchlist_path, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    if not os.path.exists(final_database_path):
        save_json(final_database_path, {'search_indexes': {}, 'animes': {}})

    anime_cache = load_json(final_database_path)
    active_ids = set()

    for dado in dados:
        dado = dado.lower()
        if dado in anime_cache['search_indexes'].keys():
            anime_id = anime_cache['search_indexes'][dado]
            active_ids.add(anime_id)
            continue

        id, main_name, synonyms = get_anime_info(dado)
        if not main_name or not synonyms:
            logger.warning('Anime "%s" ignorado: não encontrado no AniList (ou a consulta falhou)', dado)
            continue

        id = str(id)
        anime = {'main_name': main_name,
                'synonyms': synonyms,
                'eps_watched': 0,
                'seen_extras': [],
            }

        anime_cache['animes'][id] = anime
        anime_cache['search_indexes'][dado] = id

        active_ids.add(id)
        print(f'{main_name} adicionado à lista')

    for anime_id in list(anime_cache['animes'].keys()):
        if anime_id not in active_ids:
            del anime_cache['animes'][anime_id]


    for termo, anime_id in list(anime_cache['search_indexes'].items()):
        if anime_id not in active_ids:
            del anime_cache['search_indexes'][termo]

    save_json(final_database_path, anime_cache)
    print('----------------------------------')


def load_json(file_path):
    with open(file_path, 'r', encoding='utf-8') as arquivo:
        return json.load(arquivo)


def save_json(file_path, content):
    """Grava de forma atômica: escreve num .tmp e só então troca o arquivo.

    Se o programa cair no meio da gravação, o arquivo antigo continua intacto.
    """
    tmp_path = f'{file_path}.tmp'

    folder = os.path.dirname(file_path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    try:
        with open(tmp_path, 'w', encoding='utf-8') as arquivo:
            json.dump(content, arquivo, ensure_ascii=False, indent=4)
            arquivo.flush()
            os.fsync(arquivo.fileno())

        os.replace(tmp_path, file_path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def mark_watched(file_path, anime_id, watched):
    file = load_json(file_path)
    anime_id = str(anime_id)

    file['animes'][anime_id]['eps_watched'] = watched
    save_json(file_path, file)


def mark_extras(file_path, anime_id, titles):
    file = load_json(file_path)
    anime_id = str(anime_id)

    seen = file['animes'][anime_id].setdefault('seen_extras', [])
    for title in titles:
        if title not in seen:
            seen.append(title)

    save_json(file_path, file)