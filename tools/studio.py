"""Start an episode, inspect an encoded master, or verify the included example."""
import argparse,csv,json,re,shutil,subprocess,hashlib
from pathlib import Path
from paths import ROOT, local_file
REF=ROOT/'examples/knicks'

def new(slug):
    if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',slug):
        raise SystemExit('Use a lowercase slug with optional hyphens')
    target=ROOT/'episodes'/slug
    if target.exists():raise SystemExit('Episode exists. No files changed.')
    target.mkdir(parents=True)
    for file in (ROOT/'templates').iterdir():
        if file.is_file():shutil.copy(file,target/file.name)
    print(target)

def inspect(file,reference=False):
    file=file.resolve(strict=True)
    obj=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-show_chapters','-of','json',str(file)]))
    streams={s['codec_type']:s for s in obj['streams']}
    if not {'video','audio'}<=streams.keys():raise SystemExit('Missing video or audio')
    v=streams['video']
    duration=float(obj['format']['duration'])
    last=0
    for c in obj['chapters']:
        a,b=map(float,(c['start_time'],c['end_time']))
        if not last<=a<b<=duration+.1:raise SystemExit('Invalid chapter bounds')
        last=b
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(file),'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
    if reference:
        assert obj['chapters']==json.loads((REF/'chapters.json').read_text())['chapters']
        assert hashlib.sha256(file.read_bytes()).hexdigest()=='8b526a7de01e0e68e902e9c030d4cb2e674ffffe4b064bd5fb09b1561ac16111'
        subs=subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-map','0:s:0','-f','srt','-'],text=True)
        assert subs.strip()==(REF/'approved.srt').read_text().strip()
    print(f"{v['width']}×{v['height']} · {duration:.2f}s · {len(obj['chapters'])} chapters · subtitles {'present' if 'subtitle' in streams else 'absent'} · decode passed")

def check():
    with (REF/'games.csv').open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==len({g['game_id'] for g in rows})==51
    for year,expected in [('2025-26',(25,18,11,6)),('2026-27',(26,14,17,7))]:
        all_games=[g for g in rows if g['season']==year]
        close=[g for g in all_games if abs(int(g['ny_pts'])-int(g['opp_pts']))<=10]
        def wins(gs):return sum(int(g['ny_pts'])>int(g['opp_pts']) for g in gs)
        assert (len(all_games),wins(all_games),len(close),wins(close))==expected
    losses={(g['date'],g['opponent']) for g in rows if 1<=int(g['opp_pts'])-int(g['ny_pts'])<=10}
    with (REF/'fourth.csv').open() as f:fourth=list(csv.DictReader(f))
    assert len(fourth)==15 and losses=={(g['date'],g['opponent']) for g in fourth}
    for year,total,led in [('2025',5,2),('2026',10,4)]:
        group=[g for g in fourth if g['date'].startswith(year)]
        assert len(group)==total and sum(int(g['best_margin'])>0 for g in group)==led
    print('51 games, both season totals and 15 fourth-quarter summaries checked')
    for page in ROOT.rglob('*.md'):
        if 'episodes' in page.parts:continue
        for link in re.findall(r'\]\(([^)]+)\)',page.read_text()):
            if '://' not in link:assert (page.parent/link).exists(),(page,link)
    print('Local guide links checked')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('new').add_argument('slug')
    sub.add_parser('inspect').add_argument('file',type=Path)
    sub.add_parser('check')
    sub.add_parser('reference').add_argument('file',type=Path,nargs='?')
    args=parser.parse_args()
    if args.cmd=='new':new(args.slug)
    elif args.cmd=='check':check()
    elif args.cmd=='reference':inspect(local_file('STAT_FILM_REFERENCE',args.file),True)
    else:inspect(args.file)
