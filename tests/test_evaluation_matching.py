"""Pure synthetic matching matrix. Does not supply actual human references."""
import copy
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'))
import batch_jobs as batch
import evaluation_reference as evaluator


def known(value):return dict(state='known',value=value)
def unknown():return dict(state='unknown',value=None)
def na():return dict(state='not_applicable',value=None)


def fixtures():
    context={k:known('synthetic-'+k) for k in evaluator.CONTEXT}
    context.update(paper_id=known('paper'),protocol_sha256=known('a'*64),field=known('mean'))
    locator=dict(kind='docx_cell',table=1,row=1,physical_cell=1)
    count=dict(tier='analysed_n',lexical='3',original_value_status='reported',counting_unit='plot',scope='per group')
    row=dict(claim_key=['claim'],paper_id='paper',job_id='job',revision=1,attempt_id='A1',field='mean',split='dev',
             effective_context=context,context_blockers=[],representative_pointer=dict(artifact_pin=dict(sha256='1'*64),json_pointer='/candidates/0/fields/mean'),
             assertion_state='known',origin='author_direct',lexical='10.00',role=known('group_summary'),statistical_role=known('mean'),plus_minus_role=known('SD'),unit=known('mg/kg'),
             count_assertions=dict(analysed_n=count),source_sha256='b'*64,physical_locators=[dict(ref=locator)],field_physical_locators=[dict(ref=locator)])
    record=dict(record_id='R1',scope_id='S1',context=copy.deepcopy(context),value_status='known',lexical='1e1',origin='author_direct',role=known('mean'),plus_minus_role=known('SD'),unit=known('mg/kg'),
                n_assertions=[dict(state='known',tier='analysed_n',lexical='3',counting_unit=known('plot'),scope=known('per group'))],source=dict(source_sha256='b'*64,locator=locator),review_status='reviewed',_human_completed=False)
    scope=dict(scope_id='S1',paper_id='paper',protocol_sha256='a'*64,split='dev',field='mean',review_status='reviewed',completeness='enumerated_targets_only',
               enumerated_contexts=[copy.deepcopy(context)],reviewed_absence_contexts=[],_contexts={evaluator.context_key(context)},_materials={('b'*64,batch.canonical(locator))})
    return row,dict(eligible_human=False,synthetic=True,records=[record],scopes=dict(S1=scope))


def metrics(rows,reference):
    result=evaluator.compare(rows,reference)
    return next(s['metrics'] for s in result['strata'] if s['partition']=='atomic'),result


class MatchingTests(unittest.TestCase):
    def test_existing_unknown_invalid_missing_wrongorigin_stay_numeric_denominator(self):
        for state,lexical,origin in [('unknown',None,'author_direct'),('absence_claim',None,'author_direct'),('known','NaN','author_direct'),('known','10','researcher_interpretation')]:
            with self.subTest(state=state,lexical=lexical,origin=origin):
                row,ref=fixtures();row.update(assertion_state=state,lexical=lexical,origin=origin)
                scores,result=metrics([row],ref)
                self.assertEqual((scores['author_direct_decimal_exact']['numerator'],scores['author_direct_decimal_exact']['denominator']),(0,1))
                self.assertEqual(scores['extraction_recall']['denominator'],1)
                self.assertEqual(scores['extraction_recall']['numerator'],0)
        row,ref=fixtures();scores,result=metrics([],ref)
        self.assertEqual(scores['author_direct_decimal_exact']['denominator'],0)
        self.assertIsNone(scores['author_direct_decimal_exact']['value'])
        self.assertEqual(scores['extraction_recall']['denominator'],1)

    def test_statistical_role_is_separate_from_record_role_and_sd_se(self):
        row,ref=fixtures();scores,_=metrics([row],ref)
        self.assertEqual(scores['role_correct']['value'],1)
        for role in ('SE','unknown'):
            bad=copy.deepcopy(row);bad['plus_minus_role']=known(role) if role!='unknown' else unknown()
            scores,_=metrics([bad],ref)
            self.assertEqual((scores['role_correct']['numerator'],scores['role_correct']['denominator']),(0,1))
            self.assertEqual(scores['author_direct_decimal_exact']['value'],1)
            self.assertEqual(scores['extraction_recall']['numerator'],0)

    def test_known_reference_properties_cannot_be_removed_by_predicted_unknown(self):
        row,ref=fixtures()
        for property_name,change in [('unit_correct',lambda p:p.update(unit=unknown())),('role_correct',lambda p:p.update(statistical_role=unknown())),('origin_correct',lambda p:p.update(origin='unknown')),('source_correct',lambda p:p.update(field_physical_locators=[])),('n_tier_correct',lambda p:p.update(count_assertions={}))]:
            bad=copy.deepcopy(row);change(bad);scores,_=metrics([bad],ref)
            self.assertEqual((scores[property_name]['numerator'],scores[property_name]['denominator']),(0,1))
        row,ref=fixtures();row['source_sha256']='c'*64
        scores,result=metrics([row],ref)
        self.assertEqual(result['matching']['paired'],1)
        self.assertEqual((scores['source_correct']['numerator'],scores['source_correct']['denominator']),(0,1))
        self.assertEqual(scores['author_direct_decimal_exact']['denominator'],1)

    def test_partial_reference_known_properties_retain_diagnostic_support(self):
        row,ref=fixtures();record=ref['records'][0];record['plus_minus_role']=unknown()
        scores,_=metrics([row],ref)
        self.assertEqual(scores['role_correct']['denominator'],1)
        self.assertEqual(scores['role_correct']['numerator'],1)
        self.assertEqual(scores['extraction_recall']['denominator'],0)
        self.assertEqual(scores['author_direct_decimal_exact']['denominator'],1)

    def test_context_before_value_wrong_group_and_unknowns_never_pair(self):
        for component,value in [('group_id',known('wrong-group')),('experiment_id',unknown()),('stratum',unknown())]:
            row,ref=fixtures();row['effective_context'][component]=value
            ref['scopes']['S1']['completeness']='exhaustive_within_material_scope'
            scores,result=metrics([row],ref)
            self.assertEqual(result['matching']['paired'],0)
            self.assertEqual(scores['author_direct_decimal_exact']['denominator'],0)
            self.assertEqual(scores['extraction_precision']['denominator'],1)
            self.assertEqual(scores['extraction_recall']['denominator'],1)
        row,ref=fixtures();row['effective_context']['experiment_id']=unknown();ref['records'][0]['context']['experiment_id']=unknown()
        self.assertIsNone(evaluator.context_key(row['effective_context']));self.assertIsNone(evaluator.context_key(ref['records'][0]['context']))

    def test_stable_duplicates_do_not_choose_best_value(self):
        row,ref=fixtures();early=copy.deepcopy(row);early.update(claim_key=['early'],lexical='999')
        early['representative_pointer']['artifact_pin']['sha256']='0'*64
        for rows in ([row,early],[early,row]):
            scores,result=metrics(rows,ref)
            self.assertEqual(result['matching']['pairs'][0]['claim_key'],['early'])
            self.assertEqual((scores['extraction_precision']['numerator'],scores['extraction_precision']['denominator']),(0,2))
            self.assertEqual(scores['author_direct_decimal_exact']['denominator'],1)
        early['lexical']='10';scores,result=metrics([row,early],ref)
        self.assertEqual((scores['extraction_precision']['numerator'],scores['extraction_precision']['denominator']),(1,2))

    def test_exact_finite_whole_decimal_grammar_no_sign_alias_or_rounding(self):
        for lexical in ('+10','1e1','10.','010.00','0.1e2'):
            row,ref=fixtures();row['lexical']=lexical;scores,_=metrics([row],ref)
            self.assertEqual(scores['author_direct_decimal_exact']['value'],1)
        for lexical in ('NaN','Infinity','-Infinity','10mg',' 10','10\n','−10','1_0','-10','1e-1','1e2','10.00000000000000000000001'):
            row,ref=fixtures();row['lexical']=lexical;scores,_=metrics([row],ref)
            self.assertEqual((scores['author_direct_decimal_exact']['numerator'],scores['author_direct_decimal_exact']['denominator']),(0,1))
        row,ref=fixtures();row['lexical']='-0';ref['records'][0]['lexical']='0';scores,_=metrics([row],ref)
        self.assertEqual(scores['author_direct_decimal_exact']['value'],1)

    def test_n_tiers_count_units_scopes_are_independent_no_row_count(self):
        for change in (lambda p:p['count_assertions'].update(design_n=p['count_assertions'].pop('analysed_n')),lambda p:p['count_assertions']['analysed_n'].update(counting_unit='core'),lambda p:p['count_assertions']['analysed_n'].update(scope='per experiment'),lambda p:p['count_assertions']['analysed_n'].update(lexical='4')):
            row,ref=fixtures();change(row);scores,_=metrics([row],ref)
            self.assertEqual((scores['n_tier_correct']['numerator'],scores['n_tier_correct']['denominator']),(0,1))
            self.assertEqual(scores['extraction_precision']['numerator'],0)
        for status,expected in [('not_applicable',1),('not_reported',0)]:
            row,ref=fixtures();row['count_assertions']['analysed_n'].update(original_value_status=status,lexical=None,counting_unit=None,scope=None)
            ref['records'][0]['n_assertions']=[dict(state='not_applicable',tier='analysed_n',lexical=None,counting_unit=na(),scope=na())]
            scores,_=metrics([row],ref)
            self.assertEqual((scores['n_tier_correct']['numerator'],scores['n_tier_correct']['denominator']),(expected,1))

    def test_unknown_preservation_omission_zero_and_reference_truth_unknown(self):
        for pred,expected in [('unknown',1),('zero',0),('omitted',0)]:
            row,ref=fixtures();ref['records'][0].update(value_status='unknown',lexical=None)
            rows=[] if pred=='omitted' else [row]
            row.update(assertion_state='unknown' if pred=='unknown' else 'known',lexical=None if pred=='unknown' else '0')
            scores,_=metrics(rows,ref)
            self.assertEqual((scores['unknown_preservation']['numerator'],scores['unknown_preservation']['denominator']),(expected,1))
            self.assertEqual(scores['author_direct_decimal_exact']['denominator'],0)

    def test_partial_unlabelled_empty_ai_only_and_zero_denominator(self):
        row,ref=fixtures();other=copy.deepcopy(row);other['claim_key']=['unlabelled'];other['effective_context']['group_id']=known('unlabelled-group')
        scores,result=metrics([row,other],ref)
        self.assertEqual(scores['extraction_precision']['denominator'],1)
        self.assertIn(['unlabelled'],result['matching']['unlabelled_claim_keys'])
        ref['records']=[];scores,result=metrics([row],ref)
        self.assertEqual(scores['extraction_precision']['denominator'],0)
        self.assertIsNone(scores['extraction_precision']['value'])
        row,ref=fixtures();ref.update(synthetic=False,eligible_human=False)
        scores,result=metrics([row],ref)
        self.assertTrue(all(m['value'] is None for m in scores.values()))

    def test_exhaustive_header_only_scope_cannot_score_unreviewed_numeric_cell(self):
        row,ref=fixtures();ref['records']=[];scope=ref['scopes']['S1']
        header=dict(kind='docx_block',body_child_index=1)
        row['physical_locators'].append(dict(ref=header))
        scope.update(completeness='exhaustive_within_material_scope',enumerated_contexts=[],_contexts=set(),_materials={('b'*64,batch.canonical(header))})
        scores,result=metrics([row],ref)
        self.assertEqual(scores['extraction_precision']['denominator'],0)
        self.assertIn(row['claim_key'],result['matching']['unlabelled_claim_keys'])

    def test_unresolved_reference_and_unreviewed_truth_are_neither_fp_nor_tp(self):
        for status in ('unreviewed','unresolved'):
            row,ref=fixtures();ref['records'][0]['review_status']=status
            ref['scopes']['S1']['completeness']='exhaustive_within_material_scope'
            scores,_=metrics([row],ref)
            self.assertEqual(scores['extraction_precision']['denominator'],0)

    def test_cross_protocol_partitions_no_heterogeneous_headline(self):
        events=[]
        for protocol in ('a'*64,'c'*64):
            counts={n:[1,1] for n in evaluator.METRICS}
            events.append(dict(paper_id='paper',protocol_sha256=protocol,split='dev',field='mean',counts=counts))
        groups=evaluator.partitions(events)
        self.assertTrue(all(s['metrics']['extraction_precision']['value']==1 for s in groups if s['partition']=='atomic'))
        self.assertTrue(all(s['metrics']['extraction_precision']['value'] is None for s in groups if s['partition'] in ('paper','field','split')))

    def test_synthetic_graph_kernel_is_only_software_evidence(self):
        result=evaluator.synthetic_graph_error('2.2','2.0','0.5')
        self.assertEqual(result['absolute_error_lexical'],'0.2');self.assertTrue(result['within_range'])
        self.assertFalse(result['actual_human_approval']);self.assertEqual(result['evidence_kind'],'synthetic_software_evidence')
        self.assertEqual((result['within_approved_range']['numerator'],result['within_approved_range']['denominator']),(1,1))
        for values in [('NaN','2','0.5'),('2','2','-1'),('2mg','2','0.5')]:
            with self.assertRaises(ValueError):evaluator.synthetic_graph_error(*values)

    def test_reviewed_absence_is_not_omitted_truth(self):
        row,ref=fixtures();scope=ref['scopes']['S1'];context=copy.deepcopy(ref['records'][0]['context'])
        ref['records'][0].update(value_status='missing',lexical=None)
        scope['reviewed_absence_contexts']=[context]
        scores,_=metrics([row],ref)
        self.assertEqual((scores['extraction_precision']['numerator'],scores['extraction_precision']['denominator']),(0,1))
        self.assertEqual(scores['author_direct_decimal_exact']['denominator'],0)
        self.assertEqual(scores['extraction_recall']['denominator'],0)

if __name__=='__main__':unittest.main()
