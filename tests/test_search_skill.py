"""Source/delivery resource integrity tests; these do not certify AI behavior.

Public test helpers for current trusted source/delivered checks:
validate_markdown_links(root, owners, *, delivered=False) -> link receipts;
validate_search_resources(root, *, delivered=False) -> resource/link inventory.
Only literal inline Markdown links are resolved, relative to their owning file.
External HTTP(S) URLs are syntax only and never fetched. Code spans/commands are
not implicit links. Delivered omissions are a finite owner/target pair set.
Controlled fixture clones are test-owned; no original instruction is mutated.
"""
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SEARCH = 'skills/ecology-literature-search/'
SKILL = SEARCH + 'SKILL.md'
METADATA = SEARCH + 'agents/openai.yaml'
WORKFLOW = SEARCH + 'references/search-workflow.md'
RIS_REFERENCE = SEARCH + 'references/ris-import.md'
SCREENING_REFERENCE = SEARCH + 'references/screening.md'
AUDIT_REFERENCE = SEARCH + 'references/search-audit.md'
ROUTER = 'skills/README.md'
EXTRACTION = 'skills/ecology-meta-extraction/SKILL.md'
SCRIPT_NAMES = ('search_contract.py', 'search_records.py', 'epmc_search.py',
                'ris_parser.py', 'ris_contract.py', 'ris_import.py',
                'screening_contract.py', 'screening_registry.py', 'screening_decisions.py', 'screening_bridge.py', 'search_audit.py')
SCRIPTS = tuple(SEARCH + 'scripts/' + name for name in SCRIPT_NAMES)
EXAMPLES = ('examples/search-records/protocol.json', 'examples/search-records/export.csv',
            'examples/epmc-search/protocol.json', 'examples/search-ris/protocol.json',
            'examples/search-ris/export.ris', 'examples/screening/run_demo.py')
OWNED_MARKDOWN = (SKILL, WORKFLOW, RIS_REFERENCE, SCREENING_REFERENCE, AUDIT_REFERENCE, ROUTER)
MANDATORY = (SKILL, METADATA, WORKFLOW, RIS_REFERENCE, SCREENING_REFERENCE, AUDIT_REFERENCE, ROUTER, *SCRIPTS, EXTRACTION, *EXAMPLES)
# Only this actual literal legacy link is omitted from the portable delivery.
# The old tabular validator is an inline code/command, not a Markdown link;
# its omission remains explicitly named by the existing portable guide.
OMITTED_DELIVERY_LINKS = frozenset({
    ('skills/ecology-meta-extraction/references/batch-workflow.md',
     '../../../docs/superpowers/plans/2026-11-04-v3.4-batch-evaluation.md'),
})
LINK = re.compile(r'\[[^\]\n]*\]\(([^)\n]+)\)')


class ResourceError(ValueError):
    pass


def _regular(root, relative):
    root = Path(root)
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ResourceError('symlink resource: ' + str(relative))
    path = Path(os.path.abspath(str(path)))
    try:
        path.relative_to(root)
    except ValueError:
        raise ResourceError('link escapes resource root: ' + str(relative))
    if not path.exists() or not stat.S_ISREG(path.stat().st_mode):
        raise ResourceError('missing regular resource: ' + str(relative))
    return path


def _anchors(markdown):
    counts, result = {}, set()
    for heading in re.findall(r'^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$', markdown, re.MULTILINE):
        heading = re.sub(r'<[^>]+>', '', heading).strip().lower()
        slug = re.sub(r'[^\w\- ]', '', heading).replace(' ', '-')
        suffix = counts.get(slug, 0)
        counts[slug] = suffix + 1
        result.add(slug if suffix == 0 else slug + '-' + str(suffix))
    return result


def validate_markdown_links(root, owners, *, delivered=False):
    """Resolve literal local links and heading anchors, never network URLs."""
    root = Path(root)
    receipts = []
    for owner in owners:
        document = _regular(root, owner).read_text(encoding='utf-8')
        for match in LINK.finditer(document):
            target = match.group(1)
            if target.startswith('<') and target.endswith('>'):
                target = target[1:-1]
            # Our owned docs use literal targets, without Markdown title suffixes.
            parsed = urlsplit(target)
            if parsed.scheme in ('https', 'http'):
                if not parsed.netloc:
                    raise ResourceError('invalid external URL in ' + owner)
                receipts.append({'owner': owner, 'target': target, 'external': True})
                continue
            if parsed.scheme or parsed.netloc or parsed.query or not target:
                raise ResourceError('unsupported literal link in ' + owner + ': ' + target)
            if delivered and (owner, target) in OMITTED_DELIVERY_LINKS:
                receipts.append({'owner': owner, 'target': target, 'omitted': True})
                continue
            path_part = unquote(parsed.path)
            if Path(path_part).is_absolute():
                raise ResourceError('absolute local link in ' + owner)
            relative = str(Path(owner).parent / path_part) if path_part else owner
            resolved = _regular(root, relative)
            relative = resolved.relative_to(root).as_posix()
            if parsed.fragment:
                anchor = unquote(parsed.fragment)
                if resolved.suffix.lower() != '.md' or anchor not in _anchors(resolved.read_text(encoding='utf-8')):
                    raise ResourceError('missing target anchor in ' + owner + ': ' + target)
            receipts.append({'owner': owner, 'target': target, 'path': relative,
                             'anchor': unquote(parsed.fragment) if parsed.fragment else None})
    return receipts


def _interface(metadata):
    """Read the three required quoted interface fields without third-party YAML."""
    required = {'display_name', 'short_description', 'default_prompt'}
    found, section, seen_interface = {}, None, False
    for line in metadata.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        top = re.fullmatch(r'([A-Za-z_]+):\s*', line)
        if top:
            section = top.group(1)
            if section == 'interface':
                if seen_interface:
                    raise ResourceError('duplicate interface metadata')
                seen_interface = True
            continue
        field = re.fullmatch(r'  ([A-Za-z_]+):\s*(.*?)\s*', line)
        if field is None:
            raise ResourceError('unsupported host metadata layout')
        key, raw = field.groups()
        if section == 'policy' and key == 'allow_implicit_invocation':
            if raw != 'true':
                raise ResourceError('search metadata must retain normal implicit invocation')
        if section != 'interface' or key not in required:
            continue  # Optional interface icons/dependencies are not required.
        if key in found:
            raise ResourceError('duplicate interface field: ' + key)
        try:
            if raw.startswith('"') and raw.endswith('"'):
                value = json.loads(raw)
            elif len(raw) >= 2 and raw.startswith("'") and raw.endswith("'"):
                value = raw[1:-1].replace("''", "'")
            else:
                raise ValueError('required quoted scalar')
        except ValueError:
            raise ResourceError('interface field must be quoted text: ' + key)
        if type(value) is not str or not value.strip():
            raise ResourceError('interface field must be nonempty text: ' + key)
        found[key] = value
    if set(found) != required:
        raise ResourceError('metadata requires three quoted interface fields')
    if re.search(r'\$ecology-literature-search(?![\w-])', found['default_prompt']) is None:
        raise ResourceError('default_prompt must name $ecology-literature-search')
    return found


def validate_search_resources(root, *, delivered=False):
    """Check resources and route graph, preserving each owning-file link base."""
    root = Path(root)
    for name in MANDATORY:
        _regular(root, name)
    skill = (root / SKILL).read_text(encoding='utf-8')
    front = re.match(r'\A---\n(.*?)\n---\n', skill, re.DOTALL)
    if front is None or not re.search(r'^name: ecology-literature-search\s*$', front.group(1), re.MULTILINE):
        raise ResourceError('search SKILL frontmatter name mismatch')
    if not re.search(r'^description:\s*\S.+$', front.group(1), re.MULTILINE):
        raise ResourceError('search SKILL requires a description')
    _interface((root / METADATA).read_text(encoding='utf-8'))
    links = validate_markdown_links(root, OWNED_MARKDOWN, delivered=delivered)
    by_owner = {owner: {link['path'] for link in links if link['owner'] == owner and 'path' in link}
                for owner in OWNED_MARKDOWN}
    if not {WORKFLOW, RIS_REFERENCE, SCREENING_REFERENCE, AUDIT_REFERENCE, EXTRACTION}.issubset(by_owner[SKILL]):
        raise ResourceError('search SKILL must route to both references and sibling extraction entrypoint')
    if not {SKILL, EXTRACTION}.issubset(by_owner[ROUTER]):
        raise ResourceError('skills router must link both independent entrypoints')
    reference_targets = by_owner[WORKFLOW] | by_owner[RIS_REFERENCE] | by_owner[SCREENING_REFERENCE] | by_owner[AUDIT_REFERENCE]
    if not set(SCRIPTS).issubset(reference_targets):
        raise ResourceError('search references must link all actual scripts')
    if not set(EXAMPLES).issubset(reference_targets):
        raise ResourceError('search references must link all six explicit synthetic example resources')
    return {'resources': list(MANDATORY), 'links': links}


def controlled_fixture(root):
    """Create a test-owned route graph; actual scripts are copied, never executed."""
    root = Path(root)
    for name in MANDATORY:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name in SCRIPTS or name == EXTRACTION or name in EXAMPLES[:3] or name == EXAMPLES[5]:
            shutil.copyfile(ROOT / name, path)
    (root / SKILL).write_text('''---
name: ecology-literature-search
description: Test-owned route graph fixture.
---
# Search
[Workflow](references/search-workflow.md#protocol)
[RIS](references/ris-import.md#rules)
[Screening](references/screening.md#checkpoint)
[Audit](references/search-audit.md)
[Local papers](../ecology-meta-extraction/SKILL.md)
''', encoding='utf-8')
    (root / METADATA).write_text('''interface:
  display_name: "Search"
  short_description: "Test fixture"
  default_prompt: "Use $ecology-literature-search for this task."
''', encoding='utf-8')
    (root / WORKFLOW).write_text('# Protocol\n' + '\n'.join('[script](../scripts/' + n + ')' for n in SCRIPT_NAMES[:3]) + '\n' + '\n'.join('[example](../../../' + n + ')' for n in EXAMPLES[:3]) + '\n[RIS](ris-import.md#rules)\n', encoding='utf-8')
    (root / RIS_REFERENCE).write_text('# Rules\n' + '\n'.join('[script](../scripts/' + n + ')' for n in SCRIPT_NAMES[3:6]) + '\n' + '\n'.join('[example](../../../' + n + ')' for n in EXAMPLES[3:5]) + '\n[Remote](https://example.invalid/evidence#not-fetched)\n', encoding='utf-8')
    (root / SCREENING_REFERENCE).write_text('# Checkpoint\n' + '\n'.join('[script](../scripts/' + n + ')' for n in SCRIPT_NAMES[6:]) + '\n[example](../../../examples/screening/run_demo.py)\n', encoding='utf-8')
    (root / AUDIT_REFERENCE).write_text('# Audit\n[script](../scripts/search_audit.py)\n', encoding='utf-8')
    (root / ROUTER).write_text('# Skills\n[Search](ecology-literature-search/SKILL.md)\n[Extraction](ecology-meta-extraction/SKILL.md)\n', encoding='utf-8')
    shutil.copyfile(ROOT / EXAMPLES[0], root / EXAMPLES[3])
    (root / EXAMPLES[4]).write_bytes(b'TY - JOUR\nTI - Explicit synthetic fixture\nER -\n')
    return root


class SearchSkillSourceTests(unittest.TestCase):
    def test_000_actual_search_entrypoint_and_closed_resources_exist(self):
        # First actual RED must be a missing resource assertion, not an import error.
        self.assertTrue((ROOT / SKILL).is_file(), 'missing independent search SKILL.md entrypoint')
        result = validate_search_resources(ROOT)
        self.assertEqual(set(result['resources']), set(MANDATORY))

    @unittest.skipUnless((ROOT / 'examples/search-ris/export.ris').is_file(), 'RIS example not yet deployed; missing entrypoint assertion is the RED')
    def test_actual_synthetic_examples_satisfy_current_protocol_and_ris_recipe(self):
        sys.path.insert(0, str(ROOT / SEARCH / 'scripts'))
        contract = importlib.import_module('search_contract')
        parser = importlib.import_module('ris_parser')
        protocol = contract.validate_protocol(contract.load_json((ROOT / EXAMPLES[3]).read_bytes(), 'synthetic RIS protocol'))
        raw = (ROOT / EXAMPLES[4]).read_bytes()
        records = parser.parse_ris(raw, limits={name: protocol['resource_policy'][name] for name in ('max_import_bytes', 'max_import_records', 'max_field_chars')})
        self.assertTrue(records['occurrences'])
        self.assertEqual(protocol['human_approval_status'], 'pending_researcher')


class ControlledResourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = controlled_fixture(Path(self.temp.name).resolve() / 'source')

    def test_controlled_positive_source_and_delivered_graph(self):
        source = validate_search_resources(self.root)
        delivered = validate_search_resources(self.root, delivered=True)
        self.assertEqual(source, delivered)
        self.assertTrue(any(link.get('anchor') == 'protocol' for link in source['links']))
        self.assertTrue(any(link.get('external') for link in source['links']))

    def test_every_mandatory_missing_or_symlink_resource_rejects(self):
        for relative in MANDATORY:
            with self.subTest(relative=relative):
                path = self.root / relative
                data = path.read_bytes()
                path.unlink()
                with self.assertRaisesRegex(ResourceError, 'missing regular resource'):
                    validate_search_resources(self.root)
                outside = self.root.parent / 'outside-resource'
                outside.write_bytes(data)
                path.symlink_to(outside)
                with self.assertRaisesRegex(ResourceError, 'symlink resource'):
                    validate_search_resources(self.root)
                path.unlink()
                path.write_bytes(data)

    def test_symlink_ancestor_and_special_resource_reject(self):
        scripts = self.root / SEARCH / 'scripts'
        moved = scripts.with_name('scripts-real')
        scripts.rename(moved)
        scripts.symlink_to(moved, target_is_directory=True)
        with self.assertRaisesRegex(ResourceError, 'symlink resource'):
            validate_search_resources(self.root)
        scripts.unlink()
        moved.rename(scripts)
        if hasattr(os, 'mkfifo'):
            source = self.root / EXAMPLES[4]
            source.unlink()
            os.mkfifo(source)
            with self.assertRaisesRegex(ResourceError, 'missing regular resource'):
                validate_search_resources(self.root)

    def test_link_relative_to_owner_not_skill_or_checkout(self):
        path = self.root / WORKFLOW
        original = path.read_text(encoding='utf-8')
        # This target exists under skill root, but is wrong relative to this ref.
        path.write_text(original.replace('../scripts/search_records.py', 'scripts/search_records.py'), encoding='utf-8')
        with self.assertRaisesRegex(ResourceError, 'missing regular resource'):
            validate_search_resources(self.root)
        path.write_text(original.replace('../scripts/search_records.py', '../../../skills/ecology-literature-search/scripts/search_records.py'), encoding='utf-8')
        self.assertTrue(validate_search_resources(self.root))

    def test_missing_literal_target_and_wrong_heading_anchor_reject(self):
        path = self.root / SKILL
        original = path.read_text(encoding='utf-8')
        for modified in [original.replace('#protocol', '#missing-heading'),
                         original + '\n[missing](references/missing.md)\n',
                         original + '\n[bad script anchor](scripts/ris_import.py#main)\n']:
            with self.subTest(modified=modified):
                path.write_text(modified, encoding='utf-8')
                with self.assertRaises(ResourceError):
                    validate_search_resources(self.root)
        path.write_text(original, encoding='utf-8')
        target = self.root / WORKFLOW
        target.write_text(target.read_text(encoding='utf-8').replace('# Protocol', '# Changed heading'), encoding='utf-8')
        with self.assertRaisesRegex(ResourceError, 'missing target anchor'):
            validate_search_resources(self.root)

    def test_router_and_source_script_links_are_required(self):
        for relative, fragment in [(ROUTER, '[Extraction](ecology-meta-extraction/SKILL.md)'),
                                   (SKILL, '[Local papers](../ecology-meta-extraction/SKILL.md)'),
                                   (RIS_REFERENCE, '[script](../scripts/ris_parser.py)'),
                                   (RIS_REFERENCE, '[example](../../../examples/search-ris/export.ris)')]:
            path = self.root / relative
            original = path.read_text(encoding='utf-8')
            self.assertIn(fragment, original)
            path.write_text(original.replace(fragment, ''), encoding='utf-8')
            with self.subTest(relative=relative, fragment=fragment), self.assertRaises(ResourceError):
                validate_search_resources(self.root)
            path.write_text(original, encoding='utf-8')

    def test_metadata_prompt_name_required_fields_and_implicit_default(self):
        path = self.root / METADATA
        original = path.read_text(encoding='utf-8')
        bad = [original.replace('$ecology-literature-search', '$ecology-meta-extraction'),
               original.replace('$ecology-literature-search', '$ecology-literature-search-extra'),
               original.replace('  display_name: "Search"\n', ''),
               original.replace('  short_description: "Test fixture"', '  short_description: Test fixture'),
               original + 'policy:\n  allow_implicit_invocation: false\n']
        for metadata in bad:
            path.write_text(metadata, encoding='utf-8')
            with self.subTest(metadata=metadata), self.assertRaises(ResourceError):
                validate_search_resources(self.root)
        for metadata in [original, original + 'policy:\n  allow_implicit_invocation: true\n',
                         original.replace('  display_name: "Search"', '  display_name: "Renamed display"\n  icon_small: "./unused-optional.svg"')]:
            path.write_text(metadata, encoding='utf-8')
            self.assertTrue(validate_search_resources(self.root))

    def test_wrong_frontmatter_name_or_missing_description_rejects(self):
        path = self.root / SKILL
        original = path.read_text(encoding='utf-8')
        for modified in [original.replace('name: ecology-literature-search', 'name: wrong-skill'),
                         original.replace('description: Test-owned route graph fixture.\n', '')]:
            path.write_text(modified, encoding='utf-8')
            with self.subTest(modified=modified), self.assertRaises(ResourceError):
                validate_search_resources(self.root)

    def test_delivery_omission_is_exact_owner_and_literal_target_only(self):
        owner, omitted = next(iter(OMITTED_DELIVERY_LINKS))
        path = self.root / owner
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('[historical development plan](' + omitted + ')\n', encoding='utf-8')
        self.assertTrue(validate_markdown_links(self.root, [owner], delivered=True)[0]['omitted'])
        with self.assertRaises(ResourceError):
            validate_markdown_links(self.root, [owner])
        # Same text in another owner, or a plausible nearby missing target, fails.
        (self.root / RIS_REFERENCE).write_text(path.read_text(encoding='utf-8'), encoding='utf-8')
        with self.assertRaises(ResourceError):
            validate_markdown_links(self.root, [RIS_REFERENCE], delivered=True)
        path.write_text('[other](../../../docs/superpowers/plans/not-allowlisted.md)\n', encoding='utf-8')
        with self.assertRaises(ResourceError):
            validate_markdown_links(self.root, [owner], delivered=True)

    def test_absolute_and_escaping_local_links_reject(self):
        path = self.root / RIS_REFERENCE
        for target in ['/etc/hosts', '../../../../outside.txt', 'file:///etc/hosts']:
            path.write_text('[bad](' + target + ')\n', encoding='utf-8')
            with self.subTest(target=target), self.assertRaises(ResourceError):
                validate_markdown_links(self.root, [RIS_REFERENCE])


if __name__ == '__main__':
    unittest.main()
