import logging
import time

import regex
import requests

logger = logging.getLogger(__name__)

URL = 'https://graphql.anilist.co'
TIMEOUT = (5, 15)  # conectar, ler)
MAX_ATTEMPTS = 3
MAX_WAIT = 60

QUERY = """
    query ($search: String) {
    Media(search: $search, type: ANIME) {
        id

        title {
        romaji
        english
        }

        synonyms

        episodes

        status
    }
    }
    """

LATIN_NAME = r'[\p{Latin}\p{Common}\p{M} ]+'


def _wait_time(response, attempt):
    """Segundos de espera antes de tentar de novo (respeita o Retry-After)."""
    try:
        return min(int(response.headers['Retry-After']), MAX_WAIT)
    except (KeyError, TypeError, ValueError):
        return min(2 ** attempt, MAX_WAIT)


def _request_media(anime_name):
    """Consulta o AniList. Devolve o dict 'Media', ou None se não achou / falhou.
    A causa da falha fica no log (warning); "não encontrado" fica em debug.
    """
    payload = {'query': QUERY, 'variables': {'search': f'{anime_name}'}}

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.post(URL, json=payload, timeout=TIMEOUT)
        except requests.RequestException as error:
            logger.warning(
                'AniList: falha de rede ao buscar "%s" (tentativa %d/%d): %s',
                anime_name, attempt, MAX_ATTEMPTS, error,
            )
            if attempt < MAX_ATTEMPTS:
                time.sleep(min(2 ** attempt, MAX_WAIT))
            continue

        if response.status_code == 404:
            logger.debug('AniList: "%s" não encontrado', anime_name)
            return None

        if response.status_code == 429 or response.status_code >= 500:
            wait = _wait_time(response, attempt)
            logger.warning(
                'AniList: HTTP %d ao buscar "%s" (tentativa %d/%d)',
                response.status_code, anime_name, attempt, MAX_ATTEMPTS,
            )
            if attempt < MAX_ATTEMPTS:
                logger.warning('AniList: aguardando %d s antes de tentar de novo', wait)
                time.sleep(wait)
            continue

        if not response.ok:
            logger.warning('AniList: HTTP %d ao buscar "%s"', response.status_code, anime_name)
            return None

        try:
            media = response.json()['data']['Media']
        except (ValueError, KeyError, TypeError):
            logger.warning('AniList: resposta inesperada ao buscar "%s"', anime_name)
            return None

        if not media:
            logger.debug('AniList: "%s" não encontrado', anime_name)
        return media

    return None


def get_anime_info(anime_name):
    """Devolve (id, nome_principal, nomes). Se não achar ou falhar: (None, None, None)."""
    media = _request_media(anime_name)

    if not media:
        return None, None, None

    titles = media['title']
    main_name = titles.get('romaji') or titles.get('english')

    # o título em inglês pode ser None
    names = [name for name in titles.values() if name]

    for synonym in media.get('synonyms') or []:
        if regex.fullmatch(LATIN_NAME, synonym) and synonym.isascii() and len(synonym) >= 3:
            names.append(synonym)

    names = list(dict.fromkeys(names))
    names = [name for name in names if regex.fullmatch(LATIN_NAME, name)]

    return media['id'], main_name, names


if __name__ == '__main__':
    print(get_anime_info('Bleach TYBW'))