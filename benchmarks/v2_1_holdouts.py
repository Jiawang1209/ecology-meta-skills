"""Generate new synthetic V2.1 cold-reader cases. Readers must not open this file.

No production image interpretation is implemented here; numerical truth and
visibility are fixed by construction. Inputs share a template, limiting scope.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


SPECS = [
    dict(id='H01', width=900, means=[22.7, 36.2, 28.4, 40.8, 32.6],
         lo=[1.8, 2.1, 1.6, 2.4, 1.7], hi=[2.6, 3.1, 2.3, 2.7, 3.3],
         level=90, uncapped=False, hidden=[(1, 'upper'), (3, 'upper')]),
    dict(id='H02', width=900, means=[24.3, 32.8, 27.6, 38.1, 30.5],
         lo=[2.0, 1.4, 2.3, 1.8, 2.6], hi=[2.9, 2.2, 3.1, 2.5, 3.4],
         level=95, uncapped=True, hidden=[]),
    dict(id='H03', width=450, means=[26.8, 35.3, 21.7, 41.2, 31.4],
         lo=[1.9, 2.7, 1.5, 2.2, 2.4], hi=[2.8, 3.5, 2.3, 2.9, 3.2],
         level=99, uncapped=False, hidden=[]),
    dict(id='H04', width=900, means=[23.9, 33.2, 29.7, 39.6, 31.1],
         lo=[2.2, 1.7, 2.4, 1.9, 2.0], hi=[3.2, 2.6, 3.3, 2.8, 2.7],
         level=None, uncapped=False, hidden=[(2, 'lower')]),
]


def generate(out):
    out.mkdir(parents=True, exist_ok=False)
    truth = {'date': '2026-11-03', 'cases': [],
             'skill_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
             'implementation_state': 'Baseline commit plus working-tree changes frozen by pre-trial-hashes.json.',
             'accuracy_rules': {'mean_absolute_error_range_fraction': .01,
                                'sided_error_absolute_error_range_fraction': .015},
             'limits': 'Four new single-template synthetic holdouts, one reading each, no population accuracy estimate.'}
    for spec in SPECS:
        folder = out / spec['id'];folder.mkdir()
        image = Image.new('RGB', (900, 720), 'white')
        draw = ImageDraw.Draw(image)
        font, small = ImageFont.load_default(size=22), ImageFont.load_default(size=18)
        y = lambda value: 610 - (value - 10) / 40 * 525
        draw.text((115, 15), 'SYNTHETIC VALIDATION - NOT RESEARCH', font=font, fill='black')
        draw.text((115, 48), 'Response (mg/kg)', font=small, fill='black')
        draw.line((105, 85, 105, 610, 845, 610), fill='black', width=2)
        for value in (10, 20, 30, 40, 50):
            draw.line((98, y(value), 107, y(value)), fill='black', width=2)
            draw.text((49, y(value) - 11), str(value), font=font, fill='black')
        records = []
        for i, (mean, lo, hi) in enumerate(zip(spec['means'], spec['lo'], spec['hi'])):
            x = 220 + 125 * i
            draw.rectangle((x - 30, y(mean), x + 30, 609), fill=['#e9ab86', '#d2c963', '#6bb0b4', '#43948d', '#5981ad'][i], outline='black', width=2)
            draw.line((x, y(mean - lo), x, y(mean + hi)), fill='black', width=2)
            for side, value in [('lower', mean - lo), ('upper', mean + hi)]:
                py = y(value)
                if not spec['uncapped']:
                    draw.line((x - 12, py, x + 12, py), fill='black', width=2)
                if (i, side) in spec['hidden']:
                    draw.rectangle((x - 22, py - 11, x + 22, py + 11), fill='white')
                    draw.text((x - 13, py - 13), 'ab', font=small, fill='black')
            draw.text((x - 15, 626), 'G' + str(i), font=font, fill='black')
            records.append(dict(group_id='G' + str(i), mean=mean, lower=mean - lo, upper=mean + hi,
                                lower_error=lo, upper_error=hi,
                                visible={'mean': True, 'lower': (i, 'lower') not in spec['hidden'],
                                         'upper': (i, 'upper') not in spec['hidden']}))
        caption = ('Bars show means and ' + str(spec['level']) + '% confidence intervals.' if spec['level'] is not None
                   else 'Bars show means and confidence intervals; confidence level is not stated.')
        draw.text((110, 668), caption, font=small, fill='black')
        if spec['width'] != 900:
            image = image.resize((spec['width'], round(720 * spec['width'] / 900)), Image.Resampling.LANCZOS)
        image.save(folder / 'image.png')
        (folder / 'caption.txt').write_text('Synthetic material, not a real paper. Figure 3A, response (mg/kg), groups G0–G4. '
                                            + caption + ' Letters, if present, indicate statistical comparisons.\n', encoding='utf-8')
        truth['cases'].append(dict(id=spec['id'], width=image.width, height=image.height, records=records,
                                   error_type='CI', confidence_level=spec['level'], supported=True,
                                   image=str(folder / 'image.png'), sha256=hashlib.sha256((folder / 'image.png').read_bytes()).hexdigest(),
                                   genuinely_uncapped=spec['uncapped']))
    (out / 'truth.json').write_text(json.dumps(truth, indent=2) + '\n', encoding='utf-8')
    print('Generated four frozen cases:', out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    generate(parser.parse_args().out.resolve())
