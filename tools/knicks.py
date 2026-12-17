"""Rebuild the historical example from a read-only NBA DuckDB snapshot."""
from paths import local_file
import duckdb, csv, sys
from collections import Counter
db=local_file('STAT_FILM_DATABASE',sys.argv[1] if len(sys.argv)>1 else None)
con=duckdb.connect(str(db),read_only=True)
sql="""
with logs as (
select g.game_id,game_date,season,team_id,won,pts,
count(*) over history n, coalesce(countif(won) over history,0) w
from games g join team_box using(game_id)
where season_type='Regular Season' and status='Final'
window history as (partition by team_id,season order by game_date,game_id
rows between unbounded preceding and 1 preceding))
select a.season,a.game_date,a.game_id,o.abbreviation,b.w,b.n-b.w,a.pts,b.pts
from logs a join logs b on a.game_id=b.game_id and a.team_id<>b.team_id
join teams t on t.team_id=a.team_id join teams o on o.team_id=b.team_id
where t.abbreviation='NYK' and
((a.season='2025-26' and a.game_date<='2025-12-16') or
 (a.season='2026-27' and a.game_date<='2026-12-16'))
and a.game_id<>'0022600377' order by a.game_date
"""
rows=con.execute(sql).fetchall()
assert len(rows)==len(set(r[2] for r in rows))==51
totals=Counter()
output=[]
for year,date,gid,opp,w,l,a,b in rows:
    assert a!=b
    group='below' if w<l else 'above' if w>l else 'even'
    close=abs(a-b)<=10
    totals[year,group,close,a>b]+=1
    output.append([year,date,gid,opp,w,l,a,b,group,'close' if close else 'wide','https://www.nba.com/game/'+gid])
for year,expected in [('2025-26',[3,0,2,4,1,1,7,1,5,1,0,0]),('2026-27',[4,6,3,3,0,1,4,1,2,1,1,0])]:
    got=[totals[year,t,m,v] for m in (True,False) for t in ('below','above','even') for v in (True,False)]
    assert got==expected,(year,got)
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('season date game_id opponent pre_w pre_l ny_pts opp_pts tier margin source'.split())
writer.writerows(output)
