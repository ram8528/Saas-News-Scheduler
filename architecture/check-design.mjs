// Offline checks for the design only. This never starts the scheduler or writes a project database.
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
const read = file => readFileSync(new URL(file,import.meta.url),'utf8');
const now = Date.parse('2026-12-28T04:30:00Z'); // Monday at 10 AM IST
const hour = 3600000;
const day = 24*hour;
const fresh = now-10*60000;
function fixture(t) {
  const db = new DatabaseSync(':memory:');
  t.after(()=>db.close());
  db.exec(read('schema.sql'));
  db.exec("INSERT INTO sources(id,name,kind,endpoint,enabled) VALUES('one','Publisher','rss','https://example.org/f',1)");
  function run(id,slot,state='ok') {
    const running=state==='running';
    db.prepare('INSERT INTO runs(id,slot_ms,started_ms,state,finished_ms,lease_token,lease_until_ms) VALUES(?,?,?,?,?,?,?)')
      .run(id,slot,slot,state,running?null:slot+1000,running?'token':null,running?slot+240000:null);
  }
  function article(id,time) {
    db.prepare("INSERT INTO stories VALUES(?,?,'software',?)").run(id,'version'+id,now);
    db.prepare("INSERT INTO articles VALUES(?,?,'one',?,?,?,?,?)").run(id,id,'entry'+id,'https://example.org/'+id,time,now,now);
  }
  function edition(id,story,runId,time,key='first',articleId=story) {
    db.prepare("INSERT INTO editions(id,story_id,article_id,run_id,change_key,change_type,kind,headline,summary,event_ms) VALUES(?,?,?,?,?,?,'release',?,'Test release',?)")
      .run(id,story,articleId,runId,key,key==='first'?'new':'update','Version '+story,time);
  }
  function feed(view='day',opts={}) {
    const batch=db.prepare("SELECT id FROM runs WHERE state IN ('ok','partial') ORDER BY slot_ms DESC LIMIT 1").get();
    return db.prepare(read('feed.sql')).all({now_ms:now,view,batch_id:batch?.id??null,source:null,category:null,
      q:null,before_ms:null,before_id:null,take:11,...opts}).map(row=>row.edition_id);
  }
  return {db,run,article,edition,feed};
}
test('Migration, reference constraints and rollback',t=>{
  const {db,run,article,edition,feed}=fixture(t);
  assert.equal(db.prepare('PRAGMA user_version').get().user_version,1);
  run(1,now); article(1,fresh); article(2,fresh);
  assert.throws(()=>edition(1,1,1,fresh,'first',2),/FOREIGN KEY/);
  db.exec('BEGIN IMMEDIATE');edition(1,1,1,fresh);db.exec('ROLLBACK');
  assert.deepEqual(feed(),[]);
  assert.deepEqual(db.prepare('PRAGMA foreign_key_check').all(),[]);
});
test('Slot uniqueness, worker exclusion and takeover after expiration',t=>{
  const {run,db}=fixture(t);
  run(1,now-2*hour,'running');
  assert.throws(()=>run(2,now,'running'),/UNIQUE/);
  db.prepare("UPDATE runs SET state='failed',finished_ms=?,lease_token=NULL,lease_until_ms=NULL WHERE state='running' AND lease_until_ms<=?").run(now,now);
  run(2,now,'running');
  assert.throws(()=>run(3,now,'ok'),/UNIQUE/);
  assert.equal(db.prepare("UPDATE runs SET state='ok' WHERE id=1 AND state='running' AND lease_token='token'").run().changes,0);
});
test('Strict 24-hour boundary, one millisecond margin, future publication and live expiry',t=>{
  const {run,article,edition,feed}=fixture(t);
  run(1,now);
  for(const [i,time] of [now-day,now-day+1,now,now+1].entries()){
    article(i+1,Math.min(now,time));edition(i+1,i+1,1,time);
  }
  assert.deepEqual(feed(),[3,2]);
  assert.deepEqual(feed('day',{now_ms:now+1}),[4,3]);
});
test('Late discovery, partial success, failed run, quiet run',t=>{
  const {run,article,edition,feed}=fixture(t);
  run(1,now-2*hour);article(1,now-3*hour);edition(1,1,1,now-3*hour);
  run(2,now,'partial');article(2,now-4*hour);edition(2,2,2,now-4*hour);
  assert.deepEqual(feed('latest'),[2]);
  assert.deepEqual(feed(),[1,2]);
  run(3,now+2*hour,'failed');
  assert.deepEqual(feed('latest',{now_ms:now+2*hour}),[2]);
  run(4,now+4*hour,'ok');
  assert.deepEqual(feed('latest',{now_ms:now+4*hour}),[]);
  assert.deepEqual(feed('day',{now_ms:now+4*hour}),[1,2]);
});
test('Canonical link, distinct versions, update suppression and latest card',t=>{
  const {db,run,article,edition,feed}=fixture(t);
  run(1,now-2*hour);article(1,now-3*hour);article(2,now-3*hour);
  edition(1,1,1,now-3*hour);edition(2,2,1,now-3*hour);
  assert.throws(()=>db.exec("UPDATE articles SET canonical_url='https://example.org/1' WHERE id=2"),/UNIQUE/);
  run(2,now,'running');edition(3,1,2,fresh,'new-facts');
  assert.deepEqual(feed(),[2,1]);
  db.prepare("UPDATE runs SET state='ok',lease_token=NULL,lease_until_ms=NULL,finished_ms=? WHERE id=2").run(now);
  assert.deepEqual(feed(),[3,2]); assert.deepEqual(feed('latest'),[3]);
  run(3,now+2*hour);
  assert.throws(()=>edition(4,1,3,now,'new-facts'),/UNIQUE/);
});
test('Literal search, publisher and category filters, page tie-break',t=>{
  const {run,article,edition,feed}=fixture(t);
  run(1,now);for(let i=1;i<=3;i++){article(i,fresh);edition(i,i,1,fresh)}
  assert.deepEqual(feed('latest',{take:2}),[3,2]);
  assert.deepEqual(feed('latest',{before_ms:fresh,before_id:2}),[1]);
  assert.deepEqual(feed('day',{q:'VERSION 2',source:'one',category:'software'}),[2]);
  assert.deepEqual(feed('day',{q:'%'}),[]);
  assert.deepEqual(feed('day',{source:'two'}),[]);
  assert.deepEqual(feed('day',{category:'ai'}),[]);
});
test('35 design slots, Indian wall clock, Friday to Monday gap',()=>{
  const dates=[];
  const formatter=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',hourCycle:'h23',hour:'2-digit',minute:'2-digit'});
  for(let d=0;d<8;d++){
    if(d===5||d===6)continue;
    for(let h=2;h<=14;h+=2){
      const date=new Date(Date.UTC(2026,11,28+d,h,30));
      assert.equal(formatter.format(date),String(h+6).padStart(2,'0')+':00');
      dates.push(date);
    }
  }
  assert.equal(dates.slice(0,-7).length,35);
  assert.equal((dates[35]-dates[34])/hour,60);
});
test('API paths are read-only and local references resolve',()=>{
  const spec=JSON.parse(read('openapi.json'));
  assert.deepEqual(Object.keys(spec.paths).sort(),['/runs','/sources','/status','/stories']);
  for(const path of Object.values(spec.paths))assert.deepEqual(Object.keys(path),['get']);
  function visit(obj){
    if(obj===null || typeof obj!=='object')return;
    if(obj.$ref)assert.ok(obj.$ref.split('/').slice(1).reduce((o,k)=>o?.[k],spec),obj.$ref);
    Object.values(obj).forEach(visit);
  }
  visit(spec);
});
