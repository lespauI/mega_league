#!/usr/bin/env python3
import csv
import json
import argparse
from collections import Counter
from pathlib import Path

try:
    from .standings_domain import calculate_team_stats
except ImportError:
    from standings_domain import calculate_team_stats

from mega.inputs.games import (
    REGULAR_SEASON_GAMES_PER_TEAM,
    REGULAR_SEASON_WEEKS,
    is_active_regular_season_game,
    is_current_game,
)

def load_teams_data(csv_path='MEGA_teams.csv'):
    teams_info = {}
    with open(csv_path, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            team = row['displayName'].strip()
            logo_id = row.get('logoId', '').strip()
            logo_url = f'https://cdn.neonsportz.com/teamlogos/256/{logo_id}.png' if logo_id else ''
            teams_info[team] = {
                'division': row.get('divisionName', '').strip(),
                'conference': row.get('conferenceName', '').strip(),
                'logo_url': logo_url
            }
    return teams_info

REGULAR_SEASON_STAGE_INDEX = 1
FINAL_WEEK_INDEX = REGULAR_SEASON_WEEKS - 1


def load_games(season_index=0, stage_index=REGULAR_SEASON_STAGE_INDEX, csv_path='MEGA_games.csv'):
    games = []
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if int(row.get('seasonIndex') or 0) != season_index or int(row.get('stageIndex') or 0) != stage_index:
                continue
            if stage_index == REGULAR_SEASON_STAGE_INDEX:
                if not is_active_regular_season_game(row, season_index):
                    continue
            elif not is_current_game(row):
                continue
            status = int(row['status']) if row['status'] else 1
            week = int(row['weekIndex']) if row['weekIndex'] else 0
            home_score = int(row['homeScore']) if row['homeScore'] else 0
            away_score = int(row['awayScore']) if row['awayScore'] else 0
            games.append({
                'id': row['id'],
                'home': row['homeTeam'].strip(),
                'away': row['awayTeam'].strip(),
                'home_score': home_score,
                'away_score': away_score,
                'week': week,
                'status': status,
                'completed': status in [2, 3, 4]
            })
    return games

def week18_state(games, teams):
    """Require the complete regular-season schedule and all pre-Week 18 results."""
    earlier_games = [g for g in games if g['week'] < FINAL_WEEK_INDEX]
    final_games = [g for g in games if g['week'] == FINAL_WEEK_INDEX]
    if not teams or any(not game['completed'] for game in earlier_games):
        return 'unavailable'

    def appearances(schedule):
        return Counter(team for game in schedule for team in (game['home'], game['away']))

    earlier_counts = {team: REGULAR_SEASON_GAMES_PER_TEAM - 1 for team in teams}
    final_counts = {team: 1 for team in teams}
    team_weeks = {(team, game['week']) for game in games for team in (game['home'], game['away'])}
    if (appearances(earlier_games) != earlier_counts
            or appearances(final_games) != final_counts
            or len(team_weeks) != 2 * len(games)
            or len({game['id'] for game in games}) != len(games)):
        return 'unavailable'

    return 'complete' if all(game['completed'] for game in final_games) else 'open'


def create_simulator_html(teams_info, games):
    state = week18_state(games, teams_info)
    if state == 'unavailable':
        return '''<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Симулятор плей-офф · Неделя 18</title>
    <style>
        body { font: 1rem/1.5 system-ui, sans-serif; color: #1e293b; }
        main { max-width: 46rem; margin: 2rem auto; padding: 1rem; }
        a { color: #1d4ed8; }
    </style>
</head>
<body>
    <main>
        <a href="../index.html">На главную MEGA League</a>
        <h1>Симулятор плей-офф · Неделя 18</h1>
        <p>Симулятор станет доступен после завершения всех матчей первых 17 недель и публикации расписания 18-й недели.</p>
        <p><a href="team_scenarios.html">Сценарии выхода в плей-офф</a></p>
    </main>
</body>
</html>
'''

    completed_games = [g for g in games if g['completed']]
    week18_games = [g for g in games if g['week'] == FINAL_WEEK_INDEX]
    week18_games_json = json.dumps(week18_games)
    
    teams_info_json = json.dumps(teams_info)
    completed_games_json = json.dumps([{
        'home': g['home'],
        'away': g['away'],
        'home_score': g['home_score'],
        'away_score': g['away_score']
    } for g in completed_games])
    
    current_stats = calculate_team_stats(teams_info, completed_games)
    current_standings = {
        team: {field: stats[field] for field in ('W', 'L', 'T', 'win_pct')}
        for team, stats in current_stats.items()
    }
    standings_json = json.dumps(current_standings)
    final_results = state == 'complete'
    subtitle = (
        'Все матчи регулярного сезона завершены.'
        if final_results
        else 'Выберите победителей оставшихся матчей, чтобы увидеть распределение seeds в плей-офф.'
    )
    
    html = f'''<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Симулятор плей-офф · Неделя 18</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            color: #333;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        h1 {{
            text-align: center;
            color: #1e293b;
            margin-bottom: 10px;
            font-size: 2.8em;
        }}
        .subtitle {{
            text-align: center;
            color: #64748b;
            margin-bottom: 40px;
            font-size: 1.2em;
        }}
        .main-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 40px;
        }}
        .games-section {{
            background: #f8fafc;
            border-radius: 15px;
            padding: 25px;
        }}
        .games-section h2 {{
            color: #0f172a;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #3b82f6;
        }}
        .game-card {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 15px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .game-matchup {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }}
        .team {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 1.1em;
            font-weight: 600;
            color: #1e293b;
        }}
        .team-logo {{
            width: 32px;
            height: 32px;
            object-fit: contain;
        }}
        .team-logo-small {{
            width: 24px;
            height: 24px;
            object-fit: contain;
        }}
        .at {{
            color: #94a3b8;
            font-size: 0.9em;
        }}
        .game-buttons {{
            display: flex;
            gap: 10px;
        }}
        .game-btn {{
            flex: 1;
            padding: 12px;
            border: 2px solid #e2e8f0;
            background: white;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }}
        .game-btn:hover {{
            background: #f1f5f9;
            transform: scale(1.02);
        }}
        .game-btn.selected {{
            background: #3b82f6;
            color: white;
            border-color: #3b82f6;
        }}
        .action-buttons {{
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            justify-content: center;
            margin: 30px 0;
        }}
        .btn {{
            padding: 15px 40px;
            border: none;
            border-radius: 10px;
            font-weight: bold;
            font-size: 1.1em;
            cursor: pointer;
            transition: all 0.2s;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }}
        .btn-primary {{
            background: #3b82f6;
            color: white;
        }}
        .btn-primary:hover {{
            background: #2563eb;
            transform: translateY(-2px);
        }}
        .btn-secondary {{
            background: #64748b;
            color: white;
        }}
        .btn-secondary:hover {{
            background: #475569;
            transform: translateY(-2px);
        }}
        .results-section {{
            background: #f8fafc;
            border-radius: 15px;
            padding: 25px;
            margin-top: 30px;
        }}
        .results-section h2 {{
            color: #0f172a;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #10b981;
        }}
        .conference-results {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }}
        .conference {{
            background: white;
            border-radius: 10px;
            padding: 20px;
        }}
        .conference h3 {{
            color: #1e293b;
            margin-bottom: 15px;
            font-size: 1.5em;
        }}
        .seed-team {{
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 8px;
            background: #f8fafc;
            border-left: 5px solid #3b82f6;
        }}
        .seed-1 {{ border-left-color: #3b82f6; }}
        .seed-2 {{ border-left-color: #60a5fa; }}
        .seed-3 {{ border-left-color: #93c5fd; }}
        .seed-4 {{ border-left-color: #bfdbfe; }}
        .seed-wc {{ border-left-color: #22c55e; }}
        .seed-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 5px;
        }}
        .seed-badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 6px;
            font-weight: bold;
            font-size: 0.85em;
            background: #3b82f6;
            color: white;
        }}
        .team-name {{
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 1.1em;
            font-weight: bold;
            color: #1e293b;
        }}
        .team-record {{
            font-size: 0.95em;
            color: #64748b;
            font-weight: 600;
        }}
        .tiebreaker-info {{
            margin-top: 8px;
            padding: 8px;
            background: #fef3c7;
            border-radius: 5px;
            font-size: 0.85em;
            color: #92400e;
            word-wrap: break-word;
            overflow-wrap: break-word;
            line-height: 1.5;
        }}
        .qualification-info {{
            margin-top: 8px;
            padding: 8px;
            background: #d1fae5;
            border-radius: 5px;
            font-size: 0.85em;
            color: #065f46;
            word-wrap: break-word;
            overflow-wrap: break-word;
            line-height: 1.5;
        }}
        .elimination-info {{
            margin-top: 8px;
            padding: 8px;
            background: #fee2e2;
            border-radius: 5px;
            font-size: 0.85em;
            color: #991b1b;
            word-wrap: break-word;
            overflow-wrap: break-word;
            line-height: 1.5;
        }}
        .eliminated-team {{
            border-left-color: #ef4444 !important;
            opacity: 0.85;
        }}
        .division-label {{
            font-size: 0.8em;
            color: #64748b;
            font-style: italic;
        }}
        @media (max-width: 1024px) {{
            .main-grid, .conference-results {{
                grid-template-columns: minmax(0, 1fr);
            }}
        }}
        @media (max-width: 540px) {{
            body {{ padding: 8px; }}
            .container, .games-section, .results-section, .conference, .game-card {{ padding: 12px; }}
            h1 {{ font-size: 1.8rem; }}
            .game-matchup, .game-buttons, .seed-header {{ flex-wrap: wrap; gap: 8px; }}
            .game-btn {{ min-width: 0; }}
            .team {{ font-size: 1rem; }}
        }}
        .hidden {{
            display: none;
        }}
    </style>
</head>
<body>
    <div class="container">
        <a href="../index.html">На главную MEGA League</a>
        <h1>🏈 Симулятор плей-офф · Неделя 18</h1>
        <p class="subtitle">{subtitle}</p>
        
        <div class="main-grid">
            <div class="games-section">
                <h2>Матчи AFC · Неделя 18</h2>
                <div id="afc-games"></div>
            </div>
            
            <div class="games-section">
                <h2>Матчи NFC · Неделя 18</h2>
                <div id="nfc-games"></div>
            </div>
        </div>
        
        <div class="action-buttons{' hidden' if final_results else ''}">
            <button class="btn btn-primary" onclick="simulatePlayoffs()">Рассчитать seeds плей-офф</button>
            <button class="btn btn-secondary" onclick="randomizeGames()">Выбрать победителей случайно</button>
            <button class="btn btn-secondary" onclick="resetGames()">Сбросить выбор</button>
        </div>
        
        <div id="results" class="results-section hidden">
            <h2>{'Итоговые seeds плей-офф' if final_results else 'Seeds плей-офф по сценарию'}</h2>
            <div class="conference-results">
                <div class="conference">
                    <h3>Плей-офф AFC</h3>
                    <div id="afc-results"></div>
                </div>
                <div class="conference">
                    <h3>Плей-офф NFC</h3>
                    <div id="nfc-results"></div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        const week18Schedule = {week18_games_json};
        const week18Games = week18Schedule.filter(game => !game.completed);
        const teamsInfo = {teams_info_json};
        const completedGames = {completed_games_json};
        const currentStandings = {standings_json};
        
        let gameSelections = {{}};
        
        function initializeGames() {{
            const afcGames = document.getElementById('afc-games');
            const nfcGames = document.getElementById('nfc-games');
            
            week18Schedule.forEach(game => {{
                const homeConf = teamsInfo[game.home].conference;
                const container = homeConf === 'AFC' ? afcGames : nfcGames;
                
                const awayLogo = teamsInfo[game.away].logo_url;
                const homeLogo = teamsInfo[game.home].logo_url;
                
                const gameCard = document.createElement('div');
                gameCard.className = 'game-card';
                gameCard.innerHTML = `
                    <div class="game-matchup">
                        <span class="team">
                            <img src="${{awayLogo}}" class="team-logo" alt="${{game.away}}">
                            ${{game.away}}
                        </span>
                        <span class="at">@</span>
                        <span class="team">
                            <img src="${{homeLogo}}" class="team-logo" alt="${{game.home}}">
                            ${{game.home}}
                        </span>
                    </div>
                    ${{game.completed ? `<p>Итоговый счёт: ${{game.away}} ${{game.away_score}}, ${{game.home}} ${{game.home_score}}</p>` : `
                    <div class="game-buttons">
                        <button class="game-btn" onclick="selectWinner('${{game.id}}', '${{game.away}}')">
                            <img src="${{awayLogo}}" class="team-logo-small" alt="${{game.away}}">
                            Победа ${{game.away}}
                        </button>
                        <button class="game-btn" onclick="selectWinner('${{game.id}}', '${{game.home}}')">
                            <img src="${{homeLogo}}" class="team-logo-small" alt="${{game.home}}">
                            Победа ${{game.home}}
                        </button>
                    </div>
                    `}}
                `;
                container.appendChild(gameCard);
            }});
        }}
        
        function selectWinner(gameId, winner) {{
            gameSelections[gameId] = winner;
            
            const buttons = document.querySelectorAll(`[onclick*="${{gameId}}"]`);
            buttons.forEach(btn => {{
                btn.classList.remove('selected');
                if (btn.textContent.includes(winner)) {{
                    btn.classList.add('selected');
                }}
            }});
        }}
        
        function randomizeGames() {{
            week18Games.forEach(game => {{
                const winner = Math.random() > 0.5 ? game.home : game.away;
                selectWinner(game.id, winner);
            }});
        }}
        
        function resetGames() {{
            gameSelections = {{}};
            document.querySelectorAll('.game-btn').forEach(btn => {{
                btn.classList.remove('selected');
            }});
            document.getElementById('results').classList.add('hidden');
        }}
        
        function simulatePlayoffs() {{
            const allGamesSelected = week18Games.every(g => gameSelections[g.id]);
            if (!allGamesSelected) {{
                alert('Выберите победителя каждого незавершённого матча 18-й недели.');
                return;
            }}
            
            const finalStats = calculateFinalStats();
            const {{ playoffs, eliminated }} = determinePlayoffSeeding(finalStats);
            
            displayResults(playoffs, eliminated, finalStats);
            document.getElementById('results').classList.remove('hidden');
        }}
        
        function calculateFinalStats() {{
            const stats = {{}};
            
            for (let team in teamsInfo) {{
                if (!currentStandings[team]) {{
                    console.error('Missing standings for team:', team);
                    continue;
                }}
                stats[team] = {{
                    W: currentStandings[team].W,
                    L: currentStandings[team].L,
                    T: currentStandings[team].T,
                    win_pct: currentStandings[team].win_pct,
                    conference_W: 0,
                    conference_L: 0,
                    division_W: 0,
                    division_L: 0,
                    points_for: 0,
                    points_against: 0,
                    conference_points_for: 0,
                    conference_points_against: 0,
                    touchdowns: 0,
                    head_to_head: {{}},
                    opponents: [],
                    defeated_opponents: [],
                    game_results: []
                }};
            }}
            
            completedGames.forEach(game => {{
                processGame(stats, game.home, game.away, game.home_score, game.away_score);
            }});
            
            week18Games.forEach(game => {{
                const winner = gameSelections[game.id];
                if (winner) {{
                    const isHomeWin = winner === game.home;
                    const home_score = isHomeWin ? 24 : 17;
                    const away_score = isHomeWin ? 17 : 24;
                    processGame(stats, game.home, game.away, home_score, away_score, true);
                }}
            }});
            
            for (let team in stats) {{
                const total = stats[team].W + stats[team].L + stats[team].T;
                stats[team].win_pct = total > 0 ? (stats[team].W + 0.5 * stats[team].T) / total : 0;
                
                const conf_total = stats[team].conference_W + stats[team].conference_L;
                stats[team].conference_pct = conf_total > 0 ? stats[team].conference_W / conf_total : 0;
                
                const div_total = stats[team].division_W + stats[team].division_L;
                stats[team].division_pct = div_total > 0 ? stats[team].division_W / div_total : 0;
                
                stats[team].strength_of_victory = 0;
                if (stats[team].defeated_opponents.length > 0) {{
                    const sum = stats[team].defeated_opponents.reduce((acc, opp) => acc + stats[opp].win_pct, 0);
                    stats[team].strength_of_victory = sum / stats[team].defeated_opponents.length;
                }}
                
                stats[team].strength_of_schedule = 0;
                if (stats[team].opponents.length > 0) {{
                    const sum = stats[team].opponents.reduce((acc, opp) => acc + stats[opp].win_pct, 0);
                    stats[team].strength_of_schedule = sum / stats[team].opponents.length;
                }}
            }}
            
            return stats;
        }}
        
        function processGame(stats, home, away, home_score, away_score, isWeek18 = false) {{
            if (isWeek18) {{
                if (home_score > away_score) {{
                    stats[home].W++;
                    stats[away].L++;
                }} else {{
                    stats[away].W++;
                    stats[home].L++;
                }}
            }}
            
            stats[home].game_results.push({{ opponent: away, pf: home_score, pa: away_score }});
            stats[away].game_results.push({{ opponent: home, pf: away_score, pa: home_score }});
            
            stats[home].points_for += home_score;
            stats[home].points_against += away_score;
            stats[away].points_for += away_score;
            stats[away].points_against += home_score;
            
            stats[home].touchdowns += Math.floor(home_score / 7);
            stats[away].touchdowns += Math.floor(away_score / 7);
            
            stats[home].opponents.push(away);
            stats[away].opponents.push(home);
            
            const home_conf = teamsInfo[home].conference;
            const away_conf = teamsInfo[away].conference;
            const home_div = teamsInfo[home].division;
            const away_div = teamsInfo[away].division;
            
            if (home_score > away_score) {{
                stats[home].defeated_opponents.push(away);
                
                if (!stats[home].head_to_head[away]) stats[home].head_to_head[away] = {{ W: 0, L: 0, T: 0 }};
                if (!stats[away].head_to_head[home]) stats[away].head_to_head[home] = {{ W: 0, L: 0, T: 0 }};
                stats[home].head_to_head[away].W++;
                stats[away].head_to_head[home].L++;
                
                if (home_conf === away_conf) {{
                    stats[home].conference_W++;
                    stats[away].conference_L++;
                    stats[home].conference_points_for += home_score;
                    stats[home].conference_points_against += away_score;
                    stats[away].conference_points_for += away_score;
                    stats[away].conference_points_against += home_score;
                }}
                
                if (home_div === away_div) {{
                    stats[home].division_W++;
                    stats[away].division_L++;
                }}
            }} else if (away_score > home_score) {{
                stats[away].defeated_opponents.push(home);
                
                if (!stats[home].head_to_head[away]) stats[home].head_to_head[away] = {{ W: 0, L: 0, T: 0 }};
                if (!stats[away].head_to_head[home]) stats[away].head_to_head[home] = {{ W: 0, L: 0, T: 0 }};
                stats[away].head_to_head[home].W++;
                stats[home].head_to_head[away].L++;
                
                if (home_conf === away_conf) {{
                    stats[away].conference_W++;
                    stats[home].conference_L++;
                    stats[home].conference_points_for += home_score;
                    stats[home].conference_points_against += away_score;
                    stats[away].conference_points_for += away_score;
                    stats[away].conference_points_against += home_score;
                }}
                
                if (home_div === away_div) {{
                    stats[away].division_W++;
                    stats[home].division_L++;
                }}
            }}
        }}
        
        function breakTwoTeamDivisionTie(teams, stats) {{
            const [team1, team2] = teams;
            
            const h2h1 = stats[team1].head_to_head[team2] || {{ W: 0, L: 0, T: 0 }};
            const h2hTotal = h2h1.W + h2h1.L + h2h1.T;
            if (h2hTotal > 0) {{
                const h2h1Pct = (h2h1.W + 0.5 * h2h1.T) / h2hTotal;
                const h2h2Pct = (h2h1.L + 0.5 * h2h1.T) / h2hTotal;
                if (h2h1Pct > h2h2Pct) return {{ winner: team1, tiebreaker: `Личные встречи: ${{h2h1.W}}-${{h2h1.L}}` }};
                if (h2h2Pct > h2h1Pct) return {{ winner: team2, tiebreaker: `Личные встречи: ${{h2h1.L}}-${{h2h1.W}}` }};
            }}
            
            if (stats[team1].division_pct > stats[team2].division_pct) {{
                return {{ winner: team1, tiebreaker: `Баланс в дивизионе: ${{stats[team1].division_W}}-${{stats[team1].division_L}}` }};
            }}
            if (stats[team2].division_pct > stats[team1].division_pct) {{
                return {{ winner: team2, tiebreaker: `Баланс в дивизионе: ${{stats[team2].division_W}}-${{stats[team2].division_L}}` }};
            }}
            
            const commonOpps = new Set(stats[team1].opponents.filter(o => stats[team2].opponents.includes(o)));
            if (commonOpps.size >= 4) {{
                const common1W = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf > g.pa).length;
                const common1L = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf < g.pa).length;
                const common1T = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf === g.pa).length;
                const common1Total = common1W + common1L + common1T;
                const common1Pct = common1Total > 0 ? (common1W + 0.5 * common1T) / common1Total : 0;
                
                const common2W = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf > g.pa).length;
                const common2L = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf < g.pa).length;
                const common2T = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf === g.pa).length;
                const common2Total = common2W + common2L + common2T;
                const common2Pct = common2Total > 0 ? (common2W + 0.5 * common2T) / common2Total : 0;
                
                if (common1Pct > common2Pct) {{
                    return {{ winner: team1, tiebreaker: `Матчи с общими соперниками: ${{common1W}}-${{common1L}}-${{common1T}}` }};
                }}
                if (common2Pct > common1Pct) {{
                    return {{ winner: team2, tiebreaker: `Матчи с общими соперниками: ${{common2W}}-${{common2L}}-${{common2T}}` }};
                }}
            }}
            
            if (stats[team1].conference_pct > stats[team2].conference_pct) {{
                return {{ winner: team1, tiebreaker: `Баланс в конференции: ${{stats[team1].conference_W}}-${{stats[team1].conference_L}}` }};
            }}
            if (stats[team2].conference_pct > stats[team1].conference_pct) {{
                return {{ winner: team2, tiebreaker: `Баланс в конференции: ${{stats[team2].conference_W}}-${{stats[team2].conference_L}}` }};
            }}
            
            if (stats[team1].strength_of_victory > stats[team2].strength_of_victory) {{
                return {{ winner: team1, tiebreaker: `Strength of victory: ${{stats[team1].strength_of_victory.toFixed(3)}}` }};
            }}
            if (stats[team2].strength_of_victory > stats[team1].strength_of_victory) {{
                return {{ winner: team2, tiebreaker: `Strength of victory: ${{stats[team2].strength_of_victory.toFixed(3)}}` }};
            }}
            
            if (stats[team1].strength_of_schedule > stats[team2].strength_of_schedule) {{
                return {{ winner: team1, tiebreaker: `Strength of schedule: ${{stats[team1].strength_of_schedule.toFixed(3)}}` }};
            }}
            if (stats[team2].strength_of_schedule > stats[team1].strength_of_schedule) {{
                return {{ winner: team2, tiebreaker: `Strength of schedule: ${{stats[team2].strength_of_schedule.toFixed(3)}}` }};
            }}
            
            const commonNet1 = stats[team1].game_results.filter(g => commonOpps.has(g.opponent)).reduce((sum, g) => sum + (g.pf - g.pa), 0);
            const commonNet2 = stats[team2].game_results.filter(g => commonOpps.has(g.opponent)).reduce((sum, g) => sum + (g.pf - g.pa), 0);
            if (commonNet1 > commonNet2) {{
                return {{ winner: team1, tiebreaker: `Разница очков в матчах с общими соперниками: +${{commonNet1}}` }};
            }}
            if (commonNet2 > commonNet1) {{
                return {{ winner: team2, tiebreaker: `Разница очков в матчах с общими соперниками: +${{commonNet2}}` }};
            }}
            
            const net1 = stats[team1].points_for - stats[team1].points_against;
            const net2 = stats[team2].points_for - stats[team2].points_against;
            if (net1 > net2) {{
                return {{ winner: team1, tiebreaker: `Разница очков во всех матчах: +${{net1}}` }};
            }}
            if (net2 > net1) {{
                return {{ winner: team2, tiebreaker: `Разница очков во всех матчах: +${{net2}}` }};
            }}
            
            if (stats[team1].touchdowns > stats[team2].touchdowns) {{
                return {{ winner: team1, tiebreaker: `Разница по touchdowns: ${{stats[team1].touchdowns}}` }};
            }}
            if (stats[team2].touchdowns > stats[team1].touchdowns) {{
                return {{ winner: team2, tiebreaker: `Разница по touchdowns: ${{stats[team2].touchdowns}}` }};
            }}
            
            return {{ winner: team1, tiebreaker: 'Подбрасывание монеты' }};
        }}
        
        function breakMultiTeamDivisionTie(teams, stats) {{
            let remaining = [...teams];
            
            const h2hRecords = {{}};
            for (const team of remaining) {{
                let h2hW = 0, h2hL = 0, h2hT = 0;
                for (const opp of remaining) {{
                    if (team !== opp) {{
                        const h2h = stats[team].head_to_head[opp] || {{ W: 0, L: 0, T: 0 }};
                        h2hW += h2h.W;
                        h2hL += h2h.L;
                        h2hT += h2h.T;
                    }}
                }}
                const h2hTotal = h2hW + h2hL + h2hT;
                h2hRecords[team] = h2hTotal > 0 ? (h2hW + 0.5 * h2hT) / h2hTotal : 0;
            }}
            
            const uniqueH2HPercentages = new Set(Object.values(h2hRecords));
            if (uniqueH2HPercentages.size === remaining.length) {{
                remaining.sort((a, b) => h2hRecords[b] - h2hRecords[a]);
                return {{ ranked: remaining, tiebreaker: 'Баланс личных встреч' }};
            }}
            
            remaining.sort((a, b) => stats[b].division_pct - stats[a].division_pct);
            if (stats[remaining[0]].division_pct > stats[remaining[1]].division_pct) {{
                const winner = remaining[0];
                const rest = remaining.slice(1);
                const tiebreaker = `Баланс в дивизионе: ${{stats[winner].division_W}}-${{stats[winner].division_L}}`;
                if (rest.length === 1) {{
                    return {{ ranked: [winner, rest[0]], tiebreaker }};
                }} else if (rest.length === 2) {{
                    const result = breakTwoTeamDivisionTie(rest, stats);
                    return {{ ranked: [winner, result.winner, rest.find(t => t !== result.winner)], tiebreaker }};
                }} else {{
                    const subResult = breakMultiTeamDivisionTie(rest, stats);
                    return {{ ranked: [winner, ...subResult.ranked], tiebreaker }};
                }}
            }}
            
            remaining.sort((a, b) => stats[b].conference_pct - stats[a].conference_pct);
            if (stats[remaining[0]].conference_pct > stats[remaining[1]].conference_pct) {{
                const winner = remaining[0];
                const rest = remaining.slice(1);
                const tiebreaker = `Баланс в конференции: ${{stats[winner].conference_W}}-${{stats[winner].conference_L}}`;
                if (rest.length === 1) {{
                    return {{ ranked: [winner, rest[0]], tiebreaker }};
                }} else if (rest.length === 2) {{
                    const result = breakTwoTeamDivisionTie(rest, stats);
                    return {{ ranked: [winner, result.winner, rest.find(t => t !== result.winner)], tiebreaker }};
                }} else {{
                    const subResult = breakMultiTeamDivisionTie(rest, stats);
                    return {{ ranked: [winner, ...subResult.ranked], tiebreaker }};
                }}
            }}
            
            remaining.sort((a, b) => {{
                if (stats[b].strength_of_victory !== stats[a].strength_of_victory) {{
                    return stats[b].strength_of_victory - stats[a].strength_of_victory;
                }}
                return stats[b].win_pct - stats[a].win_pct;
            }});
            return {{ ranked: remaining, tiebreaker: `Strength of victory (${{stats[remaining[0]].strength_of_victory.toFixed(3)}})` }};
        }}
        
        function breakTwoTeamWildcardTie(teams, stats) {{
            const [team1, team2] = teams;
            
            const h2h1 = stats[team1].head_to_head[team2] || {{ W: 0, L: 0, T: 0 }};
            const h2hTotal = h2h1.W + h2h1.L + h2h1.T;
            if (h2hTotal > 0) {{
                const h2h1Pct = (h2h1.W + 0.5 * h2h1.T) / h2hTotal;
                const h2h2Pct = (h2h1.L + 0.5 * h2h1.T) / h2hTotal;
                if (h2h1Pct > h2h2Pct) return {{ winner: team1, tiebreaker: `Личные встречи: ${{h2h1.W}}-${{h2h1.L}}` }};
                if (h2h2Pct > h2h1Pct) return {{ winner: team2, tiebreaker: `Личные встречи: ${{h2h1.L}}-${{h2h1.W}}` }};
            }}
            
            if (stats[team1].conference_pct > stats[team2].conference_pct) {{
                return {{ winner: team1, tiebreaker: `Баланс в конференции: ${{stats[team1].conference_W}}-${{stats[team1].conference_L}}` }};
            }}
            if (stats[team2].conference_pct > stats[team1].conference_pct) {{
                return {{ winner: team2, tiebreaker: `Баланс в конференции: ${{stats[team2].conference_W}}-${{stats[team2].conference_L}}` }};
            }}
            
            const commonOpps = new Set(stats[team1].opponents.filter(o => stats[team2].opponents.includes(o)));
            if (commonOpps.size >= 4) {{
                const common1W = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf > g.pa).length;
                const common1L = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf < g.pa).length;
                const common1T = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf === g.pa).length;
                const common1Total = common1W + common1L + common1T;
                const common1Pct = common1Total > 0 ? (common1W + 0.5 * common1T) / common1Total : 0;
                
                const common2W = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf > g.pa).length;
                const common2L = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf < g.pa).length;
                const common2T = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf === g.pa).length;
                const common2Total = common2W + common2L + common2T;
                const common2Pct = common2Total > 0 ? (common2W + 0.5 * common2T) / common2Total : 0;
                
                if (common1Pct > common2Pct) {{
                    return {{ winner: team1, tiebreaker: `Матчи с общими соперниками: ${{common1W}}-${{common1L}}-${{common1T}}` }};
                }}
                if (common2Pct > common1Pct) {{
                    return {{ winner: team2, tiebreaker: `Матчи с общими соперниками: ${{common2W}}-${{common2L}}-${{common2T}}` }};
                }}
            }}
            
            if (stats[team1].strength_of_victory > stats[team2].strength_of_victory) {{
                return {{ winner: team1, tiebreaker: `Strength of victory: ${{stats[team1].strength_of_victory.toFixed(3)}}` }};
            }}
            if (stats[team2].strength_of_victory > stats[team1].strength_of_victory) {{
                return {{ winner: team2, tiebreaker: `Strength of victory: ${{stats[team2].strength_of_victory.toFixed(3)}}` }};
            }}
            
            if (stats[team1].strength_of_schedule > stats[team2].strength_of_schedule) {{
                return {{ winner: team1, tiebreaker: `Strength of schedule: ${{stats[team1].strength_of_schedule.toFixed(3)}}` }};
            }}
            if (stats[team2].strength_of_schedule > stats[team1].strength_of_schedule) {{
                return {{ winner: team2, tiebreaker: `Strength of schedule: ${{stats[team2].strength_of_schedule.toFixed(3)}}` }};
            }}
            
            const confNet1 = stats[team1].conference_points_for - stats[team1].conference_points_against;
            const confNet2 = stats[team2].conference_points_for - stats[team2].conference_points_against;
            if (confNet1 > confNet2) {{
                return {{ winner: team1, tiebreaker: `Разница очков в конференции: +${{confNet1}}` }};
            }}
            if (confNet2 > confNet1) {{
                return {{ winner: team2, tiebreaker: `Разница очков в конференции: +${{confNet2}}` }};
            }}
            
            const net1 = stats[team1].points_for - stats[team1].points_against;
            const net2 = stats[team2].points_for - stats[team2].points_against;
            if (net1 > net2) {{
                return {{ winner: team1, tiebreaker: `Разница очков во всех матчах: +${{net1}}` }};
            }}
            if (net2 > net1) {{
                return {{ winner: team2, tiebreaker: `Разница очков во всех матчах: +${{net2}}` }};
            }}
            
            if (stats[team1].touchdowns > stats[team2].touchdowns) {{
                return {{ winner: team1, tiebreaker: `Разница по touchdowns: ${{stats[team1].touchdowns}}` }};
            }}
            if (stats[team2].touchdowns > stats[team1].touchdowns) {{
                return {{ winner: team2, tiebreaker: `Разница по touchdowns: ${{stats[team2].touchdowns}}` }};
            }}
            
            return {{ winner: team1, tiebreaker: 'Подбрасывание монеты' }};
        }}
        
        function breakMultiTeamWildcardTie(teams, stats) {{
            let remaining = [...teams];
            
            const divisions = {{}};
            for (const team of remaining) {{
                const div = teamsInfo[team].division;
                if (!divisions[div]) divisions[div] = [];
                divisions[div].push(team);
            }}
            
            const divWinners = {{}};
            for (const [div, divTeams] of Object.entries(divisions)) {{
                if (divTeams.length > 1) {{
                    const result = applyDivisionTiebreaker(divTeams, stats);
                    divWinners[div] = result.ranked[0];
                }} else {{
                    divWinners[div] = divTeams[0];
                }}
            }}
            
            remaining = Object.values(divWinners);
            
            if (remaining.length === 1) return {{ ranked: remaining, tiebreaker: null }};
            if (remaining.length === 2) {{
                const result = breakTwoTeamWildcardTie(remaining, stats);
                return {{ ranked: [result.winner, remaining.find(t => t !== result.winner)], tiebreaker: result.tiebreaker }};
            }}
            
            let h2hSweep = null;
            for (const team of remaining) {{
                const beatsAll = remaining.every(opp => {{
                    if (opp === team) return true;
                    const h2h = stats[team].head_to_head[opp] || {{ W: 0 }};
                    return h2h.W > 0;
                }});
                if (beatsAll) {{
                    h2hSweep = team;
                    break;
                }}
            }}
            
            if (h2hSweep) {{
                const rest = remaining.filter(t => t !== h2hSweep);
                if (rest.length === 1) {{
                    return {{ ranked: [h2hSweep, rest[0]], tiebreaker: 'Head-to-head sweep' }};
                }} else {{
                    const subResult = breakMultiTeamWildcardTie(rest, stats);
                    return {{ ranked: [h2hSweep, ...subResult.ranked], tiebreaker: 'Head-to-head sweep' }};
                }}
            }}
            
            remaining.sort((a, b) => stats[b].conference_pct - stats[a].conference_pct);
            if (stats[remaining[0]].conference_pct > stats[remaining[1]].conference_pct) {{
                const winner = remaining[0];
                const rest = remaining.slice(1);
                const tiebreaker = `Баланс в конференции: ${{stats[winner].conference_W}}-${{stats[winner].conference_L}}`;
                if (rest.length === 1) {{
                    return {{ ranked: [winner, rest[0]], tiebreaker }};
                }} else if (rest.length === 2) {{
                    const result = breakTwoTeamWildcardTie(rest, stats);
                    return {{ ranked: [winner, result.winner, rest.find(t => t !== result.winner)], tiebreaker }};
                }} else {{
                    const subResult = breakMultiTeamWildcardTie(rest, stats);
                    return {{ ranked: [winner, ...subResult.ranked], tiebreaker }};
                }}
            }}
            
            remaining.sort((a, b) => {{
                if (stats[b].strength_of_victory !== stats[a].strength_of_victory) {{
                    return stats[b].strength_of_victory - stats[a].strength_of_victory;
                }}
                return stats[b].win_pct - stats[a].win_pct;
            }});
            return {{ ranked: remaining, tiebreaker: `Strength of victory (${{stats[remaining[0]].strength_of_victory.toFixed(3)}})` }};
        }}
        
        function applyDivisionTiebreaker(tiedTeams, stats) {{
            if (tiedTeams.length === 0) return {{ ranked: [], tiebreaker: null }};
            if (tiedTeams.length === 1) return {{ ranked: tiedTeams, tiebreaker: null }};
            
            if (tiedTeams.length === 2) {{
                const result = breakTwoTeamDivisionTie(tiedTeams, stats);
                return {{ ranked: [result.winner], tiebreaker: result.tiebreaker }};
            }} else {{
                return breakMultiTeamDivisionTie(tiedTeams, stats);
            }}
        }}
        
        function applyWildcardTiebreaker(tiedTeams, stats) {{
            if (tiedTeams.length === 0) return {{ ranked: [], tiebreaker: null }};
            if (tiedTeams.length === 1) return {{ ranked: tiedTeams, tiebreaker: null }};
            
            const sameDivision = tiedTeams.every(t => teamsInfo[t].division === teamsInfo[tiedTeams[0]].division);
            if (sameDivision) {{
                return applyDivisionTiebreaker(tiedTeams, stats);
            }}
            
            if (tiedTeams.length === 2) {{
                const result = breakTwoTeamWildcardTie(tiedTeams, stats);
                const loser = tiedTeams.find(t => t !== result.winner);
                return {{ ranked: [result.winner, loser], tiebreaker: result.tiebreaker }};
            }} else {{
                return breakMultiTeamWildcardTie(tiedTeams, stats);
            }}
        }}
        
        function getSeedingTiebreaker(team1, team2, stats) {{
            if (stats[team1].win_pct > stats[team2].win_pct) {{
                return `Лучший баланс (${{stats[team1].W}}-${{stats[team1].L}} vs ${{stats[team2].W}}-${{stats[team2].L}})`;
            }}
            
            const h2h1 = stats[team1].head_to_head[team2];
            if (h2h1) {{
                const h2hTotal = h2h1.W + h2h1.L + (h2h1.T || 0);
                if (h2hTotal > 0) {{
                    const h2h1Pct = (h2h1.W + 0.5 * (h2h1.T || 0)) / h2hTotal;
                    const h2h2Pct = (h2h1.L + 0.5 * (h2h1.T || 0)) / h2hTotal;
                    if (h2h1Pct > h2h2Pct) return `Личные встречи (${{h2h1.W}}-${{h2h1.L}})`;
                    if (h2h2Pct > h2h1Pct) return null;
                }}
            }}
            
            if (stats[team1].conference_pct > stats[team2].conference_pct) {{
                return `Баланс в конференции (${{stats[team1].conference_W}}-${{stats[team1].conference_L}} vs ${{stats[team2].conference_W}}-${{stats[team2].conference_L}})`;
            }}
            if (stats[team2].conference_pct > stats[team1].conference_pct) {{
                return null;
            }}
            
            const commonOpps = new Set(stats[team1].opponents.filter(o => stats[team2].opponents.includes(o)));
            if (commonOpps.size >= 4) {{
                const common1W = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf > g.pa).length;
                const common1L = stats[team1].game_results.filter(g => commonOpps.has(g.opponent) && g.pf < g.pa).length;
                const common2W = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf > g.pa).length;
                const common2L = stats[team2].game_results.filter(g => commonOpps.has(g.opponent) && g.pf < g.pa).length;
                
                const common1Pct = common1W / (common1W + common1L) || 0;
                const common2Pct = common2W / (common2W + common2L) || 0;
                
                if (common1Pct > common2Pct) {{
                    return `Матчи с общими соперниками (${{common1W}}-${{common1L}} vs ${{common2W}}-${{common2L}})`;
                }}
                if (common2Pct > common1Pct) {{
                    return null;
                }}
            }}
            
            if (stats[team1].strength_of_victory > stats[team2].strength_of_victory) {{
                return `Strength of victory (${{stats[team1].strength_of_victory.toFixed(3)}} vs ${{stats[team2].strength_of_victory.toFixed(3)}})`;
            }}
            if (stats[team2].strength_of_victory > stats[team1].strength_of_victory) {{
                return null;
            }}
            
            if (stats[team1].strength_of_schedule > stats[team2].strength_of_schedule) {{
                return `Strength of schedule (${{stats[team1].strength_of_schedule.toFixed(3)}} vs ${{stats[team2].strength_of_schedule.toFixed(3)}})`;
            }}
            if (stats[team2].strength_of_schedule > stats[team1].strength_of_schedule) {{
                return null;
            }}
            
            const confNet1 = stats[team1].conference_points_for - stats[team1].conference_points_against;
            const confNet2 = stats[team2].conference_points_for - stats[team2].conference_points_against;
            if (confNet1 > confNet2) {{
                return `Разница очков в конференции (+${{confNet1}} vs +${{confNet2}})`;
            }}
            if (confNet2 > confNet1) {{
                return null;
            }}
            
            const net1 = stats[team1].points_for - stats[team1].points_against;
            const net2 = stats[team2].points_for - stats[team2].points_against;
            if (net1 > net2) {{
                return `Разница очков (+${{net1}} vs +${{net2}})`;
            }}
            
            return null;
        }}
        
        function determinePlayoffSeeding(stats) {{
            const results = {{ AFC: [], NFC: [] }};
            const eliminated = {{ AFC: [], NFC: [] }};
            
            ['AFC', 'NFC'].forEach(conf => {{
                const confTeams = Object.keys(teamsInfo).filter(t => teamsInfo[t].conference === conf);
                
                const divisions = {{}};
                confTeams.forEach(team => {{
                    const div = teamsInfo[team].division;
                    if (!divisions[div]) divisions[div] = [];
                    divisions[div].push(team);
                }});
                
                const divisionWinners = [];
                
                for (let div in divisions) {{
                    const divTeams = divisions[div];
                    divTeams.sort((a, b) => {{
                        if (stats[b].win_pct !== stats[a].win_pct) return stats[b].win_pct - stats[a].win_pct;
                        return stats[b].W - stats[a].W;
                    }});
                    
                    const sameRecordTeams = [divTeams[0]];
                    for (let i = 1; i < divTeams.length; i++) {{
                        if (Math.abs(stats[divTeams[i]].win_pct - stats[sameRecordTeams[0]].win_pct) < 0.001) {{
                            sameRecordTeams.push(divTeams[i]);
                        }} else {{
                            break;
                        }}
                    }}
                    
                    let winner, tiebreaker = null;
                    if (sameRecordTeams.length > 1) {{
                        const result = applyDivisionTiebreaker(sameRecordTeams, stats);
                        winner = result.ranked[0];
                        tiebreaker = result.tiebreaker;
                    }} else {{
                        winner = sameRecordTeams[0];
                    }}
                    
                    let qualification = 'Победитель дивизиона';
                    if (tiebreaker) {{
                        qualification = `Победитель дивизиона (победа по tiebreaker: ${{tiebreaker}})`;
                    }}
                    
                    divisionWinners.push({{
                        team: winner,
                        record: `${{stats[winner].W}}-${{stats[winner].L}}-${{stats[winner].T}}`,
                        division: div,
                        qualification: qualification,
                        divRecord: `${{stats[winner].division_W}}-${{stats[winner].division_L}}`,
                        confRecord: `${{stats[winner].conference_W}}-${{stats[winner].conference_L}}`
                    }});
                }}
                
                divisionWinners.sort((a, b) => {{
                    if (stats[b.team].win_pct !== stats[a.team].win_pct) {{
                        return stats[b.team].win_pct - stats[a.team].win_pct;
                    }}
                    
                    const h2h_a = stats[a.team].head_to_head[b.team];
                    if (h2h_a) {{
                        const h2hTotal = h2h_a.W + h2h_a.L + (h2h_a.T || 0);
                        if (h2hTotal > 0) {{
                            const h2h_a_pct = (h2h_a.W + 0.5 * (h2h_a.T || 0)) / h2hTotal;
                            if (h2h_a_pct > 0.5) return -1;
                            if (h2h_a_pct < 0.5) return 1;
                        }}
                    }}
                    
                    if (stats[a.team].conference_pct !== stats[b.team].conference_pct) {{
                        return stats[b.team].conference_pct - stats[a.team].conference_pct;
                    }}
                    
                    if (stats[a.team].strength_of_victory !== stats[b.team].strength_of_victory) {{
                        return stats[b.team].strength_of_victory - stats[a.team].strength_of_victory;
                    }}
                    
                    if (stats[a.team].strength_of_schedule !== stats[b.team].strength_of_schedule) {{
                        return stats[b.team].strength_of_schedule - stats[a.team].strength_of_schedule;
                    }}
                    
                    const confNet_a = stats[a.team].conference_points_for - stats[a.team].conference_points_against;
                    const confNet_b = stats[b.team].conference_points_for - stats[b.team].conference_points_against;
                    if (confNet_a !== confNet_b) {{
                        return confNet_b - confNet_a;
                    }}
                    
                    const net_a = stats[a.team].points_for - stats[a.team].points_against;
                    const net_b = stats[b.team].points_for - stats[b.team].points_against;
                    return net_b - net_a;
                }});
                
                let wildCardPool = confTeams.filter(t => !divisionWinners.find(dw => dw.team === t));
                wildCardPool.sort((a, b) => {{
                    if (stats[b].win_pct !== stats[a].win_pct) return stats[b].win_pct - stats[a].win_pct;
                    return stats[b].W - stats[a].W;
                }});
                
                const wildCards = [];
                const qualifiedTeams = new Set(divisionWinners.map(dw => dw.team));
                
                while (wildCards.length < 3 && wildCardPool.length > 0) {{
                    const currentTeam = wildCardPool[0];
                    const currentWinPct = stats[currentTeam].win_pct;
                    
                    const tiedTeams = wildCardPool.filter(t => 
                        Math.abs(stats[t].win_pct - currentWinPct) < 0.001
                    );
                    
                    let rankedTeams, tiebreakerInfo = null;
                    if (tiedTeams.length > 1) {{
                        const result = applyWildcardTiebreaker(tiedTeams, stats);
                        rankedTeams = result.ranked;
                        tiebreakerInfo = result.tiebreaker;
                    }} else {{
                        rankedTeams = tiedTeams;
                    }}
                    
                    const spotsRemaining = 3 - wildCards.length;
                    const teamsToAdd = rankedTeams.slice(0, spotsRemaining);
                    
                    teamsToAdd.forEach((t, idx) => {{
                        let qualification = 'Wild Card';
                        
                        if (idx === 0 && tiebreakerInfo && tiedTeams.length > 1) {{
                            qualification = `Wild Card (победа по tiebreaker: ${{tiebreakerInfo}})`;
                        }} else if (idx === 0 && tiedTeams.length > 2 && !tiebreakerInfo) {{
                            qualification = `Wild Card (победа по tiebreaker среди ${{tiedTeams.length}} команд)`;
                        }}
                        
                        wildCards.push({{
                            team: t,
                            record: `${{stats[t].W}}-${{stats[t].L}}-${{stats[t].T}}`,
                            division: teamsInfo[t].division,
                            qualification: qualification,
                            divRecord: `${{stats[t].division_W}}-${{stats[t].division_L}}`,
                            confRecord: `${{stats[t].conference_W}}-${{stats[t].conference_L}}`
                        }});
                        
                        qualifiedTeams.add(t);
                    }});
                    
                    wildCardPool = wildCardPool.filter(t => !qualifiedTeams.has(t));
                }}
                
                const playoffTeamNames = new Set([
                    ...divisionWinners.map(d => d.team),
                    ...wildCards.map(w => w.team)
                ]);
                
                confTeams.forEach(team => {{
                    if (!playoffTeamNames.has(team)) {{
                        let reason = '';
                        const teamDiv = teamsInfo[team].division;
                        const divWinner = divisionWinners.find(dw => dw.division === teamDiv);
                        
                        if (divWinner && divWinner.team !== team) {{
                            if (Math.abs(stats[team].win_pct - stats[divWinner.team].win_pct) < 0.001) {{
                                const qualMatch = divWinner.qualification.match(/победа по tiebreaker: (.+)\\)/);
                                if (qualMatch) {{
                                    reason = `Уступили в дивизионе команде ${{divWinner.team}} (${{qualMatch[1]}})`;
                                }} else {{
                                    reason = `Уступили в дивизионе команде ${{divWinner.team}}`;
                                }}
                            }} else {{
                                const winDiff = stats[divWinner.team].W - stats[team].W;
                                reason = `Отставание от ${{divWinner.team}} в дивизионе: ${{winDiff}}`;
                            }}
                        }}
                        
                        if (wildCards.length > 0) {{
                            const lastWC = wildCards[wildCards.length - 1];
                            const wcWinPct = stats[lastWC.team].win_pct;
                            
                            if (stats[team].win_pct < wcWinPct) {{
                                const winDiff = stats[lastWC.team].W - stats[team].W;
                                if (reason) reason += '; ';
                                reason += `Отставание от последней команды Wild Card (${{lastWC.team}}: ${{lastWC.record}}): ${{winDiff}}`;
                            }} else if (Math.abs(stats[team].win_pct - wcWinPct) < 0.001) {{
                                if (reason) reason += '; ';
                                reason += `Уступили по tiebreaker за место Wild Card`;
                            }}
                        }}
                        
                        if (!reason) {{
                            reason = 'Баланс не позволил выйти в плей-офф';
                        }}
                        
                        eliminated[conf].push({{
                            team: team,
                            record: `${{stats[team].W}}-${{stats[team].L}}-${{stats[team].T}}`,
                            reason: reason,
                            divRecord: `${{stats[team].division_W}}-${{stats[team].division_L}}`,
                            confRecord: `${{stats[team].conference_W}}-${{stats[team].conference_L}}`
                        }});
                    }}
                }});
                
                results[conf] = [
                    ...divisionWinners.slice(0, 4),
                    ...wildCards
                ];
                
                for (let i = 0; i < results[conf].length; i++) {{
                    if (i < results[conf].length - 1) {{
                        const currentSeed = results[conf][i];
                        const nextSeed = results[conf][i + 1];
                        const reason = getSeedingTiebreaker(currentSeed.team, nextSeed.team, stats);
                        if (reason) {{
                            currentSeed.seedingReason = reason;
                        }}
                    }}
                }}
                
                if (results[conf].length > 0 && eliminated[conf].length > 0) {{
                    const lastSeed = results[conf][results[conf].length - 1];
                    
                    eliminated[conf].sort((a, b) => {{
                        if (stats[b.team].win_pct !== stats[a.team].win_pct) return stats[b.team].win_pct - stats[a.team].win_pct;
                        return stats[b.team].W - stats[a.team].W;
                    }});
                    
                    const firstEliminated = eliminated[conf][0];
                    const reason = getSeedingTiebreaker(lastSeed.team, firstEliminated.team, stats);
                    if (reason) {{
                        lastSeed.seedingReason = reason;
                    }}
                }}
            }});
            
            return {{ playoffs: results, eliminated }};
        }}
        
        function displayResults(playoffSeeds, eliminated, stats) {{
            ['AFC', 'NFC'].forEach(conf => {{
                const container = document.getElementById(`${{conf.toLowerCase()}}-results`);
                container.innerHTML = '';
                
                const playoffHeader = document.createElement('h4');
                playoffHeader.style.marginBottom = '15px';
                playoffHeader.style.color = '#10b981';
                playoffHeader.textContent = '✓ Участники плей-офф';
                container.appendChild(playoffHeader);
                
                playoffSeeds[conf].forEach((seed, index) => {{
                    const seedNum = index + 1;
                    const seedClass = seedNum <= 4 ? `seed-${{seedNum}}` : 'seed-wc';
                    const seedLabel = `Seed ${{seedNum}}`;
                    
                    const divLabel = seed.division ? ` • ${{seed.division.replace(conf + ' ', '')}}` : '';
                    const teamLogo = teamsInfo[seed.team].logo_url;
                    
                    const seedDiv = document.createElement('div');
                    seedDiv.className = `seed-team ${{seedClass}}`;
                    
                    let seedingReasonHtml = '';
                    if (seed.seedingReason) {{
                        seedingReasonHtml = `<div class="tiebreaker-info" style="margin-top: 8px;">🏆 Seed ${{seedNum}}: ${{seed.seedingReason}}</div>`;
                    }}
                    
                    seedDiv.innerHTML = `
                        <div class="seed-header">
                            <span class="seed-badge">${{seedLabel}}</span>
                            <span class="team-record">${{seed.record}}</span>
                        </div>
                        <div class="team-name">
                            <img src="${{teamLogo}}" class="team-logo" alt="${{seed.team}}">
                            <span>${{seed.team}}${{divLabel}}</span>
                        </div>
                        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">
                            Дивизион: ${{seed.divRecord}} | Конференция: ${{seed.confRecord}}
                        </div>
                        <div class="qualification-info">✓ ${{seed.qualification || 'Выход в плей-офф'}}</div>
                        ${{seedingReasonHtml}}
                    `;
                    container.appendChild(seedDiv);
                }});
                
                if (eliminated[conf].length > 0) {{
                    const elimHeader = document.createElement('h4');
                    elimHeader.style.marginTop = '25px';
                    elimHeader.style.marginBottom = '15px';
                    elimHeader.style.color = '#ef4444';
                    elimHeader.textContent = '✗ Команды вне плей-офф';
                    container.appendChild(elimHeader);
                    
                    eliminated[conf].sort((a, b) => {{
                        return stats[b.team].win_pct - stats[a.team].win_pct;
                    }});
                    
                    eliminated[conf].forEach(team => {{
                        const teamLogo = teamsInfo[team.team].logo_url;
                        
                        const elimDiv = document.createElement('div');
                        elimDiv.className = 'seed-team eliminated-team';
                        elimDiv.innerHTML = `
                            <div class="seed-header">
                                <span class="team-record">${{team.record}}</span>
                            </div>
                            <div class="team-name">
                                <img src="${{teamLogo}}" class="team-logo" alt="${{team.team}}">
                                <span>${{team.team}}</span>
                            </div>
                            <div style="font-size: 11px; color: #64748b; margin-top: 4px;">
                                Дивизион: ${{team.divRecord}} | Конференция: ${{team.confRecord}}
                            </div>
                            <div class="elimination-info">❌ ${{team.reason}}</div>
                        `;
                        container.appendChild(elimDiv);
                    }});
                }}
            }});
        }}
        
        initializeGames();
        if (week18Games.length === 0) simulatePlayoffs();
    </script>
</body>
</html>
'''
    return html


def generate_html(season_index=0):
    html = create_simulator_html(load_teams_data(), load_games(season_index))
    Path('docs/week18_simulator.html').write_text(html, encoding='utf-8')
    print("Week 18 simulator generated: docs/week18_simulator.html")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate the Week 18 playoff simulator for one CSV season')
    parser.add_argument('--season-index', type=int, default=0,
                        help='Zero-based CSV season index (default: 0)')
    args = parser.parse_args()
    generate_html(args.season_index)
