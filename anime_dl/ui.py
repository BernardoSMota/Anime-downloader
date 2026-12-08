from rich import box
from rich.console import Console
from rich.markup import escape
from rich.table import Table

console = Console()


def has_number(episode):
    return episode is not None and episode >= 0


def show_menu(available_downloads):
    display_index = 1
    download_options = []

    for anime_name, anime_data in available_downloads.items():
        episodios = anime_data['episodes']
        title = (
            f"[bold cyan]{escape(anime_name)}[/] "
            f"[dim]- {anime_data['last_watched']} assistidos[/]"
        )

        if len(episodios) == 0:
            console.print(title)
            console.print('  [dim]Sem novos episódios[/]')
            console.print()
            continue

        has_unnumbered = any(not has_number(ep) for ep in episodios)

        console.print(title)

        table = Table(
            box=box.SIMPLE_HEAD,
            header_style='bold',
            pad_edge=False,
        )
        table.add_column('#', justify='right', style='bold yellow')
        table.add_column('EP', justify='right')
        table.add_column('Grupo')
        table.add_column('Qualidade')
        if has_unnumbered:
            table.add_column('Release', style='dim')

        for ep_number, ep_info in episodios.items():
            releaser = escape(str(ep_info['releaser']))
            quality = escape(str(ep_info['quality'] or '-'))

            if has_number(ep_number):
                ep_label = str(ep_number)
                original = ''
            else:
                ep_label = '[red]?[/]'
                original = escape(ep_info['original'])

            row = [f'{display_index:02d}', ep_label, releaser, quality]
            if has_unnumbered:
                row.append(original)

            table.add_row(*row)
            download_options.append(ep_info)
            display_index += 1

        console.print(table)
        console.print()

    return download_options


def ask_user(download_options):
    if not download_options:
        return [], []

    console.print('[dim]Ex: 1, 3-5  |  !2 baixa tudo, menos o 2  | *2 coloca o 2 como visto, mas sem baixar | Enter para sair[/]')

    while True:
        answer = console.input('[bold green]>[/] ').strip()

        if not answer:
            return [], []

        try:
            selected_eps, exclude, no_download = parse_choices(answer)
        except ValueError as error:
            console.print(f'[red]{escape(str(error))}[/]')
            continue

        invalid = sorted(
            number + 1
            for number in selected_eps | no_download
            if not 0 <= number < len(download_options)
        )
        if invalid:
            console.print(
                f'[red]Número(s) fora da lista: {", ".join(map(str, invalid))}. '
                f'Escolha entre 1 e {len(download_options)}.[/]'
            )
            continue

        break

    if exclude:
        to_download = [
            download
            for index, download in enumerate(download_options)
            if index not in selected_eps and index not in no_download
        ]
    else:
        to_download = [download_options[index] for index in sorted(selected_eps - no_download)]

    to_mark = [download_options[index] for index in sorted(no_download)]

    return to_download, to_mark


def parse_choices(choices: str):
    choices = choices.strip()
    exclude = choices.startswith('!')
    if exclude:
        choices = choices[1:]

    final_result = []
    no_download = []
    for choice in choices.split(','):
        target = final_result
        choice = choice.strip()

        if choice.startswith('*'):
            target = no_download
            choice = choice[1:]

        try:
            if '-' in choice:
                inicio, fim = map(int, choice.split('-'))
            else:
                inicio = fim = int(choice)
        except ValueError:
            raise ValueError(
                f'"{choice}" não é um número nem um intervalo (ex: 3 ou 3-5).'
            ) from None

        if inicio > fim:
            raise ValueError(f'Intervalo invertido: "{choice}" (use {fim}-{inicio}).')

        target.extend(range(inicio, fim + 1))

    final_result = {number - 1 for number in final_result}
    no_download = {number - 1 for number in no_download}
    return final_result, exclude, no_download


if __name__ == '__main__':
    escolhas = '!1-5, 2, 4'
    print(parse_choices(escolhas))