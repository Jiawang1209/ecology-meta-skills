"""Finite L2a compatibility authority, independent of runtime execution."""
import hashlib
import json
import unittest
import test_batch_jobs
import trusted_artifact_profiles as profiles


from test_usability_compatibility import pre_blind_authority

reviewed = pre_blind_authority()

class LocalCompatibilityTests(unittest.TestCase):
    def test_whole_authority_and_preserved_old_cohort(self):
        self.assertEqual(sum(len(v['pins']) for v in [v for k,v in reviewed.LEGACY_RUNTIMES.items() if not k.startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))])+sum(len(v['pins']) for v in [v for k,v in reviewed.LEGACY_ARCHIVES.items() if not k.startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))]),1415)
        self.assertEqual(len([p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p)]),208)
        self.assertEqual(len([p for p in reviewed.V1_CREATOR_PROFILES if not p[0].startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))]),11)
        old={k:getattr(reviewed if k in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES','ALLOWED_PAIRS','V1_CREATOR_PROFILES') else profiles,k) for k in ('ALLOWED_PAIRS','COLLECTION_DERIVATION','CONTRACTS','DERIVATION','LEGACY_ARCHIVES','LEGACY_RUNTIMES','POLICY','V1_CREATOR_PROFILES')}
        old['LEGACY_RUNTIMES']={k:v for k,v in old['LEGACY_RUNTIMES'].items() if k not in ('legacy-l2a-pre-runtime','legacy-l2b-pre-runtime','legacy-pilot-pre-runtime','legacy-semantic-pre-runtime','legacy-delivery-pre-runtime','legacy-tenpaper-pre-runtime')}
        old['LEGACY_ARCHIVES']={k:v for k,v in old['LEGACY_ARCHIVES'].items() if not k.startswith(('legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))}
        old['ALLOWED_PAIRS']=sorted(p for p in old['ALLOWED_PAIRS'] if not any(x.startswith(('legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for x in p))
        old['V1_CREATOR_PROFILES']=[p for p in old['V1_CREATOR_PROFILES'] if p[0] not in ('legacy-l2a-pre-runtime','legacy-l2b-pre-runtime','legacy-pilot-pre-runtime','legacy-semantic-pre-runtime','legacy-delivery-pre-runtime','legacy-tenpaper-pre-runtime')]
        self.assertEqual(hashlib.sha256(json.dumps(old,sort_keys=True,separators=(',',':'),default=sorted).encode()).hexdigest(),'abb1c8bb46fcdc94ae7ddc749e9948a4e2e1b841a180e38d5667ff86b4141bbe')
        with self.assertRaises(ValueError):profiles.admit_pair('legacy-l2a-pre-runtime','legacy-a0-collection','batch-collection/1','b3-replay-index/1')

    def test_exact_parent_inventories_pairs_and_creator(self):
        parent='6fcef0c06a9081c0c370d93732dfd3cc3924598e'
        expected={'runtime':(48,'0b32f470ce2c0dfc892fc67f81e56263cf5cfb9ae4a6dc5609d468b267c418a9'),'collection':(35,'783c6250720be6e17ac7de932a16618b10a1997a4c8825e555177a0fa08c2a76'),'predictions':(36,'143c74f3b007f70a5352df1257fa15f7ce5006acb0edfc1125055062d39bde4d')}
        for kind,(count,sha) in expected.items():
            profile=(reviewed.LEGACY_RUNTIMES if kind=='runtime' else reviewed.LEGACY_ARCHIVES)['legacy-l2a-pre-'+kind]
            self.assertEqual(profile['source_commit'],parent);self.assertEqual(len(profile['pins']),count)
            self.assertEqual(hashlib.sha256(json.dumps(profile['pins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),sha)
        self.assertEqual({p for p in reviewed.ALLOWED_PAIRS if any(v.startswith('legacy-l2a-pre-') for v in p) and not any(v.startswith(('legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p)},set([('legacy-a0-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-a0-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-b4a008-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-b4a008-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-b4b1-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-b4b1-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-b4b2-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-b4b2-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-c423-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-c423-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-f7-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-f7-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-k0-pre-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-k0-pre-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-l1-pre-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-l1-pre-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-l1b-b2-pre-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-l1b-b2-pre-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-l1b-pre-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-l1b-pre-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-l2a-pre-runtime', 'current-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-l2a-pre-runtime', 'current-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'), ('legacy-l2a-pre-runtime', 'legacy-l2a-pre-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-l2a-pre-runtime', 'legacy-l2a-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')]))
        self.assertEqual([p for p in reviewed.V1_CREATOR_PROFILES if any(v.startswith('legacy-l2a-pre-') for v in p)],[('legacy-l2a-pre-runtime','legacy-l2a-pre-predictions')])
