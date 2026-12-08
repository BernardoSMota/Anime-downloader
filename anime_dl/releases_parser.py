import logging
import re

logger = logging.getLogger(__name__)

TRUSTED_RELEASERS = ['Erai-raws', 'Judas', 'DKB', 'WF', 'ToonsHub']

SOURCES = [
    "CR",
    "NF",
    "DSNP",
    "AMZN",
    "ATVP",
    "HIDIVE",
    "HIDI",
    "BILI",
    "FUNI",
    "ADN",
    "AO",
    "ANLB",
    "WAKA",
    "UNXT",
    "ABMA",
    "FOD",
    "DMM"
]

QUALITIES = [
        "2160p",
        "1440p",
        "1080p",
        "720p",
        "576p",
        "480p",
        "360p"
    ]

RELEASE_TYPES = [
    "WEB-DL",
    "WEBRip",
    "BluRay",
    "BDRip",
    "BDRemux",
    "DVD",
    "DVDRip",
    "HDTV",
    "TVRip",
    "Remux"
]

VIDEO_CODECS = [
    "HEVC",
    "AVC",
    "H.265",
    "H.264",
    "x265",
    "x264",
    "AV1",
    "VP9"
]

AUDIO_CODECS = [
    "AAC",
    "AAC2.0",
    "AAC5.1",
    "FLAC",
    "Opus",
    "MP3",
    "AC3",
    "EAC3",
    "DD",
    "DDP",
    "DDP2.0",
    "DDP5.1",
    "TrueHD",
    "DTS",
    "DTS-HD",
    "LPCM"
]

BIT_DEPTH = [
    "8bit",
    "10bit",
    "12bit"
]

HDR = [
    "HDR",
    "HDR10",
    "HDR10+",
    "Dolby Vision",
    "DV",
    "SDR"
]

SUBTITLES = [
    "MultiSub",
    "Multi-Sub",
    "Multi-Subs",
    "Multiple subitles",
    "Multiple subitle",
    "MultiSubs",
    "Dual-Subs",
    "Softsub",
    "Softsubs",
    "Hardsub",
    "RAW",
]

DUB = ['JA', 'JAPANESE', 'JAPANESE VER', 'JAPANESE VER.', 'KA', 'KOREAN', 'KOREAN VER', 'KOREAN VER.']

VIDEO_EXTENSIONS = [
    'MKV',
    'MP4',
    'AVI',
    'MOV',
    'WMV',
    'FLV',
    'WEBM',
    'M4V',
    'TS',
    'MPEG',
    'MPG',
    'M2TS',
    'MTS',
    'OGV'
]

EXTRAS = [
    "Uncensored",
    "Uncut",
    "Batch",
    "Complete",
    "OVA",
    "ONA",
    "NCOP",
    "NCED",
    "Special",
    "Movie",
    "Weekly",
    "V2",
    "V3",
    "REPACK",
    "Proper",
]

def parse_infos(title):
    unt = title
    try:
        exp_match = re.match(r"\[(.*?)\]\s*(.*)", title)
        releaser = exp_match.group(1)
        resto = exp_match.group(2)
    except:
        logger.debug('Descartado (sem [releaser]): %s', title)
        return

    if releaser not in TRUSTED_RELEASERS:
        logger.debug('Descartado (releaser não confiável %r): %s', releaser, title)
        return
    
    if 'batch' in title.lower():
        logger.debug('Descartado (batch): %s', title)
        return

    resto = resto.replace('[', ' ').replace(']', '').replace('  ', ' ')
    for extension in VIDEO_EXTENSIONS:
        resto = resto.replace(f'.{extension.lower()}', '').strip()

    quality, resto = extract_token(resto, QUALITIES)
    _, resto = extract_token(resto, SOURCES)
    _, resto = extract_token(resto, RELEASE_TYPES)
    _, resto = extract_token(resto, VIDEO_CODECS)
    _, resto = extract_token(resto, AUDIO_CODECS)
    _, resto = extract_token(resto, BIT_DEPTH)
    _, resto = extract_token(resto, HDR)
    _, resto = extract_token(resto, SUBTITLES)
    dub, resto = extract_token(resto, DUB)
    _, resto = extract_crc32(resto)
    
    parentesis, resto = extract_parentesis(resto)
    extras = None
    if parentesis:
        extras, parentesis = extract_extras(parentesis, EXTRAS)
    
    season, episode, resto = extract_season_episode(resto)

    if not season:
        season, resto = extract_season(resto)

    if not episode:
        episode, resto = extract_episode(resto)

    if episode is not None:
        episode = int(episode)

    infos = {}
    infos['original'] = unt
    infos['releaser'] = releaser
    infos['quality'] = quality
    infos['dub'] = dub
    infos['season'] = season
    infos['episode'] = episode

    return infos
    

def extract_season_episode(text: str):
    match = re.search(r"S(\d+)E(\d+)", text, re.IGNORECASE)
    if match:
        season = match.group(1)
        episode = match.group(2)
        text = text.replace(match.group(0), '')
        return season, episode, text
    
    return None, None, text


def extract_season(text: str):
    SEASON_PATTERNS = [r"Season\s+(\d+)", 
                       r"\bS(\d+)\b",
                       r"(\d+)(?:st|nd|rd|th)\s+Season"
                       ]

    for pattern in SEASON_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            season = int(match.group(1))
            text = text.replace(match.group(0), '').strip()
            return season, text
    
    return 1, text


def extract_episode(text: str):
    EPISODE_PATTERNS = [r"Episode\s+(\d+)",
                        r"\bEP\s*(\d+)\b",
                        r"\bE(\d+)\b",
                        r"(\d+)v\d+",
                        r"\s-\s(\d+)$",
                        r"\s(\d+)$",
                        ]

    for pattern in EPISODE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            episode = int(match.group(1))
            text = text.replace(match.group(0), '').strip()
            return episode, text
    
    # sem número: o releases.pick_best numera esses casos (-1, -2...) por título
    return None, text
    

def extract_token(text: str, tokens: list[str]):
    found = None
    for token in tokens:
        pattern = rf"\b{re.escape(token)}\b"
        if re.search(pattern, text, flags=re.IGNORECASE):
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s{2,}", " ", text, flags=re.IGNORECASE).strip()
            if not found:
                found = token

    return found, text


def extract_parentesis(text: str):
    match = re.search(r"\((.*?)\)", text)

    if not match:
        return None, text

    conteudo = match.group(1)

    text = text.replace(match.group(0), "").strip()

    return conteudo, text


def extract_extras(text: str, tokens: list[str]):
    found = []
    for token in tokens:
        pattern = rf"\b{re.escape(token)}\b"
        if re.search(pattern, text):
            text = re.sub(pattern, "", text)
            text = re.sub(r"\s{2,}", " ", text).strip()
            found.append(token)

    return found, text


def extract_crc32(text: str):
    match = re.search(r"\b[A-F0-9]{8}\b", text)

    if match:
        crc32 = match.group(0)
        text = text.replace(crc32, "").strip()

        return crc32, text

    return None, text




if __name__ == '__main__':
    ...