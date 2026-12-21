# Anime-downloader

Ferramenta de terminal que acompanha os lançamentos dos animes que você assiste.
Ela consulta o [AniList](https://anilist.co) para descobrir os nomes de cada anime, busca os
episódios novos no feed RSS do [Nyaa](https://nyaa.si), escolhe a melhor release de cada episódio
e envia os que você selecionar para o qBittorrent.

<!-- Adicione aqui uma captura de tela ou GIF do menu:
![Menu de episódios](docs/menu.png)
-->

## Como funciona

1. Você mantém uma lista de animes em `data/watchlist.json`.
2. O AniList fornece o nome principal e os sinônimos de cada anime (cacheados em `data/anime_cache.json`).
3. Cada nome é buscado no RSS do Nyaa.
4. Cada título é interpretado (grupo, qualidade, temporada, episódio) e só releases de grupos
   confiáveis entram. Batches são ignorados.
5. Para cada episódio, a melhor release é escolhida por uma pontuação (grupo + qualidade) e, no
   empate, pelo número de seeders.
6. Um menu no terminal mostra os episódios novos de cada anime, e você escolhe quais baixar.
7. Os magnets escolhidos são adicionados ao qBittorrent, e o episódio é marcado como visto.

Releases sem número no título (especiais, OVAs) aparecem com `?` no menu e são lembradas pelo
título, para não reaparecerem depois de baixadas ou marcadas.

## Requisitos

- Python 3.10 ou superior
- qBittorrent com a Interface Web ativada (veja [Configuração](#1-ativar-a-interface-web-do-qbittorrent))

## Instalação

```bash
git clone https://github.com/BernardoSMota/Anime-downloader.git
cd Anime-downloader

python -m venv venv
# Windows: venv\Scripts\activate    |    Linux/macOS: source venv/bin/activate

pip install -e .
```

## Configuração

### 1. Ativar a Interface Web do qBittorrent

O programa fala com o qBittorrent pela API da Interface Web (WebUI), que vem desativada por padrão.

1. Abra o qBittorrent e vá em **Ferramentas > Opções** (`Alt+O`).
2. Abra a aba **Interface Web** (*Web UI*).
3. Marque **Interface de usuário Web (controle remoto)**.
4. Confira o **Endereço IP** (`*` ou `127.0.0.1` para uso local) e a **Porta** (padrão `8080`). Esse
   endereço e essa porta formam o `QBIT_HOST`, por exemplo `http://localhost:8080`.
5. Em **Autenticação**, defina um **Nome de usuário** e uma **Senha** próprios e clique em
   **Aplicar**. Eles vão para `QBIT_USERNAME` e `QBIT_PASSWORD`.

Para conferir, abra `http://localhost:8080` no navegador: deve aparecer a tela de login do qBittorrent.

Observações:

- Se a senha ficou como a temporária que o qBittorrent mostra a cada inicialização em versões
  recentes, ela muda sempre. Defina uma senha fixa no passo 5.
- Se a opção *Ignorar autenticação para clientes no localhost* estiver marcada, o qBittorrent
  aceita qualquer login vindo da própria máquina. O programa continua funcionando, mas o usuário e
  a senha não são verificados.
- Depois de várias tentativas de login erradas, o qBittorrent bloqueia o seu IP por um tempo
  (opção *Banir cliente após falhas consecutivas*). Se isso acontecer, reinicie o qBittorrent.
- Se ativar *Usar HTTPS*, comece o `QBIT_HOST` com `https://`.
- Para usar o qBittorrent de outro computador, coloque o IP dele em `QBIT_HOST` e libere a porta.
  Use uma senha forte e evite expor a porta à internet.
- A categoria (`QBIT_CATEGORY`) pode ser criada antes em **Categorias** na lista lateral do
  qBittorrent, com a pasta onde os episódios devem ser salvos. O qBittorrent grava cada torrent
  adicionado na pasta da categoria.

Problemas comuns:

| Mensagem do programa | Causa provável |
| --- | --- |
| `Usuário ou senha do qBittorrent recusados` | `QBIT_USERNAME` ou `QBIT_PASSWORD` errados no `.env` |
| `Não foi possível conectar em ...` | qBittorrent fechado, Interface Web desativada, porta ou `QBIT_HOST` errados |
| `Variáveis ausentes: ...` | `.env` não existe ou não está na pasta onde o programa roda |

### 2. Arquivo `.env`

Copie `.env.example` para `.env` e preencha:

```env
QBIT_HOST=http://localhost:8080
QBIT_USERNAME=seu_usuario
QBIT_PASSWORD=sua_senha
QBIT_CATEGORY=Animes
```

| Variável | Obrigatória | Descrição |
| --- | --- | --- |
| `QBIT_USERNAME` | sim | Usuário da Interface Web do qBittorrent |
| `QBIT_PASSWORD` | sim | Senha da Interface Web (se tiver espaço ou `#`, use aspas simples) |
| `QBIT_HOST` | não | Endereço da Interface Web (padrão `http://localhost:8080`) |
| `QBIT_CATEGORY` | não | Categoria dos torrents adicionados (padrão `Animes`) |
| `QBIT_EXE_PATH` | não | Caminho do `qbittorrent.exe`. Se definido, o programa abre o qBittorrent e o fecha ao terminar os downloads (o fechamento automático usa `taskkill`, então só funciona no Windows) |
| `LOG_LEVEL` | não | `DEBUG`, `INFO`, `WARNING` (padrão), `ERROR` ou `CRITICAL` |

O `.env` não deve ser commitado (já está no `.gitignore`). Variáveis de ambiente do sistema têm
prioridade sobre o `.env`.

### Lista de animes

Na primeira execução o programa cria `data/watchlist.json` vazio. Preencha com os nomes dos animes,
como no exemplo `data/watchlist.example.json`:

```json
[
    "One Piece",
    "Black Clover season 2"
]
```

Animes que você remover da lista também saem do cache.

## Uso

Execute a partir da pasta do projeto (é onde ficam o `.env` e a pasta `data/`):

```bash
anime-dl
# ou
python -m anime_dl
```

O programa mostra uma tabela por anime e pede a sua escolha:

| Entrada | Efeito |
| --- | --- |
| `1, 3-5` | baixa os itens 1, 3, 4 e 5 |
| `!2` | baixa tudo, menos o item 2 |
| `*2` ou `*1-3` | marca como visto, **sem baixar** |
| Enter | sai sem fazer nada |

As formas podem ser combinadas, por exemplo `1-4, *5`. Entradas inválidas (letras, números fora da
lista, intervalos invertidos) mostram o erro e pedem de novo.

O cache é atualizado assim que os torrents são adicionados ao qBittorrent, sem esperar o fim do
download.

## Escolha das releases

- Só entram releases de grupos confiáveis: `Erai-raws`, `Judas`, `DKB`, `WF` e `ToonsHub`
  (lista `TRUSTED_RELEASERS` em `anime_dl/release_parser.py`).
- Torrents com menos de 10 seeders são descartados.
- A pontuação soma o grupo (Erai-raws 40, DKB 30, Judas 20, ToonsHub 10) e a qualidade
  (2160p 500, 1440p 400, 1080p 300, 720p 200, 480p 100). Os valores ficam em `anime_dl/score.py`.

## Logs

A tela mostra só o que importa para você (menu, tempo de busca, progresso). Diagnósticos usam o
módulo `logging`. Para ver o que foi buscado e por que títulos foram descartados:

```env
LOG_LEVEL=DEBUG
```

## Estrutura do projeto

```
anime_dl/
├── __main__.py        # python -m anime_dl
├── main.py            # fluxo principal
├── config.py          # variáveis de ambiente e logging
├── anilist.py         # nomes e sinônimos (AniList, GraphQL)
├── scraper.py         # busca no RSS do Nyaa
├── release_parser.py  # interpreta o título de cada release
├── score.py           # pontuação das releases
├── releases.py        # busca de todos os animes e escolha da melhor release
├── cache.py           # watchlist e anime_cache.json
├── ui.py              # menu no terminal (rich)
└── qbit.py            # integração com o qBittorrent
data/                  # watchlist.json e anime_cache.json (locais, fora do Git)
```

## Aviso

Este projeto é uma ferramenta pessoal de organização. Ele não hospeda nem distribui conteúdo e não
tem relação com AniList, Nyaa ou qBittorrent. Cada pessoa é responsável por usar a ferramenta de
acordo com a lei do seu país e com os termos de uso dos serviços consultados.