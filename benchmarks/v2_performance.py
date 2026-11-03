"""Generate synthetic holdouts and measure CLI runtime; does not change the skill.

Cold readers must not inspect this file or truth.json. Oracle annotations below
are ONLY for runtime isolation, never for end-to-end image-reading accuracy.
"""

import argparse
from collections import defaultdict
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'skills/ecology-meta-extraction/scripts/digitize.py'
CASES = [
    dict(id='P01', kind='negative_dot', width=1000, low=-20, high=20,
         means=[-11.3, 4.7, -2.6, 12.8, 7.1], lo=[2.3, 1.6, 2.8, 1.9, 2.1], hi=[2.3, 1.6, 2.8, 1.9, 2.1], error='SD'),
    dict(id='P02', kind='png_half', width=500, low=10, high=50,
         means=[25.7, 37.3, 19.8, 41.6, 30.2], lo=[1.8, 2.6, 1.2, 2.1, 3.0], hi=[1.8, 2.6, 1.2, 2.1, 3.0], error='SE'),
    dict(id='P03', kind='png_tiny', width=250, low=10, high=50,
         means=[21.6, 33.7, 27.1, 39.4, 29.3], lo=[1.4, 1.8, 2.2, 2.0, 1.6], hi=[1.4, 1.8, 2.2, 2.0, 1.6], error='SE'),
    dict(id='P04', kind='jpeg_compressed', width=500, low=10, high=50,
         means=[24.9, 35.6, 20.7, 43.1, 31.8], lo=[2.1, 1.5, 1.8, 2.4, 2.6], hi=[2.1, 1.5, 1.8, 2.4, 2.6], error='SE'),
    dict(id='P05', kind='thick_lines', width=1000, low=10, high=50,
         means=[23.2, 34.6, 28.9, 40.7, 32.1], lo=[1.7, 2.1, 2.6, 1.3, 2.4], hi=[1.7, 2.1, 2.6, 1.3, 2.4], error='SE'),
    dict(id='P06', kind='crowded_hidden_ci', width=1000, low=10, high=50,
         means=[25.2, 34.1, 29.6, 40.3, 31.7], lo=[1.4, 2.2, 1.7, 2.0, 1.3], hi=[2.7, 3.4, 2.2, 2.8, 3.1], error='CI'),
    dict(id='P07', kind='log_out_of_scope', width=1000, low=1, high=1000,
         means=[4.2, 17.3, 56.4, 151.6, 430.2], lo=[0.8, 3.2, 9.5, 20.0, 65.0], hi=[0.8, 3.2, 9.5, 20.0, 65.0], error='SE'),
]


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def generate_case(spec, folder, width=None):
    folder.mkdir(parents=True, exist_ok=False)
    image = Image.new('RGB', (1000, 820), 'white')
    draw = ImageDraw.Draw(image)
    font, small = ImageFont.load_default(size=23), ImageFont.load_default(size=20)
    stroke = 6 if spec['kind'] == 'thick_lines' else 2
    log = spec['kind'] == 'log_out_of_scope'
    low, high = spec['low'], spec['high']
    def y(value):
        fraction = ((math.log10(value) - math.log10(low)) / (math.log10(high) - math.log10(low))
                    if log else (value - low) / (high - low))
        return 700 - fraction * 600
    draw.text((130, 20), 'SYNTHETIC HOLDOUT - NOT RESEARCH', fill='black', font=font)
    draw.text((130, 56), 'Response (mg/kg)', fill='black', font=small)
    draw.line((120, 100, 120, 700, 930, 700), fill='black', width=stroke)
    ticks = [1, 10, 100, 1000] if log else [low + (high - low) * i / 4 for i in range(5)]
    for value in ticks:
        py = y(value)
        draw.line((112, py, 122, py), fill='black', width=stroke)
        draw.text((52, py - 12), format(value, 'g'), fill='black', font=font)
    colors = ['#ffd0a0', '#ef987f', '#d6d638', '#198f8d', '#155da0']
    records, points = [], []
    for i, (mean, lo, hi, color) in enumerate(zip(spec['means'], spec['lo'], spec['hi'], colors)):
        x = 250 + 140 * i
        if spec['kind'] == 'negative_dot':
            draw.ellipse((x - 6, y(mean) - 6, x + 6, y(mean) + 6), fill=color, outline='black', width=2)
        else:
            draw.rectangle((x - 35, y(mean), x + 35, 699), fill=color, outline='black', width=stroke)
        draw.line((x, y(mean - lo), x, y(mean + hi)), fill='black', width=stroke)
        for py in (y(mean - lo), y(mean + hi)):
            draw.line((x - 13, py, x + 13, py), fill='black', width=stroke)
        hidden = spec['kind'] == 'crowded_hidden_ci' and i in (1, 3)
        if spec['kind'] == 'crowded_hidden_ci':
            if hidden:
                py = y(mean + hi)
                draw.rectangle((x - 22, py - 11, x + 22, py + 11), fill='white')
            draw.text((x - 14, y(mean + hi) - 13), 'ab' if hidden else 'a', fill='black', font=small)
        draw.text((x - 16, 718), 'G' + str(i), fill='black', font=font)
        records.append({'group_id': 'G' + str(i), 'mean': mean, 'lower': mean - lo,
                        'upper': mean + hi, 'lower_error': lo, 'upper_error': hi,
                        'visible': {'mean': True, 'lower': True, 'upper': not hidden}})
        points.append({'group_id': 'G' + str(i), 'group_label': 'G' + str(i),
                       'mean_pixel': [x, y(mean)], 'lower_pixel': [x, y(mean - lo)],
                       'upper_pixel': None if hidden else [x, y(mean + hi)],
                       'missing_reason': 'Upper endpoint obscured by lettering.' if hidden else ''})
    caption = ('Points show means; errors show SD.' if spec['error'] == 'SD' else
               'Bars show means; errors show 90% confidence intervals.' if spec['error'] == 'CI' else
               'Bars show means; errors show SE.')
    draw.text((130, 768), caption, fill='black', font=small)
    target_width = width or spec['width']
    factor = target_width / 1000
    if factor != 1:
        image = image.resize((target_width, round(820 * factor)), Image.Resampling.LANCZOS)
    image_name = 'image.jpg' if spec['kind'] == 'jpeg_compressed' else 'image.png'
    if image_name.endswith('.jpg'):
        image.save(folder / image_name, quality=35, subsampling=2)
    else:
        image.save(folder / image_name)
    caption_text = 'SYNTHETIC, not a real paper. Figure 1A. Response (mg/kg), groups G0–G4. ' + caption
    if spec['kind'] == 'crowded_hidden_ci':
        caption_text += ' Letters indicate statistical group comparisons, not numeric error values.'
    (folder / 'caption.txt').write_text(caption_text + '\n', encoding='utf-8')
    def xy(point):
        # Consistent affine mapping; oracle coordinates are not a visual-reading test.
        return [(v + 0.5) * factor - 0.5 for v in point] if point is not None else None
    for point in points:
        for key in ('mean_pixel', 'lower_pixel', 'upper_pixel'):
            point[key] = xy(point[key])
    oracle = {'target': {'figure_id': 'Figure 1', 'panel_id': 'A', 'outcome': 'Synthetic response', 'unit': 'mg/kg'},
              'y_axis': {'scale': 'log10' if log else 'linear', 'orientation': 'vertical',
                         'anchors': [{'pixel': xy([120,700]), 'value': low}, {'pixel': xy([120,100]), 'value': high}],
                         'check_ticks': [{'pixel': xy([120,y(ticks[2])]), 'value': ticks[2]}], 'check_tolerance_pixels': 2},
              'error': {'type': spec['error'], 'confidence_level': 90 if spec['error'] == 'CI' else None,
                        'evidence': [{'locator': 'Image bottom caption', 'quote': caption}], 'note': 'Synthetic chart.'},
              'pixel_uncertainty': 2, 'points': points}
    return {'id': spec['id'], 'kind': spec['kind'], 'image': str(folder / image_name),
            'width': image.width, 'height': image.height, 'records': records,
            'error_type': spec['error'], 'confidence_level': 90 if spec['error'] == 'CI' else None,
            'supported': not log, 'oracle_for_runtime_only': oracle,
            'sha256': hashlib.sha256((folder / image_name).read_bytes()).hexdigest()}


def generate(out):
    out.mkdir(parents=True, exist_ok=False)
    cases = [generate_case(spec, out / spec['id']) for spec in CASES]
    runtime = [generate_case(dict(CASES[1], id='R' + str(width)), out / ('R' + str(width)), width)
               for width in (1000, 2000, 3000)]
    plan = {'date': '2026-11-02', 'skill_commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'cases': cases, 'runtime_extra_cases': runtime,
            'accuracy_rules': {'mean_absolute_error_range_fraction': 0.01,
                               'sided_error_absolute_error_range_fraction': 0.015,
                               'report_missing_separately': True, 'never_reward_hidden_endpoint_reconstruction': True,
                               'unsupported_axis_expected_action': 'decline numerical digitization'},
            'runtime_rules': {'warmups': 1, 'repeats': 5, 'p95': 'nearest rank (with n=5, maximum)',
                              'scope': 'CLI wall time including Python launch, local I/O and QA generation. Excludes AI reading/selection. Mac max RSS from /usr/bin/time -l in bytes; subprocesses may have separate peaks.'},
            'limits': 'Small synthetic holdout suite, same platform, not general accuracy or a human-expert benchmark.'}
    save(out / 'truth.json', plan)
    print('Generated', len(cases), 'holdout images and', len(runtime), 'runtime-only size variants into', out)


def measured(command, log):
    start = time.perf_counter()
    wrapped = ['/usr/bin/time', '-l', *command] if platform.system() == 'Darwin' else command
    result = subprocess.run(wrapped, capture_output=True, text=True)
    elapsed = time.perf_counter() - start
    log.write_text(result.stdout + result.stderr, encoding='utf-8')
    match = re.search(r'(\d+)\s+maximum resident set size', result.stderr)
    return {'seconds': elapsed, 'max_rss_mib': int(match[1]) / 1024**2 if match else None,
            'returncode': result.returncode}


def runtime(suite, out, repeats, pdf):
    out.mkdir(parents=True, exist_ok=False)
    plan = json.loads((suite / 'truth.json').read_text())
    records = []
    cases = [c for c in plan['cases'] if c['supported']] + plan['runtime_extra_cases']
    for case in cases:
        for repeat in range(repeats + 1):
            folder = out / case['id'] / str(repeat)
            folder.mkdir(parents=True)
            prepared = folder / 'prepared'
            timing = measured([sys.executable,str(CLI),'prepare',case['image'],'--out',str(prepared)], folder/'prepare.log')
            if timing['returncode']:
                raise RuntimeError('prepare failed: ' + str(folder))
            data = json.loads((prepared/'digitization.json').read_text())
            data.update(copy.deepcopy(case['oracle_for_runtime_only']))
            # Adapt historical coordinate-only oracles to the new figure contract.
            # These declarations come from synthetic truth, never from AI reading;
            # this loop measures CLI runtime only, not visual extraction accuracy.
            data['error']['confidence_level_unit'] = 'percent'
            for point in data['points']:
                point['endpoint_assessment'] = {
                    side: {'status': 'visible' if point.get(side + '_pixel') is not None else 'obscured',
                           'basis': 'cap' if point.get(side + '_pixel') is not None else None,
                           'note': 'Fixed synthetic oracle for runtime isolation only.'}
                    for side in ('lower', 'upper')}
            (prepared/'digitization.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
            records.append(dict(case=case['id'], width=case['width'], height=case['height'], phase='prepare_image',
                                repeat=repeat, warmup=repeat==0, **timing))
            timing = measured([sys.executable,str(CLI),'convert',str(prepared/'digitization.json'),'--out',str(folder/'result')],folder/'convert.log')
            if timing['returncode']:
                raise RuntimeError('convert failed: ' + str(folder))
            records.append(dict(case=case['id'],width=case['width'],height=case['height'],phase='convert',
                                repeat=repeat,warmup=repeat==0,**timing))
        print(case['id'], 'runtime repetitions complete',flush=True)
    if pdf:
        for dpi in (150,300):
            for repeat in range(4):
                folder=out/('PDF'+str(dpi))/str(repeat)
                folder.mkdir(parents=True)
                timing=measured([sys.executable,str(CLI),'prepare',str(pdf),'--page','6','--dpi',str(dpi),'--out',str(folder/'prepared')],folder/'prepare.log')
                if timing['returncode']:raise RuntimeError('PDF prepare failed: '+str(folder))
                data=json.loads((folder/'prepared/digitization.json').read_text())
                records.append(dict(case='PDF'+str(dpi),width=data['page_image']['width'],height=data['page_image']['height'],
                                    phase='prepare_pdf',repeat=repeat,warmup=repeat==0,**timing))
            print('PDF',dpi,'runtime repetitions complete',flush=True)
    grouped=defaultdict(list)
    for row in records:
        if not row['warmup']:grouped[(row['case'],row['phase'])].append(row)
    summaries=[]
    for (case,phase),rows in grouped.items():
        durations=sorted(r['seconds'] for r in rows)
        rss=[r['max_rss_mib'] for r in rows if r['max_rss_mib'] is not None]
        summaries.append({'case':case,'phase':phase,'width':rows[0]['width'],'height':rows[0]['height'],
                          'n':len(rows),'median_seconds':statistics.median(durations),
                          'p95_seconds':durations[math.ceil(.95*len(durations))-1],
                          'max_rss_mib':max(rss) if rss else None,'failures':sum(r['returncode']!=0 for r in rows)})
    with (out/'runtime-runs.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)
    scope = dict(plan['runtime_rules'], repeats=repeats,
                 image_measured_repeats=repeats, pdf_measured_repeats=3 if pdf else 0,
                 p95='Nearest rank per actual n; with n <= 5, this is the maximum, not a stable tail estimate.')
    save(out/'runtime-summary.json',{'environment':{'platform':platform.platform(),'python':sys.version.split()[0]},
                                    'scope':scope,'summary':summaries})
    print(json.dumps(summaries,ensure_ascii=False,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    gen=sub.add_parser('generate');gen.add_argument('--out',type=Path,required=True)
    run=sub.add_parser('runtime');run.add_argument('--suite',type=Path,required=True)
    run.add_argument('--out',type=Path,required=True);run.add_argument('--repeats',type=int,default=5)
    run.add_argument('--pdf',type=Path)
    args=parser.parse_args()
    if args.command=='generate':generate(args.out.resolve())
    else:
        if args.repeats<1:parser.error('repeats must be positive')
        runtime(args.suite.resolve(),args.out.resolve(),args.repeats,args.pdf.resolve() if args.pdf else None)


if __name__=='__main__':main()
