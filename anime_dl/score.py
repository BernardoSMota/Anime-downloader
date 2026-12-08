RELEASER_SCORE = {
    "Erai-raws": 40,
    "DKB": 30,
    "Judas": 20,
    "ToonsHub": 10,
    "WF": 5
}

QUALITY_SCORE = {
    "2160p": 500,
    "1440p": 400,
    "1080p": 300,
    "720p": 200,
    "480p": 100,
}

def calculate_score(infos):
    releaser = infos.get('releaser')
    quality = infos.get('quality')

    total_score = 0
    total_score += RELEASER_SCORE.get(releaser, 0)
    total_score += QUALITY_SCORE.get(quality, 0)

    return total_score


if __name__ == '__main__':
    a = {'original': '[Judas] Tensei Shitara Slime Datta Ken 4th Season - 14 [1080p CR WEBRip HEVC AAC][MultiSub][4957E593]',
        'releaser': 'Judas', 'quality': '1080p', 'source': 'CR', 'release_type': 'WEBRip', 'video_codec': 'HEVC', 
        'audio_codec': 'AAC', 'bit_depth': None, 'hdr': None, 'subtitle': 'MultiSub', 'dub': None, 
        'season': 1, 'episode': 14, 'extras': None
        }

    calculate_score(a)

