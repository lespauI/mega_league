import assert from 'node:assert/strict';
import {issueState} from '../weekly_pitch.cjs';

const meta={snapshotId:'fixture',seasonNumber:2};
const summary=(weekIndex,completedGames,scheduledGames=14)=>({weekIndex,summary:{completedGames,scheduledGames}});
const data={
  awards:{...meta,weeks:[summary(0,2)]},allplay:meta,draft:meta,weekly:null
};
const written=(season,index)=>season===2 && index===0;
assert.equal(issueState(data,meta,written),'waiting');
data.awards.weeks=[summary(0,14),summary(1,2,16)];
assert.throws(()=>issueState(data,meta,written));
data.weekly={...meta,weekIndex:0,period:{complete:true,completedGames:14,scheduledGames:14},
  rows:Array.from({length:14},()=>({kind:'result'}))};
assert.equal(issueState(data,meta,written),'ready');
assert.equal(issueState(data,meta,()=>false),'write');
assert.throws(()=>issueState(data,{...meta,snapshotId:'other'},written));
assert.throws(()=>issueState(data,{...meta,seasonNumber:3},written));
data.awards.weeks[1]=summary(1,16,16);
assert.throws(()=>issueState(data,meta,written));
data.weekly={...data.weekly,weekIndex:1,period:{complete:true,completedGames:16,scheduledGames:16},
  rows:Array.from({length:16},()=>({kind:'result'}))};
assert.equal(issueState(data,meta,written),'write');
data.weekly.rows.pop();
assert.throws(()=>issueState(data,meta,written));
