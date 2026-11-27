"""Encode actual browser frames as an animated recording; no new dependency."""
import json
import argparse
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'docs/screenshots/home-redesign/after'


def main(output=OUTPUT,flow=False):
    states=json.loads((output/('flow-times.json' if flow else 'transition-frames.json')).read_text())
    times=states if flow else [s['at'] for s in states]
    pattern='flow-{:03d}.jpg' if flow else 'transition-{:02d}.png'
    frames=[Image.open(output/pattern.format(i)).convert('RGB') for i in range(len(states))]
    durations=[max(20,round(times[i+1]-time)) if i+1<len(times) else 200 for i,time in enumerate(times)]
    path=output/'home-motion.gif'
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)
    with Image.open(path) as recording:
        assert recording.is_animated and recording.n_frames>=3
        assert recording.size==(1440,900)
        count=recording.n_frames
    (output/'recording.json').write_text(json.dumps(dict(format='GIF',width=1440,height=900,frames=count,duration_ms=sum(durations),bytes=path.stat().st_size,source='actual app.py Chrome frame sequence; original capture intervals preserved'),indent=2))
    print('Animated browser recording verified:',count,'frames; original timing preserved.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,default=OUTPUT);parser.add_argument('--flow',action='store_true')
    args=parser.parse_args();main(args.directory,args.flow)
