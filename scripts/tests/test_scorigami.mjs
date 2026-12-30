import assert from 'node:assert/strict';
import {scoreHistory} from '../../analytics_ui/scorigami.js';

const games = [
  {seasonNumber:2,weekNumber:1,homeScore:14,awayScore:21},
  {seasonNumber:1,weekNumber:6,homeScore:21,awayScore:14},
  {seasonNumber:1,weekNumber:2,homeScore:21,awayScore:14},
  {seasonNumber:1,weekNumber:18,homeScore:0,awayScore:0},
  {seasonNumber:1,weekNumber:19,homeScore:35,awayScore:7,postseason:true},
];
const scores = scoreHistory(games);
assert.deepEqual([...scores.keys()],['21:14','0:0']);
assert.deepEqual(scores.get('21:14'),[games[2],games[1],games[0]]);

const archived = {...games[0], edition:26, seasonNumber:4};
assert.deepEqual(scoreHistory([games[1],archived]).get('21:14'),[archived,games[1]]);
assert.deepEqual(scoreHistory(games,true).get('35:7'),[games[4]]);
