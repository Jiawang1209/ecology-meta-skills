"""Small 1.1 adapter; the 1.0 parser and its link discovery remain frozen."""

import re
from urllib.parse import parse_qsl, urlsplit
from xml.etree import ElementTree as ET

from supplement_discovery import doi, parse


def main_article_ids(text, kind):
    """Only /article/front/article-meta/article-id identifies the main article."""
    root = ET.fromstring(text)
    tag = lambda node: node.tag.rsplit('}', 1)[-1]
    if tag(root) != 'article':
        return []
    nodes = [root]
    for name in ('front', 'article-meta', 'article-id'):
        nodes = [child for node in nodes for child in node if tag(child) == name]
    return [''.join(node.itertext()).strip() for node in nodes if node.get('pub-id-type') == kind]


def pmc_ids(text):
    values = [value.upper() for value in main_article_ids(text, 'pmcid')]
    return [value if value.startswith('PMC') else 'PMC'+value for value in values]


def plos_supplement(url, owner_doi):
    """The observed PLOS ONE endpoint only; no filename/extension inference."""
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.netloc != 'journals.plos.org'
            or parts.path != '/plosone/article/file' or parts.fragment
            or not re.fullmatch(r'10\.1371/journal\.pone\.[0-9]+', owner_doi)):
        return False
    try:
        pairs = parse_qsl(parts.query, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        return False
    if len(pairs) != 2 or sorted(key for key, _ in pairs) != ['id', 'type']:
        return False
    query = dict(pairs)
    return query['type'] == 'supplementary' and bool(re.fullmatch(re.escape(owner_doi)+r'\.s[0-9]{3}', query['id']))


def parse_source(kind, text, url, owner_doi):
    links, identities = parse(kind, text, url)
    if kind == 'jats':
        identities = [doi(value) for value in main_article_ids(text, 'doi')]
    # A nested JATS identity or identity-free HTML cannot authorize the endpoint.
    if identities and all(doi(value) == owner_doi for value in identities):
        for item in links:
            if item['kind'] == 'landing' and item['url'] and plos_supplement(item['url'], owner_doi):
                item.update(kind='attachment', filename=None)
    return links, identities
