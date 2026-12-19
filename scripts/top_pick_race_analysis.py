#!/usr/bin/env python3
import csv
import os
from pathlib import Path
from collections import defaultdict

def read_standings():
    teams_div = {}
    with open('MEGA_teams.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            team = row['displayName'].strip()
            div = row.get('divisionName', '').strip()
            conf = row.get('conferenceName', '').strip()
            teams_div[team] = {'division': div, 'conference': conf}

    source = 'output/official_ranked_sos_by_conference.csv' if Path('spec/performance_policy.json').is_file() else 'output/ranked_sos_by_conference.csv'
    with open(source, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        standings = list(reader)

    afc_divs = defaultdict(list)
    nfc_divs = defaultdict(list)
    
    for row in standings:
        team = row['team']
        conf = row['conference']
        w = int(row['W'])
        l = int(row['L'])
        
        if team in teams_div:
            div = teams_div[team]['division']
            team_data = {
                'team': team,
                'W': w,
                'L': l,
                'T': int(row.get('T') or 0),
                'win_pct': w / (w + l) if (w + l) > 0 else 0,
                'remaining_sos': float(row['ranked_sos_avg']),
                'past_sos': float(row['past_ranked_sos_avg']),
                'total_sos': float(row['total_ranked_sos']),
                'remaining_games': int(row['remaining_games'])
            }
            
            if conf == 'AFC':
                afc_divs[div].append(team_data)
            else:
                nfc_divs[div].append(team_data)
    
    for div in afc_divs:
        afc_divs[div].sort(key=lambda x: x['win_pct'])
    
    for div in nfc_divs:
        nfc_divs[div].sort(key=lambda x: x['win_pct'])
    
    return afc_divs, nfc_divs

def get_draft_race(afc_divs, nfc_divs):
    all_teams = []
    
    for div_name in afc_divs:
        for team in afc_divs[div_name]:
            team_copy = team.copy()
            team_copy['conf'] = 'AFC'
            all_teams.append(team_copy)
    
    for div_name in nfc_divs:
        for team in nfc_divs[div_name]:
            team_copy = team.copy()
            team_copy['conf'] = 'NFC'
            all_teams.append(team_copy)
    
    all_teams.sort(key=lambda x: (x['win_pct'], -x['remaining_sos']))
    
    return all_teams[:16]

def create_markdown_report(bottom_teams):
    report = [
        "# MEGA League Draft Pick Race",
        "",
        "## Estimated draft order",
        "",
        "This estimate ranks teams by wins divided by wins plus losses. Ties appear",
        "in the record and are omitted from this percentage. A team with no wins or",
        "losses has a value of zero. Equal percentages are ordered by remaining",
        "schedule difficulty, hardest first. The league's official draft rules",
        "determine the actual order.",
        "",
        "| Estimated position | Team | Record | Remaining SoS |",
        "| --- | --- | --- | --- |",
    ]
    for i, team in enumerate(bottom_teams, 1):
        record = f"{team['W']}-{team['L']}-{team['T']}"
        report.append(f"| {i} | {team['team']} ({team['conf']}) | {record} | {team['remaining_sos']:.3f} |")

    report.extend([
        "",
        "## Projected records for the first three teams",
        "",
        "This estimate weights remaining games by schedule difficulty. Existing ties",
        "carry through the projection.",
        "",
    ])
    for team in bottom_teams[:3]:
        expected_wins = team['W'] + (team['remaining_games'] * (1.0 - team['remaining_sos']))
        expected_losses = team['L'] + (team['remaining_games'] * team['remaining_sos'])
        report.append(f"- **{team['team']}** ~{expected_wins:.1f}-{expected_losses:.1f}-{team['T']}")

    return '\n'.join(report) + '\n'


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    afc_divs, nfc_divs = read_standings()
    bottom_teams = get_draft_race(afc_divs, nfc_divs)
    
    os.makedirs('output/draft_race', exist_ok=True)
    
    markdown_report = create_markdown_report(bottom_teams)
    with open('output/draft_race/draft_race_report.md', 'w', encoding='utf-8') as f:
        f.write(markdown_report)
    
    print("\n" + "="*80)
    print("DRAFT PICK RACE ANALYSIS COMPLETE!")
    print("="*80)
    print("\nGenerated files:")
    print("  - output/draft_race/draft_race_report.md")

if __name__ == "__main__":
    main()
