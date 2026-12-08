import logging
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from . import releases_parser, scraper, score

logger = logging.getLogger(__name__)


def search(anime):
    synonyms = anime['synonyms']
    search_results = []

    with ThreadPoolExecutor(max_workers=min(len(synonyms), 3)) as executor:
        futures = []
        session = scraper.get_session()

        for synonym in synonyms:
            future = executor.submit(scraper.scrap_website, synonym, session)
            futures.append(future)

        for future in futures:
            results = future.result()
            if results:
                search_results.extend(results)

    return search_results


def search_all(animes, max_workers=1, on_done=None):
    """Busca todos os animes reaproveitando uma única sessão.

    animes: {anime_id: anime}. Devolve {anime_id: resultados brutos do Nyaa}.
    max_workers=1 (uma busca por vez): conexões simultâneas ao Nyaa deram
    timeout na rede do usuário.
    on_done(anime_id, segundos): chamado quando a busca de cada anime termina.
    """
    results = {anime_id: [] for anime_id in animes}
    session = scraper.get_session()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}

        for anime_id, anime in animes.items():
            futures[anime_id] = []
            seen_names = set()

            for synonym in anime['synonyms']:
                if synonym.lower() in seen_names:
                    continue
                seen_names.add(synonym.lower())

                future = executor.submit(scraper.scrap_website, synonym, session)
                futures[anime_id].append((synonym, future))

        last_mark = perf_counter()

        for anime_id, anime_futures in futures.items():
            for synonym, future in anime_futures:
                try:
                    found = future.result()
                except Exception as error:
                    logger.warning('Falha ao buscar "%s": %s', synonym, error)
                    continue

                logger.debug('Busca "%s": %d resultados', synonym, len(found or []))

                if found:
                    results[anime_id].extend(found)

            now = perf_counter()
            if on_done:
                on_done(anime_id, now - last_mark)
            last_mark = now

    return results


def is_numbered(episode):
    return episode is not None and episode >= 0


def is_better(release, current):
    if current is None:
        return True

    if release['score'] != current['score']:
        return release['score'] > current['score']

    return release['seeders'] > current['seeders']


def pick_best(search_results, eps_watched, anime_id, seen_extras=()):
    seen_extras = set(seen_extras)
    numbered = {}   # episódio -> melhor release
    extras = {}     # título original -> melhor release

    for release_data in search_results:
        title = release_data.get('title')
        release_info = releases_parser.parse_infos(title)

        if not release_info:
            continue

        release_info['magnet'] = release_data.get('magnet')
        release_info['seeders'] = release_data.get('seeders')
        release_info['release_date'] = release_data.get('release_date')
        release_info['score'] = score.calculate_score(release_info)
        release_info['anime_id'] = anime_id

        episode = release_info['episode']

        if is_numbered(episode):
            if eps_watched >= episode and episode > 0:
                continue
            group, key = numbered, episode

        else:
            original = release_info['original']
            if original in seen_extras:
                continue
            group, key = extras, original

        if is_better(release_info, group.get(key)):
            group[key] = release_info

    best_releases = dict(sorted(numbered.items()))

    # sem número: chaves -1, -2, ... em ordem fixa (por título)
    for position, release in enumerate(sorted(extras.values(), key=lambda r: r['original']), start=1):
        release['episode'] = -position
        best_releases[-position] = release

    return best_releases