"""Build a synthetic reported-plus-digitized review example; never research data."""

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'skills/ecology-meta-extraction/scripts'))
from extraction import digest, save_new, source_reference


def generate(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=False)
    truth=json.loads((ROOT/'examples/linear-figure/truth.json').read_text())
    text=['SYNTHETIC CONTEXT — NOT RESEARCH; no real paper or DOI.',
          'Synthetic response (mg/kg), measured at day 30 in a five-group plot experiment.',
          'Three independent plots per group were sampled and analysed at day 30.',
          'G0 is one shared control; G1–G4 are treatment groups.',
          'Table 1. Group | mean | SE | unit | analysed plots']
    for row in truth['records']:text.append(f"{row['group_id']} | {row['mean']} | {row['upper_error']} | mg/kg | 3")
    text.append('Errors are standard errors (SE); SD is not provided.')
    (out/'context.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    original=ROOT/'examples/linear-figure/digitization.json';config=json.loads(original.read_text())
    for key in ('source','page_image','panel_image'):config[key]['path']=source_reference((original.parent/config[key]['path']).resolve(),out)
    config['digitization_version']='1.1';config['error']['confidence_level_unit']='percent'
    for point in config['points']:
        point['observation_id']='DEMO_'+point['group_id']
        point['endpoint_assessment']={side:{'status':'visible','basis':'cap','note':'Synthetic example: horizontal cap visible.'} for side in ('lower','upper')}
    save_new(out/'figure.json',config)
    def field(value,quote):return {'value':value,'status':'reported','evidence':[{'source_id':'TXT','locator':'Synthetic context, Table 1 or design statement','quote':quote}]}
    def missing():return {'value':None,'status':'not_reported','reason':'Only SE is supplied by this synthetic source.','evidence':[]}
    count_quote=text[2]
    records=[]
    for row in truth['records']:
        quote=next(t for t in text if t.startswith(row['group_id']+' |'))
        fields={'outcome':field('Synthetic response',text[1]),'unit':field('mg/kg',quote),
                'group':field(row['group_id'],quote),'timepoint':field('day 30',text[1]),
                'experimental_unit':field('independent plot',count_quote),
                'mean':field(row['mean'],quote),'se':field(row['upper_error'],quote),'sd':missing()}
        for key in ('design_n','sampled_n','analysed_n','n'):
            fields[key]=field(3,count_quote)
            if key!='n':fields[key].update(count_unit='independent plot',scope='per group at day 30')
        records.append({'observation_id':'DEMO_'+row['group_id'],'study_id':'DEMO','comparison_id':'ALL_VS_G0',
                        'group_id':row['group_id'],'timepoint_id':'DAY30','fields':fields,
                        'review':{'status':'source_checked','reviewer':'Synthetic fixture author','notes':'Illustrative example only; no human research review.'}})
    data={'schema_version':'1.1','protocol':{'question':'Synthetic demonstration of explicit figure links, not a scientific review.',
          'inclusion_criteria':['Synthetic example only'],'exclusion_criteria':[],'outcomes':['Synthetic response'],'decisions_pending':[]},
          'sources':[{'source_id':'TXT','path':'context.txt','sha256':digest(out/'context.txt'),'access':'full_text','notes':'Synthetic context.'},
                     {'source_id':'FIG','path':config['source']['path'],'sha256':config['source']['sha256'],'access':'full_text','notes':'Known synthetic chart.'}],
          'studies':[{'study_id':'DEMO','source_ids':['TXT','FIG'],'eligibility':'include','eligibility_reason':'Synthetic validation material only.',
                      'fields':{'design':field('five-group plot experiment',text[1]),'experimental_unit':field('independent plot',count_quote),
                                'shared_control':field('G0 used once',text[3])}}],
          'observations':records,'issues':[]}
    save_new(out/'extraction.json',data)
    cli=ROOT/'skills/ecology-meta-extraction/scripts/review_bundle.py'
    subprocess.run([sys.executable,str(cli),'init',str(out/'extraction.json'),'--figure',str(out/'figure.json'),'--out',str(out/'linkage.json')],check=True)
    links=json.loads((out/'linkage.json').read_text());f=links['figures'][0]
    f['context'].update(study_id='DEMO',comparison_id='ALL_VS_G0',timepoint_id='DAY30')
    for link in f['links']:
        gid=link['figure_group_id'];link.update(status='linked',observation_id='DEMO_'+gid,expected_group_id=gid,
            reason='Explicit synthetic group identity in chart and text.',
            evidence=[{'source_id':'TXT','locator':'Table 1 group row','quote':next(t for t in text if t.startswith(gid+' |'))}],
            review={'status':'source_checked','reviewer':'Synthetic fixture author','notes':'No human research review.'})
    (out/'linkage.json').write_text(json.dumps(links,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    subprocess.run([sys.executable,str(cli),'build',str(out/'linkage.json'),'--out',str(out/'package')],check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    generate(parser.parse_args().out)
