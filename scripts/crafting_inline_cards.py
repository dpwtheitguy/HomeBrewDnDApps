"""Strict, shared checks for locally defined Crafttable offline item cards."""
from urllib.parse import urlsplit

KINDS = ('tabletop-reskin', 'homebrew-design', 'published-equipment')
RESERVED_TITLES = ('Provenance', 'Standard guide price', 'Crafttable availability')


def validate_inline_card(item, catalog_ids):
    """Return an optional validated card; never reinterpret an Armory identity."""
    if 'offline_card' not in item:
        return None
    label = item.get('id', '?') + ': offline_card '

    def require(condition, message):
        if not condition:
            raise ValueError(label + message)

    def nonempty(value):
        return isinstance(value, str) and bool(value.strip())

    def https_url(value):
        if not isinstance(value, str):
            return False
        try:
            url = urlsplit(value)
            return url.scheme == 'https' and bool(url.netloc) and not url.username and not url.password and not any(c.isspace() for c in value)
        except ValueError:
            return False

    card = item['offline_card']
    require(item.get('catalog_item_id') is None, 'cannot override a mapped Armory item')
    require(item.get('id') not in catalog_ids, 'local card ID collides with an Armory identity')
    require(isinstance(card, dict), 'must be an object')
    require(set(card) == {'sections', 'source_urls', 'provenance'}, 'has missing or unknown fields')
    sections = card.get('sections')
    require(isinstance(sections, list) and bool(sections), 'requires nonempty sections')
    titles = set()
    for section in sections:
        require(isinstance(section, dict), 'section must be an object')
        require(set(section) == {'title', 'text'}, 'section has missing or unknown fields')
        require(nonempty(section.get('title')) and nonempty(section.get('text')), 'section title/text must be nonempty strings')
        title = section['title'].strip()
        require(title not in titles and title not in RESERVED_TITLES, 'section title is duplicate or reserved')
        titles.add(title)
    urls = card.get('source_urls')
    require(isinstance(urls, list) and bool(urls) and all(https_url(url) for url in urls), 'requires valid HTTPS source URLs')
    require(len(urls) == len(set(urls)), 'source URLs must be unique')
    provenance = card.get('provenance')
    require(isinstance(provenance, dict), 'requires provenance')
    require(set(provenance) == {'kind', 'base_catalog_id', 'changes'}, 'provenance has missing or unknown fields')
    require(provenance.get('kind') in KINDS, 'has unknown provenance kind')
    require('base_catalog_id' in provenance, 'requires explicit base_catalog_id or null')
    base = provenance['base_catalog_id']
    require(base is None or (isinstance(base, str) and base in catalog_ids), 'has unresolved base_catalog_id')
    require(provenance['kind'] != 'tabletop-reskin' or base is not None, 'tabletop-reskin requires a published base identity')
    require(nonempty(provenance.get('changes')), 'requires explicit provenance changes')
    return card
