from time import perf_counter

from . import cache, config, qbit, releases, ui

ANIME_CACHE_PATH = 'data/anime_cache.json'
WATCHLIST_PATH = 'data/watchlist.json'


def find_available_downloads(animes):
    def print_time(anime_id, seconds):
        print(f"{animes[anime_id]['main_name']} - {seconds:.3f}")

    search_results = releases.search_all(animes, 1, print_time)

    available_downloads = {}

    for anime_id, anime in animes.items():
        eps_watched = anime['eps_watched']
        seen_extras = anime.get('seen_extras', [])

        best_releases = releases.pick_best(search_results[anime_id], eps_watched, anime_id, seen_extras)

        available_downloads[anime['main_name']] = {
            'last_watched': eps_watched,
            'episodes': best_releases,
        }

    return dict(sorted(available_downloads.items()))


def last_episode_per_anime(downloads):
    last_episodes = {}

    for download in downloads:
        episode = download['episode']
        anime_id = download['anime_id']

        if episode < 0:
            continue

        last_episodes[anime_id] = max(last_episodes.get(anime_id, episode), episode)

    return last_episodes


def extras_per_anime(downloads):
    extras = {}

    for download in downloads:
        if download['episode'] >= 0:
            continue

        anime_id = download['anime_id']
        extras.setdefault(anime_id, []).append(download['original'])

    return extras


def main():
    config.setup_logging()

    # confere o .env antes de gastar tempo com a busca
    try:
        config.get_qbit_settings()
    except config.ConfigError as error:
        print(error)
        return

    if cache.ensure_watchlist(WATCHLIST_PATH):
        print(
            f'Criei {WATCHLIST_PATH}, ainda vazio. Adicione os nomes dos animes '
            '(veja data/watchlist.example.json) e rode de novo.'
        )
        return

    total_start = perf_counter()

    cache.sync_watchlist(WATCHLIST_PATH, ANIME_CACHE_PATH)
    animes = cache.load_json(ANIME_CACHE_PATH)['animes']

    available_downloads = find_available_downloads(animes)
    print(f'Total - {perf_counter() - total_start:.3f}')

    options = ui.show_menu(available_downloads)
    to_download, to_mark = ui.ask_user(options)

    if not to_download and not to_mark:
        print('Nenhum episódio selecionado')
        return

    selected_downloads = to_download + to_mark
    last_episodes = last_episode_per_anime(selected_downloads)
    extras = extras_per_anime(selected_downloads)

    def update_cache():
        for anime_id, last_watched in last_episodes.items():
            cache.mark_watched(ANIME_CACHE_PATH, anime_id, last_watched)

        for anime_id, titles in extras.items():
            cache.mark_extras(ANIME_CACHE_PATH, anime_id, titles)

    if to_download:
        selected_magnets = [download['magnet'] for download in to_download]

        try:
            # o cache é atualizado assim que os torrents entram no qBittorrent
            qbit.download(selected_magnets, on_added=update_cache)
        except config.ConfigError as error:
            print(error)
            return
    else:
        update_cache()

    if to_download:
        print('Downloads finalizados')
    else:
        print('Cache atualizado (nada foi baixado)')