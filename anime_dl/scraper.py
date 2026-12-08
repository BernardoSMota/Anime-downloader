from bs4 import BeautifulSoup
from datetime import datetime, timezone
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from zoneinfo import ZoneInfo
import logging
import re
import requests

logger = logging.getLogger(__name__)

URL = 'https://nyaa.si/'
TIMEOUT = (4, 15)  # (conectar, ler), em segundos


def format_date(release_date):
    MONTHS = {
        "Jan": 1,
        "Feb": 2,
        "Mar": 3,
        "Apr": 4,
        "May": 5,
        "Jun": 6,
        "Jul": 7,
        "Aug": 8,
        "Sep": 9,
        "Oct": 10,
        "Nov": 11,
        "Dec": 12
    }

    _, day, month, year, hour, _ = release_date.split(' ')
    month = MONTHS[month]
    hour, min, _ = hour.split(':')

    day, month, year, hour, min = map(int, [day, month, year, hour, min])

    utc = datetime(year, month, day, hour, min, tzinfo=timezone.utc)
    brasil = utc.astimezone(ZoneInfo("America/Sao_Paulo"))

    return brasil.strftime("%d/%m/%Y - %H:%M")


def clean_query(name):
    """Tira os caracteres que o Nyaa trata como operador de busca (- | " ( ) etc.)."""
    name = name.replace('’', "'").replace('‘', "'")
    name = re.sub(r"[^\w\s']", ' ', name)
    return re.sub(r'\s+', ' ', name).strip()


def get_session():
    # Uma conexão travada custa no máximo TIMEOUT[0] segundos e é tentada de novo.
    retry = Retry(
        total=3,
        connect=2,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
    )
    adapter = HTTPAdapter(max_retries=retry)

    session = requests.Session()
    session.mount('https://', adapter)
    session.mount('http://', adapter)
    return session


def scrap_website(anime_name, thread_session=None):
    query = clean_query(anime_name)
    if not query:
        logger.debug('Nome "%s" ficou vazio após a limpeza; busca ignorada', anime_name)
        return []

    session = thread_session or get_session()

    try:
        response = session.get(
            URL,
            params={'page': 'rss', 'f': 0, 'c': '0_0', 'q': f'multi {query}'},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
    finally:
        if thread_session is None:
            session.close()

    results = []
    page = BeautifulSoup(response.content, 'xml')

    items = page.select('item')

    for item in items:
        title = item.select_one('title')
        magnet = item.select_one('link')
        release_date = item.select_one('pubDate')
        seeders = int(item.find('nyaa:seeders').text)

        if seeders >= 10:
            results.append({
                'title': title.text,
                'magnet': magnet.text,
                'release_date': format_date(release_date.text),
                'seeders': seeders,
            })

    logger.debug(
        'Nyaa "%s": HTTP %s, %d itens, %d com seeders >= 10',
        query, response.status_code, len(items), len(results),
    )

    return results


if __name__ == '__main__':
    scrap_website('one piece')