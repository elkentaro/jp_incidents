import copy
from datetime import datetime, timedelta, timezone
import io
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import linkage_map as module

BASE = Path(__file__).resolve().parents[1]


class LinkageMapTests(unittest.TestCase):
    def test_ranking_counts_unique_descendants_including_intermediates(self):
        nodes = list(range(9))
        edges = [(0, 2, 'affects'), (1, 2, 'affects'), (2, 3, 'affects'),
                 (0, 3, 'affects'), (3, 4, 'affects'), (1, 5, 'affects'),
                 (5, 6, 'same_organization'), (6, 7, 'same_event')]
        counts = module.describe(nodes, edges, unknown=[8])[3]
        self.assertEqual(counts['downstream'], 5)
        self.assertEqual(module.rank_upstream(nodes, edges, counts['downstream']), [
            dict(rank=1, downstream=4, percentage=80.0),
            dict(rank=2, downstream=3, percentage=60.0),
            dict(rank=3, downstream=2, percentage=40.0)])

    def test_ranking_cycles_ties_and_empty_graph(self):
        edges = [(0, 1, 'affects'), (1, 0, 'affects'), (1, 2, 'affects')]
        expected = [dict(rank=1, downstream=2, percentage=66.7),
                    dict(rank=2, downstream=2, percentage=66.7)]
        self.assertEqual(module.rank_upstream([0, 1, 2], edges, 3), expected)
        self.assertEqual(module.rank_upstream([2, 1, 0], edges[::-1], 3), expected)
        self.assertEqual(module.rank_upstream([], [], 0), [])
        self.assertEqual(module.rank_upstream([0, 1], [(0, 1, 'same_event')], 0), [])
        self.assertIn('data-copy="rankingEmpty"', module.ranking_html([]))

    def test_unknown_upstream_is_affected_without_an_edge(self):
        neighbors, roles, _, counts = module.describe([0, 1], [], unknown=[0])
        self.assertEqual(roles, {0: 'downstream', 1: 'unlinked'})
        self.assertEqual(neighbors, {0: set(), 1: set()})
        self.assertEqual(counts['links'], 0)
        self.assertEqual(counts['downstream'], 1)
        self.assertEqual(counts['direct'], 1)

    def test_unknown_status_change_redraws_without_fabricating_links(self):
        module.refresh(self.source, self.root, self.now)
        self.document['incidents'][-1]['upstream_status'] = 'unknown'
        self.source.write_text(json.dumps(self.document))
        self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=1)))
        metadata = json.loads((self.root/'data/linkage-map.json').read_text())
        self.assertEqual(metadata['counts']['links'], 2)
        self.assertEqual(metadata['counts']['downstream'], 2)
        self.assertEqual(metadata['counts']['direct'], 2)

    def test_outside_japan_status_change_redraws_without_fabricating_links(self):
        module.refresh(self.source, self.root, self.now)
        self.document['incidents'][-1]['upstream_status'] = 'outside_japan'
        self.source.write_text(json.dumps(self.document))
        self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=1)))
        metadata = json.loads((self.root/'data/linkage-map.json').read_text())
        self.assertEqual(metadata['counts']['links'], 2)
        self.assertEqual(metadata['counts']['downstream'], 2)
        self.assertEqual(metadata['counts']['direct'], 2)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root/'linkage.template.html').write_text((BASE/'linkage.template.html').read_text())
        self.now = datetime(2026, 10, 26, 0, 0, tzinfo=timezone.utc)
        self.document = {'updated_at': self.now.isoformat(), 'incidents': [
            {'id':'SECRET_A', 'organization':'PRIVATE_ORGANIZATION', 'related':[
                {'incident_id':'SECRET_B','relationship':'affects','evidence_url':'https://private.example/evidence'},
                {'incident_id':'SECRET_B','relationship':'affects'},
                {'incident_id':'WITHDRAWN','relationship':'affects'}]},
            {'id':'SECRET_B','title':'PRIVATE_TITLE','sources':[{'url':'https://private.example/source'}],
             'related':[{'incident_id':'SECRET_A','relationship':'affected_by'},
                        {'incident_id':'SECRET_C','relationship':'same_organization'}]},
            {'id':'SECRET_C','related':[{'incident_id':'SECRET_B','relationship':'same_organization'}]},
            {'id':'SECRET_D','related':[]} ]}
        self.source = self.root/'input.json'
        self.source.write_text(json.dumps(self.document))

    def test_direction_deduplication_and_only_visible_endpoints(self):
        nodes, edges = module.topology(self.document)
        self.assertEqual(edges, [(0, 1, 'affects'), (1, 2, 'same_organization')])
        neighbors, roles, downstream, counts = module.describe(nodes, edges)
        self.assertEqual(counts, dict(incidents=4, linked=3, unlinked=1, links=2, networks=1,
                                     direct=3, upstream=1, standalone=2, downstream=1))
        self.assertEqual(roles, {0:'upstream', 1:'downstream', 2:'related', 3:'unlinked'})

    def test_direct_count_excludes_intermediates_and_counts_each_record_once(self):
        # Two roots share victims; a downstream incident is also an upstream.
        # Separate events linked without causation remain standalone incidents.
        edges = [(0, 2, 'affects'), (1, 2, 'affects'), (2, 3, 'affects'),
                 (0, 3, 'affects'), (4, 5, 'same_organization'), (5, 6, 'same_event')]
        _, roles, _, counts = module.describe(list(range(8)), edges)
        self.assertEqual(roles[2], 'both')
        self.assertEqual(counts['upstream'], 2)
        self.assertEqual(counts['standalone'], 4)
        self.assertEqual(counts['unlinked'], 1)
        self.assertEqual(counts['direct'], 6)
        self.assertEqual(counts['downstream'], 2)
        self.assertEqual(counts['direct'] + counts['downstream'], counts['incidents'])
        self.assertEqual(counts['upstream'] + counts['standalone'], counts['direct'])

    def test_direct_counts_for_empty_unlinked_and_cyclic_graphs(self):
        for nodes, edges, expected in [
                ([], [], (0, 0, 0, 0)),
                ([0, 1, 2], [], (3, 0, 3, 0)),
                ([0, 1], [(0, 1, 'affects'), (1, 0, 'affects')], (0, 0, 0, 2))]:
            with self.subTest(nodes=nodes, edges=edges):
                _, _, _, counts = module.describe(nodes, edges)
                self.assertEqual(tuple(counts[k] for k in ('direct', 'upstream', 'standalone', 'downstream')), expected)

    def test_standalone_nodes_share_map_without_invented_connections(self):
        for document in [self.document, dict(self.document, incidents=[{'id':str(i)} for i in range(20)])]:
            nodes, edges = module.topology(document)
            original_edges = list(edges)
            neighbors, roles, downstream, counts = module.describe(nodes, edges)
            positions = module.layout(nodes, edges, neighbors, downstream)
            self.assertEqual(set(positions), set(nodes))
            self.assertEqual(len(set(positions.values())), len(nodes))
            self.assertEqual(edges, original_edges)
            for node in nodes:
                if roles[node] == 'unlinked':
                    self.assertFalse(neighbors[node])
                    self.assertFalse(any(node in (a, b) for a, b, kind in edges))

    def test_identity_fields_never_reach_rendering_or_outputs(self):
        nodes, edges = module.topology(self.document)
        encoded = json.dumps([nodes, edges])
        self.assertNotIn('SECRET', encoded)
        changed = copy.deepcopy(self.document)
        for row in changed['incidents']:
            row.update(organization='DIFFERENT_ORGANIZATION', title='DIFFERENT_TITLE', sources=[])
        self.assertEqual(module.topology(changed), (nodes, edges))
        self.assertTrue(module.refresh(self.source, self.root, self.now))
        image = Image.open(self.root/'data/linkage-map.png')
        self.assertEqual(image.info, {})
        self.assertEqual(dict(image.getexif()), {})
        self.assertEqual(image.size, (2400, 1440))
        metadata = json.loads((self.root/'data/linkage-map.json').read_text())
        self.assertEqual(set(metadata), {'version','generated_at','source_updated_at','counts',
                                        'image_sha256','page_sha256','topology_sha256','template_sha256',
                                        'top_upstream','image_generated_at'})
        self.assertEqual(metadata['top_upstream'], [dict(rank=1, downstream=1, percentage=100.0)])
        page = (self.root/'linkage.html').read_text()
        for key in ('direct', 'upstream', 'standalone', 'downstream'):
            self.assertIn(f'id="{key}-count">{metadata["counts"][key]}<', page)
        for name in module.OUTPUTS:
            content = (self.root/name).read_bytes()
            for secret in [b'SECRET', b'PRIVATE', b'private.example', b'WITHDRAWN']:
                self.assertNotIn(secret, content)

    def test_large_clusters_reserve_space_from_other_clusters_and_standalone_nodes(self):
        nodes = list(range(260))
        edges = [(0, i, 'affects') for i in range(2, 102)]
        edges += [(1, i, 'affects') for i in range(102, 182)]
        # An intermediary and its clients retain their actual links and roles.
        edges += [(0, 182, 'affects'), (182, 183, 'affects'), (182, 184, 'affects')]
        neighbors, roles, downstream, counts = module.describe(nodes, edges)
        positions = module.layout(nodes, edges, neighbors, downstream)
        self.assertEqual(positions, module.layout(nodes, edges, neighbors, downstream))
        self.assertEqual(set(positions), set(nodes))
        self.assertEqual(roles[182], 'both')
        self.assertEqual(counts['incidents'], len(nodes))
        first_radius = math.dist(positions[0], positions[2])
        second_radius = math.dist(positions[1], positions[102])
        gap = math.dist(positions[0], positions[1]) - first_radius - second_radius
        self.assertGreater(gap, 200)
        # Dense victim rings must leave visible space between individual dots.
        self.assertGreater(min(math.dist(positions[i], positions[i+1]) for i in range(2, 101)), 20)
        for node in range(185, 260):
            self.assertGreater(math.dist(positions[0], positions[node]) - first_radius, 100)

    def test_graph_changes_refresh_immediately_with_unchanged_source_timestamp(self):
        module.refresh(self.source, self.root, self.now)
        # Added victim, changed relationship, removed victim (including withdrawal).
        for change in ('add', 'link', 'remove'):
            with self.subTest(change=change):
                if change == 'add':
                    self.document['incidents'].append({'id':'SECRET_E'})
                elif change == 'link':
                    self.document['incidents'][-1]['related'] = [
                        {'incident_id':'SECRET_D', 'relationship':'affected_by'}]
                else:
                    self.document['incidents'].pop()
                self.source.write_text(json.dumps(self.document))
                self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=1)))
                metadata = json.loads((self.root/'data/linkage-map.json').read_text())
                nodes, edges = module.topology(self.document)
                self.assertEqual(metadata['counts'], module.describe(nodes, edges)[3])

    def test_timestamp_and_identity_only_changes_do_not_redraw(self):
        module.refresh(self.source, self.root, self.now)
        before = (self.root/'data/linkage-map.png').read_bytes()
        self.document['updated_at'] = (self.now+timedelta(minutes=2)).isoformat()
        self.document['incidents'][0]['organization'] = 'Corrected name'
        self.document['incidents'].reverse()
        self.source.write_text(json.dumps(self.document))
        with patch.object(module, 'render', side_effect=AssertionError('Unexpected regeneration')):
            self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=2)))
        metadata = json.loads((self.root/'data/linkage-map.json').read_text())
        self.assertEqual(metadata['source_updated_at'], self.document['updated_at'])
        self.assertEqual(metadata['generated_at'], self.document['updated_at'])
        self.assertEqual(metadata['image_generated_at'], self.now.isoformat())
        self.assertEqual((self.root/'data/linkage-map.png').read_bytes(), before)
        self.assertIn('2026-10-26 00:02 UTC', (self.root/'linkage.html').read_text())
        # Updating the summary must not postpone the image's daily refresh.
        with patch.object(module, 'render', wraps=module.render) as render:
            self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(hours=24)))
            render.assert_called_once()

    def test_template_updates_refresh_immediately(self):
        module.refresh(self.source, self.root, self.now)
        template = self.root/'linkage.template.html'
        template.write_text(template.read_text().replace('About this snapshot', 'Snapshot details'))
        self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=1)))
        self.assertIn('Snapshot details', (self.root/'linkage.html').read_text())

    def test_refresh_24_hour_boundary_preserves_caption_between_updates(self):
        self.assertTrue(module.refresh(self.source, self.root, self.now))
        first = {name:(self.root/name).read_bytes() for name in module.OUTPUTS}
        with patch.object(module, 'render', side_effect=AssertionError('Unexpected regeneration')):
            self.assertFalse(module.refresh(self.source, self.root, self.now+timedelta(hours=24, microseconds=-1)))
        self.assertEqual(first, {name:(self.root/name).read_bytes() for name in module.OUTPUTS})
        self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(hours=24)))
        page = (self.root/'linkage.html').read_text()
        self.assertIn('2026-10-27 00:00 UTC', page)
        self.assertNotIn('2026-10-26 00:00 UTC', page)

    def test_missing_or_corrupt_image_repairs_before_next_deadline(self):
        module.refresh(self.source, self.root, self.now)
        (self.root/'data/linkage-map.png').write_bytes(b'broken')
        self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=10)))
        Image.open(self.root/'data/linkage-map.png').verify()

    def test_version_upgrade_refreshes_counts_before_daily_deadline(self):
        module.refresh(self.source, self.root, self.now)
        path = self.root/'data/linkage-map.json'
        previous = json.loads(path.read_text())
        previous['version'] = module.VERSION - 1
        for key in ('direct', 'upstream', 'standalone', 'downstream'):
            previous['counts'].pop(key)
        path.write_text(json.dumps(previous))
        self.assertTrue(module.refresh(self.source, self.root, self.now+timedelta(minutes=1)))
        current = json.loads(path.read_text())
        self.assertEqual(current['version'], module.VERSION)
        self.assertEqual(current['counts']['direct'], 3)

    def test_invalid_source_does_not_replace_previous_snapshot(self):
        module.refresh(self.source, self.root, self.now)
        before = {name:(self.root/name).read_bytes() for name in module.OUTPUTS}
        self.source.write_text('{invalid')
        with self.assertRaises(ValueError):
            module.refresh(self.source, self.root, self.now+timedelta(minutes=1))
        self.assertEqual(before, {name:(self.root/name).read_bytes() for name in module.OUTPUTS})

    def test_image_has_no_language_specific_text(self):
        from PIL import ImageDraw
        nodes, edges = module.topology(self.document)
        original = ImageDraw.ImageDraw.text
        def reference_only(draw, position, text, *args, **kwargs):
            self.assertEqual(text, module.SITE_URL)
            return original(draw, position, text, *args, **kwargs)
        with patch.object(ImageDraw.ImageDraw, 'text', autospec=True, side_effect=reference_only) as drawing:
            png, counts = module.render(nodes, edges, self.now)
        self.assertEqual(drawing.call_count, 1)
        Image.open(io.BytesIO(png)).verify()

    def test_cycles_and_empty_graph_render(self):
        for document in [dict(self.document, incidents=[]),
                         dict(self.document, incidents=[{'id':'a','related':[{'incident_id':'b','relationship':'affects'}]},
                                                       {'id':'b','related':[{'incident_id':'a','relationship':'affects'}]}])]:
            nodes, edges = module.topology(document)
            png, counts = module.render(nodes, edges, self.now)
            Image.open(io.BytesIO(png)).verify()
            self.assertEqual(counts['incidents'], len(nodes))

    def test_duplicate_ids_are_rejected(self):
        self.document['incidents'].append(self.document['incidents'][0])
        with self.assertRaises(ValueError):
            module.topology(self.document)


if __name__ == '__main__':
    unittest.main()
