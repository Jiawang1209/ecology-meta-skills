"""Generate a known-value scientific test chart; not a real publication."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def main():
    folder = Path(__file__).resolve().parent
    image = Image.new('RGB', (1000, 820), 'white')
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=23)
    small = ImageFont.load_default(size=20)
    left, top, bottom = 120, 100, 700
    def y(value):
        return 700 - (value - 10) * 15
    draw.text((130, 20), 'SYNTHETIC TEST CHART - NOT RESEARCH', fill='black', font=font)
    draw.text((130, 56), 'Synthetic response (mg/kg)', fill='black', font=small)
    draw.line((left, top, left, bottom, 930, bottom), fill='black', width=2)
    for value in (10, 20, 30, 40, 50):
        py = y(value)
        draw.line((left - 8, py, left + 2, py), fill='black', width=2)
        draw.text((60, py - 12), str(value), fill='black', font=font)
    means = [22.4, 35.8, 28.6, 42.2, 31.4]
    errors = [2.2, 1.4, 3.0, 2.0, 2.6]
    colors = ['#ffcf99', '#f39b84', '#dfd63d', '#208e8d', '#1363a2']
    truth = []
    for i, (mean, error, color) in enumerate(zip(means, errors, colors)):
        x = 250 + i * 140
        draw.rectangle((x - 35, y(mean), x + 35, bottom - 1), fill=color, outline='black', width=2)
        draw.line((x, y(mean - error), x, y(mean + error)), fill='black', width=2)
        for py in (y(mean - error), y(mean + error)):
            draw.line((x - 13, py, x + 13, py), fill='black', width=2)
        gid = 'G' + str(i)
        draw.text((x - 16, 718), gid, fill='black', font=font)
        truth.append({'group_id': gid, 'mean': mean, 'lower': mean - error,
                      'upper': mean + error, 'lower_error': error, 'upper_error': error})
    draw.text((130, 768), 'Mean ± SE; known values withheld from cold reader.', fill='black', font=small)
    image.save(folder / 'chart.png')
    (folder / 'caption.txt').write_text('SYNTHETIC TEST DOCUMENT; NOT A REAL PAPER.\nFigure 1A. Synthetic response (mg/kg) for groups G0–G4. Bars show means; error bars show standard errors (SE).\n', encoding='utf-8')
    (folder / 'truth.json').write_text(json.dumps({'synthetic': True, 'axis': {'minimum': 10, 'maximum': 50},
        'records': truth, 'acceptance': {'max_mean_absolute_error': 0.25, 'max_sided_error_absolute_error': 0.35},
        'scope': 'Small predeclared image-reading pilot, not general scientific digitization accuracy.'}, indent=2) + '\n')
    print(folder / 'chart.png')


if __name__ == '__main__':
    main()
