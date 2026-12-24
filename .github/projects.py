"""Refresh only the marked block. Never request private repository metadata."""
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

OWNER = 'aliissia'
START = '<!-- projects:start -->'
END = '<!-- projects:end -->'


def public_repos():
    for page in range(1, 101):
        url = (f'https://api.github.com/users/{OWNER}/repos'
               f'?type=owner&sort=full_name&per_page=100&page={page}')
        with urlopen(Request(url, headers={'User-Agent': 'profile-projects'}), timeout=20) as response:
            rows = json.load(response)
        if not isinstance(rows, list):
            raise ValueError('Unexpected GitHub response')
        yield from rows
        if len(rows) < 100:
            return
    raise RuntimeError('Incomplete repository list')


def render(text, repos):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError('Expected exactly one pair of project markers')
    before, rest = text.split(START)
    _, after = rest.split(END)
    manual = (before + after).lower()
    entries = {}
    for repo in repos:
        name = repo['name']
        if (repo['private'] is not False or repo['visibility'] != 'public'
                or repo['fork'] or repo['archived'] or repo['disabled']
                or repo['owner']['login'].lower() != OWNER or name.lower() == OWNER
                or not re.fullmatch(r'[A-Za-z0-9._-]+', name)):
            continue
        url = f'https://github.com/{OWNER}/{name}'
        if re.search(re.escape(url.lower()) + r'/?(?=[)#?\s>]|$)', manual):
            continue
        entries[name.lower()] = f'- [`{name}`]({url})'
    print(f'Additional public projects: {len(entries)}')
    body = ''
    if entries:
        body = '\n## More projects\n\n' + '\n'.join(entries[k] for k in sorted(entries)) + '\n\n'
    return before + START + '\n' + body + END + after


if __name__ == '__main__':
    path = Path('README.md')
    old = path.read_text(encoding='utf-8')
    new = render(old, public_repos())
    if new != old:
        path.write_text(new, encoding='utf-8')
