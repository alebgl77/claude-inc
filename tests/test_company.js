'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),os=require('node:os'),{spawnSync}=require('node:child_process');
const app=require('../studio/company.js'),root=path.resolve(__dirname,'..'),source=fs.readFileSync(path.join(root,'studio/company.js'),'utf8');
const context={window:{}};vm.runInNewContext(fs.readFileSync(path.join(root,'studio/company-data.js'),'utf8'),context);
const data=JSON.parse(JSON.stringify(context.window.CLAUDE_INC_COMPANY)),ids=data.departments.map(d=>d.id);
const fields={brief:'A useful project',goal:'A reviewed result',constraints:'Keep it local'};
const copy=value=>JSON.parse(JSON.stringify(value));
function project(){
  const s={schemaVersion:1,name:'Example project',brief:'PRIVATE project context 🚀',goals:['A real outcome'],constraints:['Local only'],activeDepartments:[ids[0]],departments:[...ids],tasks:[],decisions:[],events:[],revision:0};
  const event=(type,taskId,note='Recorded evidence')=>{s.events.push({revision:++s.revision,type,taskId,note});return s.revision;};event('init',null,'Project initialized');
  for(const [i,status] of app.STATUSES.entries()){
    const t={id:'task-'+i,department:ids[i],title:'Task '+i,acceptance:'Demonstrate the result.',dependsOn:[],status,artifacts:[],summary:null,blockedReason:null,reviews:[]};
    s.tasks.push(t);event('task.add',t.id);
    if(status==='planned')continue;
    event('task.start',t.id);
    if(status==='blocked'){t.blockedReason='Input missing';event('task.block',t.id);}
    if(['review','done'].includes(status)){t.artifacts=[{path:'output/result-'+i+'.md',size:12,sha256:'a'.repeat(64)}];t.summary='File produced';event('task.submit',t.id);}
    if(status==='done'){const revision=event('task.accept',t.id,'Checked against source');t.reviews.push({decision:'accept',reviewer:'ceo',note:'Checked against source',revision});}
  }
  const revision=event('decision.add',null,'Use supplied sources only');s.decisions.push({id:1,text:'Use supplied sources only',revision});
  return s;
}
class Element{
  constructor(tag='div'){this.tag=tag;this.children=[];this.attributes={};this.listeners={};this.value='';this.hidden=false;this.textContent='';this.files=[];}
  append(...children){this.children.push(...children);}replaceChildren(...children){this.children=children;}
  setAttribute(name,value){this.attributes[name]=value;}addEventListener(name,fn){this.listeners[name]=fn;}
  focus(){this.focused=true;}select(){this.selected=true;}scrollIntoView(){this.scrolled=true;}
  click(){return this.listeners.click?.();}remove(){this.removed=true;}
}
function harness({catalog=data,clipboard,search='',hash=''}={}){
  const html=fs.readFileSync(path.join(root,'studio/index.html'),'utf8'),elements=new Map([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));
  const document={readyState:'complete',body:new Element('body'),createElement:tag=>new Element(tag),getElementById(id){assert.ok(elements.has(id),'Missing real HTML id: '+id);return elements.get(id);}};
  const window={document,CLAUDE_INC_COMPANY:catalog,location:{search,hash,replace(value){window.redirect=value;}},navigator:{clipboard},setTimeout(fn){fn();},URL:{createObjectURL(blob){window.blob=blob;return 'blob:test';},revokeObjectURL(url){window.revoked=url;}}};
  const runtime={window,TextEncoder,TextDecoder,Blob,URLSearchParams};
  vm.runInNewContext(fs.readFileSync(path.join(root,'studio/harness.js'),'utf8'),runtime);
  vm.runInNewContext(source,runtime);
  const get=id=>document.getElementById(id);
  function edit(values=fields){for(const [key,id] of [['brief','project-brief'],['goal','project-goal'],['constraints','project-constraints']]){get(id).value=values[key];get(id).listeners.input();}}
  async function load(value){const raw=typeof value==='string'?value:JSON.stringify(value),buffer=new TextEncoder().encode(raw);get('project-file').files=[{size:buffer.byteLength,arrayBuffer:async()=>buffer.buffer}];await get('project-file').listeners.change();}
  return{window,document,get,edit,load};
}
function allText(node){return node.textContent+'\n'+node.children.map(allText).join('\n');}

test('canonical dataset has nine distinct departments and all sixty-four manual-backed employees',()=>{
  assert.equal(app.validateDataset(data).valid,true);assert.equal(data.departments.length,9);
  const skills=[...data.departments.flatMap(d=>d.skills),...data.staff];assert.equal(skills.length,64);assert.equal(new Set(skills.map(s=>s.id)).size,64);
  for(const skill of skills){const manual=fs.readFileSync(path.join(root,'skills',skill.id,'SKILL.md'),'utf8').replace(/\r\n/g,'\n');assert.ok(manual.includes(skill.output),skill.id);assert.ok(manual.includes('# '+skill.name),skill.id);}
  assert.deepEqual(data.staff.map(s=>s.id),['chief-of-staff','token-accountant','cto-advisor','skill-vetting','appsec-review','agent-evaluation','ai-workflow-architect','agent-reliability','ai-data-steward','ai-adoption-lead']);
  for(const department of data.departments)assert.match(department.scope,/^You /);
});
test('dataset validation rejects missing, duplicate, malformed and unsafe identifiers',()=>{
  for(const input of [null,{},[],{...data,schemaVersion:2}])assert.equal(app.validateDataset(input).valid,false);
  for(const mutate of [d=>d.departments.pop(),d=>d.staff.pop(),d=>d.departments[0].skills.pop(),d=>d.departments[0].id='../private',d=>d.staff[0].id=d.departments[0].skills[0].id,d=>d.departments[0].skills[0].output=null]){
    const value=copy(data);mutate(value);assert.equal(app.validateDataset(value).valid,false);
  }
  assert.equal(harness({catalog:null}).get('company-error').hidden,false);
});

test('directory validates both peer executive offices and the exact canonical roster',()=>{
  assert.deepEqual(data.executives.map(e=>e.id),['cto','caio']);assert.deepEqual(data.executive,data.executives[0]);
  for(const mutate of [d=>d.departments.reverse(),d=>d.departments[8].id='unknown',d=>d.executives.pop(),d=>d.executives.reverse(),d=>d.executives[1].skills[0]=d.executives[0].skills[0],d=>d.executives[1].skills[0]=d.departments[8].skills[0].id,d=>d.executive.scope='Different scope']){
    const value=copy(data);mutate(value);assert.equal(app.validateDataset(value).valid,false,mutate.toString());
  }
});

test('saved rosters accept only the historical eight or current nine in exact order',async()=>{
  for(const roster of [ids.slice(0,8),ids]){
    const s=project();s.departments=[...roster];s.activeDepartments=[...roster];
    assert.deepEqual(app.validateProject(s,data),s);const h=harness();await h.load(s);
    assert.equal(h.get('snapshot-departments').children.length,roster.length);
    assert.equal(allText(h.get('snapshot-departments')).includes('Growth'),roster.includes('growth'));
  }
  const rosters=[ids.slice(1),ids.slice(0,7),[...ids].reverse(),[...ids.slice(0,8),'sales'],[...ids.slice(0,8),'caio'],[...ids,'unknown']];
  for(const roster of rosters){const s=project();s.departments=roster;assert.throws(()=>app.validateProject(s,data),/departments/);}
  for(const mutate of [s=>s.activeDepartments=['growth'],s=>s.tasks[0].department='growth',s=>s.tasks[4].reviews[0].reviewer='growth']){
    const legacy=project();legacy.departments=ids.slice(0,8);mutate(legacy);assert.throws(()=>app.validateProject(legacy,data));
    const current=project();mutate(current);assert.deepEqual(app.validateProject(current,data),current);
  }
});

test('CAIO is never a project task owner, active department or reviewer',()=>{
  for(const schema of [1,2])for(const mutate of [s=>s.activeDepartments=['caio'],s=>s.tasks[0].department='caio',s=>s.tasks.find(t=>t.reviews.length).reviews[0].reviewer='caio']){
    const s=schema===1?project():snapshot2('dependency-ready');mutate(s);assert.throws(()=>app.validateProject(s,data));
  }
});
test('all departments are keyboard buttons and all sixty-four skills can be explored',()=>{
  const h=harness(),buttons=h.get('department-nav').children;assert.equal(buttons.length,9);assert.equal(h.get('hero-departments').children.length,9);assert.equal(h.get('staff-list').children.length,2);assert.equal(h.get('cto-skills').children.length,4);assert.equal(h.get('caio-skills').children.length,4);
  buttons.forEach((b,i)=>{assert.equal(b.tag,'button');b.click();assert.equal(h.get('department-name').textContent,data.departments[i].name);assert.equal(h.get('employee-list').children.length,6);assert.equal(b.attributes['aria-pressed'],'true');assert.ok(allText(h.get('employee-list')).includes(data.departments[i].skills[0].id));});
  h.get('hero-departments').children[1].click();assert.equal(h.get('department-name').focused,true);assert.equal(h.get('departments').scrolled,true);
});
test('legacy exact query and hash recipes reach Mission Studio without propagating private text',()=>{
  for(const id of data.missionIds){assert.equal(app.legacyMission('?mission='+id,'',data),'missions.html#mission='+id);assert.equal(harness({hash:'#mission='+id}).window.redirect,'missions.html#mission='+id);}
  for(const s of ['?mission=unknown','?mission=launch&brief=PRIVATE','?mission=%6caunch','#mission=launch\n','?mission=__proto__'])assert.equal(app.legacyMission(s,'',data),null);
});
test('literal founder sections preserve Unicode, whitespace, line endings, and fenced malicious-looking text',()=>{
  const raw='  \tCafé 🚀 你好 e\u0301\r\n</textarea><script>literal()</script>\n'+String.fromCharCode(96).repeat(9)+'\n  ';
  const f={brief:raw,goal:'\tGoal\r\n ',constraints:'<img src=x onerror=attack()> & $(touch X)'};
  const output=app.composeBrief(data,f,[ids[3],ids[0]]);
  for(const value of Object.values(f))assert.ok(output.includes(value));
  assert.ok(output.includes(String.fromCharCode(96).repeat(10)+'text\n'+raw+'\n'+String.fromCharCode(96).repeat(10)));
  assert.match(output,/All nine departments remain available/);for(const id of ids)assert.ok(output.includes(id));
  assert.match(output,/preferences, not exclusions/);assert.match(output,/dependencies.*acceptance checks/);assert.match(output,/PASS, FAIL, or NOT RUN/);
  assert.equal(app.bytes(output),Buffer.byteLength(output,'utf8'));
});
test('complete export enforces the exact 8000 UTF-8 byte boundary including metadata',()=>{
  const f={brief:'x',goal:'',constraints:''},overhead=app.bytes(app.buildBrief(data,f,[]))-1;
  f.brief='x'.repeat(8000-overhead);assert.equal(app.bytes(app.composeBrief(data,f,[])),8000);
  f.brief+='x';assert.equal(app.validateDraft(data,f,[]).valid,false);assert.throws(()=>app.composeBrief(data,f,[]));
  f.brief='🚀'.repeat(Math.floor((8000-overhead)/4));assert.equal(app.validateDraft(data,f,[]).valid,true);f.brief+='🚀';assert.equal(app.validateDraft(data,f,[]).valid,false);
});
test('invalid text, controls, unpaired surrogates and unknown preferences cannot export',()=>{
  for(const raw of ['',null,undefined,' \t\r\n','x\u0000','x\u007f','x\ud800','x\udfff','x'.repeat(8001)]){
    assert.throws(()=>app.composeBrief(data,{...fields,brief:raw},[]));assert.equal(app.validText(raw),false);
  }
  for(let code=0;code<=159;code++){if(code>31&&code<127)continue;assert.equal(app.validText('ok'+String.fromCharCode(code)),[9,10,13].includes(code));}
  for(const prefs of [['unknown'],[ids[0],ids[0]],null])assert.throws(()=>app.composeBrief(data,fields,prefs));
  for(const key of ['goal','constraints'])assert.throws(()=>app.composeBrief(data,{...fields,[key]:'x\ud800'},[]));
  assert.equal(app.validText('\ufeff'),true);assert.equal(app.validText('\u200b'),true);
  for(const value of ['\u00a0','\u1680','\u2000','\u2028','\u202f','\u205f','\u3000'])assert.equal(app.validText(value),false);
});
test('draft stays freeform; selecting preferences does not exclude any department',()=>{
  const h=harness();assert.equal(h.get('download-brief').disabled,true);h.edit();
  const checkbox=h.get('department-preferences').children[1].children[0];checkbox.checked=true;checkbox.listeners.change();
  assert.equal(h.get('download-brief').disabled,false);assert.equal(h.get('department-nav').children.length,9);assert.equal(h.get('project-brief').value,fields.brief);
  h.edit({...fields,brief:' '});assert.equal(h.get('copy-ceo').disabled,true);assert.equal(h.get('brief-error').hidden,false);assert.equal(h.get('project-brief').attributes['aria-invalid'],'true');
});
test('downloaded UTF-8 Blob matches complete brief exactly and releases its URL',async()=>{
  const h=harness();h.edit({...fields,brief:' \tExact café 🚀\r\n'});
  h.get('download-brief').click();assert.equal(await h.window.blob.text(),app.composeBrief(data,{...fields,brief:' \tExact café 🚀\r\n'},[]));
  const link=h.document.body.children.at(-1);assert.equal(link.download,'company-brief.md');assert.equal(link.removed,true);assert.equal(h.window.revoked,'blob:test');assert.match(h.get('action-status').textContent,/Download requested/);
});
test('download errors are visible and release any allocated URL',()=>{
  const h=harness();h.edit();h.document.body.append=()=>{throw new Error('Denied');};h.get('download-brief').click();
  assert.match(h.get('action-status').textContent,/could not start/);assert.equal(h.window.revoked,'blob:test');
});
test('clipboard absence or rejection has a visible exact manual-copy fallback',async()=>{
  for(const [kind,command] of [['plugin','/orgware:company'],['direct','/company']])for(const clipboard of [undefined,{writeText:()=>Promise.reject(new Error('Denied'))}]){
    const h=harness({clipboard});assert.equal(h.get('installation-kind').value,'plugin');h.get('installation-kind').value=kind;h.get('installation-kind').listeners.change();h.edit();await h.get('copy-ceo').click();assert.equal(h.get('copy-fallback').hidden,false);assert.equal(h.get('manual-copy').value,command+'\n\n'+app.composeBrief(data,fields,[]));assert.equal(h.get('manual-copy').selected,true);assert.match(h.get('action-status').textContent,/unavailable/);
  }
});

test('copy selects the explicit installation namespace and never changes downloaded brief content',async()=>{
  const html=fs.readFileSync(path.join(root,'studio/index.html'),'utf8');assert.match(html,/<label for="installation-kind">Claude Code installation<\/label>/);assert.match(html,/<option value="plugin" selected>Plugin<\/option>/);assert.match(html,/<option value="direct">Direct installation<\/option>/);
  let copied;const h=harness({clipboard:{writeText:async value=>{copied=value;}}});h.edit();await h.get('copy-ceo').click();assert.equal(copied,'/orgware:company\n\n'+app.composeBrief(data,fields,[]));
  h.get('installation-kind').value='direct';h.get('installation-kind').listeners.change();await h.get('copy-ceo').click();assert.equal(copied,'/company\n\n'+app.composeBrief(data,fields,[]));h.get('download-brief').click();assert.equal(await h.window.blob.text(),app.composeBrief(data,fields,[]));
  h.get('installation-kind').value='plugin; malicious';await h.get('copy-ceo').click();assert.match(h.get('action-status').textContent,/Choose Plugin or Direct/);assert.equal(h.get('copy-fallback').hidden,true);
});
test('clipboard completion is honest and stale completions cannot restore private data',async()=>{
  let resolve;const h=harness({clipboard:{writeText:()=>new Promise(done=>{resolve=done;})}});h.edit();const pending=h.get('copy-ceo').click();assert.equal(h.get('action-status').textContent,'');resolve();await pending;assert.match(h.get('action-status').textContent,/copied/);
  for(const action of ['edit','download','installation']){let reject;const g=harness({clipboard:{writeText:()=>new Promise((_,fail)=>{reject=fail;})}});g.edit();const old=g.get('copy-ceo').click();if(action==='edit')g.edit({...fields,brief:'New draft'});else if(action==='installation'){g.get('installation-kind').value='direct';g.get('installation-kind').listeners.change();}else g.get('download-brief').click();reject(new Error('Denied'));await old;assert.equal(g.get('copy-fallback').hidden,true);assert.equal(g.get('manual-copy').value,'');}
});
test('realistic multi-department state validates every lifecycle status and displays actual tasks',async()=>{
  const s=project();assert.deepEqual(app.parseProject(JSON.stringify(s),data),s);const h=harness();await h.load(s);
  assert.equal(h.get('project-board').hidden,false);assert.equal(h.get('snapshot-name').textContent,s.name);assert.equal(h.get('snapshot-departments').children.length,9);assert.equal(h.get('snapshot-tasks').children.length,5);
  assert.match(allText(h.get('snapshot-tasks')),/task-4/);assert.match(allText(h.get('snapshot-tasks')),/Recorded review: accept · ceo/);assert.match(allText(h.get('snapshot-tasks')),/output\/result-4.md/);
  assert.match(allText(h.get('snapshot-context')),/PRIVATE project context 🚀/);assert.match(allText(h.get('snapshot-decisions')),/Use supplied sources only/);
});
test('malformed, ambiguous, oversized or unknown-schema project JSON is rejected',()=>{
  for(const value of ['',null,'{}','[]','{bad','{"schemaVersion":1,"schemaVersion":1}','{"x":{"a":1,"\\u0061":2}}','['.repeat(33)+']'.repeat(33),' '.repeat(app.MAX_STATE_BYTES+1)])assert.throws(()=>app.parseProject(value,data));
  const cases=[s=>s.schemaVersion=2,s=>s.privateExtra='x',s=>s.name='x'.repeat(257),s=>s.brief='x\u0000',s=>s.activeDepartments=[],s=>s.departments.reverse(),s=>s.revision=2049,s=>s.tasks=Array(129).fill(s.tasks[0]),s=>s.goals=Array(33).fill('x'),s=>s.events.pop(),s=>s.decisions[0].revision=999];
  for(const mutate of cases){const s=project();mutate(s);assert.throws(()=>app.validateProject(s,data),mutate.toString());}
});
test('contradictory task states, dependencies, reviews and histories fail validation',()=>{
  const cases=[s=>s.tasks[0].status='running',s=>s.tasks[1].id=s.tasks[0].id,s=>s.tasks[0].dependsOn=['task-1'],s=>s.tasks[1].dependsOn=['task-0'],s=>s.tasks[2].blockedReason=null,s=>s.tasks[3].artifacts=[],s=>s.tasks[3].summary=null,s=>s.tasks[4].reviews[0].reviewer=s.tasks[4].department,s=>s.tasks[4].reviews[0].note='Conflicting note',s=>s.tasks[4].reviews=[],s=>s.events[1].type='__proto__',s=>s.events[1].type=['task.add'],s=>s.events[1].taskId='missing',s=>s.events[2].type='task.submit',s=>s.decisions[0].text='Conflicting decision'];
  for(const mutate of cases){const s=project();mutate(s);assert.throws(()=>app.validateProject(s,data),mutate.toString());}
});
test('artifact names must stay portable and relative; hashes and sizes are only recorded metadata',()=>{
  for(const value of ['/private/file','../secret','a/../b','C:/private','x:y','a\\b','a//b','a/.','.claude/company/project.json']){
    const s=project();s.tasks[3].artifacts[0].path=value;assert.throws(()=>app.validateProject(s,data),value);
  }
  for(const [key,value] of [['size',-1],['size',2**30],['sha256','bad']]){const s=project();s.tasks[3].artifacts[0][key]=value;assert.throws(()=>app.validateProject(s,data));}
  for(const value of ['résultats/rapport été.md','資料/結果 🚀.md','COM10.txt','normal¹.md']){const s=project();s.tasks[3].artifacts[0].path=value;assert.deepEqual(app.validateProject(s,data),s);}
});

test('legacy POSIX artifact names stay readable and receive an inert portability warning',async()=>{
  for(const value of ['report?.md','report|final.md','report*.md','report<final>.md','report"final.md','COM¹.txt','LPT².txt','COM³.txt','NUL .txt','CONIN$','conout$.log','folder/COM1 .md','a.','a ']){
    const s=project();s.tasks[3].artifacts[0].path=value;assert.deepEqual(app.validateProject(s,data),s);const h=harness();await h.load(s);assert.ok(allText(h.get('snapshot-context')).includes(value));assert.match(allText(h.get('snapshot-context')),/not portable across operating systems/);assert.ok(allText(h.get('snapshot-tasks')).includes(value));
  }
  const h=harness();await h.load(project());assert.doesNotMatch(allText(h.get('snapshot-context')),/not portable/);
});
test('imported text is inert, never leaks to exports, and reset clears displayed private state',async()=>{
  const h=harness();h.edit();const s=project();s.name='</h3><script>attack()</script>';s.brief='<img src=x onerror=attack()> PRIVATE IMPORT';
  await h.load(s);assert.equal(h.get('snapshot-name').textContent,s.name);assert.ok(allText(h.get('snapshot-context')).includes(s.brief));
  h.get('download-brief').click();assert.ok(!(await h.window.blob.text()).includes('PRIVATE IMPORT'));assert.equal(h.get('project-brief').value,fields.brief);
  h.get('reset-project').click();assert.equal(h.get('project-board').hidden,true);assert.equal(h.get('snapshot-name').textContent,'');assert.equal(h.get('snapshot-context').children.length,0);assert.equal(h.get('project-brief').value,fields.brief);
});
test('invalid imports preserve the old snapshot and failed reads show an error',async()=>{
  const h=harness();await h.load(project());await h.load('{broken');assert.equal(h.get('snapshot-name').textContent,'Example project');assert.equal(h.get('import-error').hidden,false);
  for(const file of [{size:app.MAX_STATE_BYTES+1,arrayBuffer:()=>{throw new Error('Must not read');}},{size:2,arrayBuffer:async()=>new Uint8Array([0xff,0xfe]).buffer},{size:1,arrayBuffer:async()=>{throw new Error('Denied');}}]){
    h.get('project-file').files=[file];await h.get('project-file').listeners.change();assert.equal(h.get('import-error').hidden,false);assert.equal(h.get('snapshot-name').textContent,'Example project');
  }
});
test('a newer import or explicit close supersedes pending file reads',async()=>{
  for(const action of ['load','reset']){
    const h=harness();let resolve;h.get('project-file').files=[{size:100,arrayBuffer:()=>new Promise(done=>{resolve=done;})}];const pending=h.get('project-file').listeners.change();
    if(action==='load'){const newer=project();newer.name='New snapshot';await h.load(newer);}else h.get('reset-project').click();
    resolve(new TextEncoder().encode(JSON.stringify(project())).buffer);await pending;
    assert.equal(h.get('snapshot-name').textContent,action==='load'?'New snapshot':'');assert.equal(h.get('project-board').hidden,action==='reset');
  }
});
test('privacy and safe-command contract is enforced by static source and real HTML fixtures',()=>{
  assert.doesNotMatch(source,/\.innerHTML\b|\.outerHTML\b|insertAdjacentHTML|document\.write\b|\bfetch\s*\(|XMLHttpRequest|localStorage|sessionStorage|sendBeacon|location\.(?:href|search|hash)\s*=/);
  const html=fs.readFileSync(path.join(root,'studio/index.html'),'utf8');assert.match(html,/company project init --name 'My project' --brief-file company-brief\.md/);assert.match(html,/company project start/);assert.match(html,/company project status/);assert.match(html,/\.claude\/company\/project\.json/);assert.doesNotMatch(html,/<script[^>]+src="https?:|<link[^>]+href="https?:[^"]+"[^>]+rel="stylesheet"/);
  assert.match(fs.readFileSync(path.join(root,'studio/missions.html'),'utf8'),/src="studio\.js"/);assert.match(html,/href="missions\.html"/);
});
test('company generator is deterministic, current, profile-free, and check mode writes nothing',()=>{
  const python=process.env.PYTHON||'python';
  const run=(args,cwd=root)=>spawnSync(python,args,{cwd,encoding:'utf8',timeout:20000});
  const result=run(['-B','scripts/build_company.py','--check']);assert.equal(result.status,0,result.stderr);
  const temporary=fs.mkdtempSync(path.join(os.tmpdir(),'company-data-test-'));
  try{
    for(const dir of ['scripts','skills','agents','commands','bin'])fs.cpSync(path.join(root,dir),path.join(temporary,dir),{recursive:true});
    fs.mkdirSync(path.join(temporary,'studio'));const target=path.join(temporary,'studio/company-data.js');
    assert.equal(run(['-B','scripts/build_company.py','--check'],temporary).status,1);assert.equal(fs.existsSync(target),false);
    assert.equal(run(['-B','scripts/build_company.py'],temporary).status,0);const before=fs.readFileSync(target);assert.deepEqual(before,fs.readFileSync(path.join(root,'studio/company-data.js')));
    for(const name of ['org-chart.svg','company-preview.svg','social-preview.svg'])assert.deepEqual(fs.readFileSync(path.join(temporary,'studio',name)),fs.readFileSync(path.join(root,'studio',name)));
    const asset=path.join(temporary,'assets/org-chart.svg');assert.deepEqual(fs.readFileSync(asset),fs.readFileSync(path.join(temporary,'studio/org-chart.svg')));
    fs.writeFileSync(asset,'STALE README DIAGRAM');const assetStat=fs.statSync(asset).mtimeMs;
    assert.equal(run(['-B','scripts/build_company.py','--check'],temporary).status,1);assert.equal(fs.readFileSync(asset,'utf8'),'STALE README DIAGRAM');assert.equal(fs.statSync(asset).mtimeMs,assetStat);
    fs.copyFileSync(path.join(temporary,'studio/org-chart.svg'),asset);
    assert.equal(run(['-B','scripts/build_company.py','--check'],temporary).status,0);const stat=fs.statSync(target).mtimeMs;
    for(const name of ['company-preview.svg','social-preview.svg']){
      const preview=path.join(temporary,'studio',name);fs.writeFileSync(preview,'STALE DIAGRAM');
      const staleStat=fs.statSync(preview).mtimeMs;assert.equal(run(['-B','scripts/build_company.py','--check'],temporary).status,1);assert.equal(fs.readFileSync(preview,'utf8'),'STALE DIAGRAM');assert.equal(fs.statSync(preview).mtimeMs,staleStat);
      fs.copyFileSync(path.join(root,'studio',name),preview);
    }
    const manual=path.join(temporary,'skills',data.departments[0].skills[0].id,'SKILL.md');fs.writeFileSync(manual,fs.readFileSync(manual,'utf8').replace('## Output format','## Output format\n\nCANONICAL OUTPUT CHANGE'));
    assert.equal(run(['-B','scripts/build_company.py','--check'],temporary).status,1);assert.deepEqual(fs.readFileSync(target),before);assert.equal(fs.statSync(target).mtimeMs,stat);
    const generated=before.toString('ascii');assert.doesNotMatch(generated,/<|C:\\\\Users|company-team\.md|PRIVATE/);
  }finally{assert.equal(path.dirname(path.resolve(temporary)),path.resolve(os.tmpdir()));assert.ok(path.basename(temporary).startsWith('company-data-test-'));fs.rmSync(temporary,{recursive:true,force:true});}
});

test('pasted CLI JSON uses the same board validation, clears raw data, and stays out of founder exports',async()=>{
  const h=harness();h.edit();h.get('project-json').value=JSON.stringify(project());h.get('open-pasted-project').click();
  assert.equal(h.get('snapshot-name').textContent,'Example project');assert.equal(h.get('project-json').value,'');assert.equal(h.get('paste-snapshot').open,false);
  h.get('download-brief').click();assert.ok(!(await h.window.blob.text()).includes('PRIVATE project context'));
  h.get('project-json').value='{invalid';h.get('open-pasted-project').click();assert.equal(h.get('import-error').hidden,false);assert.equal(h.get('snapshot-name').textContent,'Example project');assert.equal(h.get('project-json').value,'{invalid');
  h.get('project-json').value='x'.repeat(app.MAX_STATE_BYTES+1);h.get('open-pasted-project').click();assert.equal(h.get('snapshot-name').textContent,'Example project');
  h.get('reset-project').click();assert.equal(h.get('project-json').value,'');assert.equal(h.get('snapshot-name').textContent,'');
});
test('pasting a snapshot supersedes any pending file read and cannot restore older private state',async()=>{
  const h=harness();let resolve;h.get('project-file').files=[{size:100,arrayBuffer:()=>new Promise(done=>{resolve=done;})}];const pending=h.get('project-file').listeners.change();
  const newer=project();newer.name='Pasted company';h.get('project-json').value=JSON.stringify(newer);h.get('open-pasted-project').click();
  resolve(new TextEncoder().encode(JSON.stringify(project())).buffer);await pending;assert.equal(h.get('snapshot-name').textContent,'Pasted company');assert.equal(h.get('project-json').value,'');
});

test('a downloaded company brief initializes the real CLI and its multi-department board imports unchanged',async()=>{
  const temporary=fs.mkdtempSync(path.join(os.tmpdir(),'company-cli-browser-'));
  const helper=path.join(root,'skills/chief-of-staff/scripts/project.py');
  const run=(...args)=>{const r=spawnSync(process.env.PYTHON||'python',['-B',helper,...args],{cwd:temporary,encoding:'utf8',timeout:20000});assert.equal(r.status,0,r.stderr);return r.stdout;};
  try{
    const founder={brief:' \tCLI integration fixture café 🚀\r\n',goal:'Verify browser / CLI parity',constraints:'Synthetic local test'};
    const brief=app.composeBrief(data,founder,['marketing']);
    fs.writeFileSync(path.join(temporary,'company-brief.md'),brief,'utf8');
    run('init','--name','Browser CLI fixture','--brief-file','company-brief.md');
    run('task','add','--id','offer','--department','marketing','--title','Create fixture offer','--acceptance','Contains synthetic fixture label');
    run('task','add','--id','site','--department','developers','--title','Use reviewed offer','--acceptance','Uses the accepted fixture','--depends-on','offer');
    run('task','start','offer');
    fs.writeFileSync(path.join(temporary,'offer.md'),'Synthetic fixture only. No business claim.','utf8');
    run('task','submit','offer','--artifact','offer.md','--summary','Wrote synthetic fixture');
    run('task','review','offer','--decision','accept','--reviewer','ceo','--note','Verified fixture label');
    run('task','start','site');
    run('decision','add','--text','Keep the integration fixture local.');
    const output=run('status','--format','json'),state=app.parseProject(output,data);
    assert.equal(state.brief,brief);assert.equal(state.tasks[0].status,'done');assert.equal(state.tasks[1].status,'active');assert.deepEqual(state.tasks[1].dependsOn,['offer']);
    const h=harness();await h.load(output);assert.equal(h.get('snapshot-name').textContent,'Browser CLI fixture');
    assert.match(allText(h.get('snapshot-tasks')),/Recorded review: accept · ceo/);assert.match(allText(h.get('snapshot-tasks')),/Depends on: offer/);
  }finally{assert.equal(path.dirname(path.resolve(temporary)),path.resolve(os.tmpdir()));assert.ok(path.basename(temporary).startsWith('company-cli-browser-'));fs.rmSync(temporary,{recursive:true,force:true});}
});

const harnessFixtures=require('./harness-fixtures.json');
const snapshot2=name=>copy(harnessFixtures.states.find(f=>f.name===name).state);
test('schema 2 displays stage, effort, lifetime usage, next action and literal recorded gate evidence',async()=>{
  const h=harness(),s=snapshot2('dependency-ready');h.edit();
  const privateText='<script>PRIVATE GATE OBSERVATION</script>',locator='javascript:PRIVATE LOCATOR';s.harness.assessments[0].results[0].observation=privateText;s.harness.assessments[0].results[0].evidence[0].locator=locator;
  await h.load(s);assert.equal(h.get('project-board').hidden,false);
  const overview=allText(h.get('snapshot-harness')),tasks=allText(h.get('snapshot-tasks'));
  assert.match(overview,/build stage · balanced effort/);assert.match(overview,/Next action from this snapshot: start/);assert.match(overview,/not verified here/);
  assert.match(tasks,/1 \/ 3 iterations used/);assert.match(tasks,/Last iteration: 1 · submitted at revision 6/);assert.match(tasks,/Gate review: cto · accept · revision 7/);assert.match(tasks,/RECORDED PASS/);assert.ok(tasks.includes(privateText));assert.ok(tasks.includes(locator));
  h.get('download-brief').click();assert.ok(!(await h.window.blob.text()).includes('PRIVATE'));assert.equal(h.get('project-brief').value,fields.brief);
  h.get('reset-project').click();for(const id of ['snapshot-harness','snapshot-tasks','snapshot-context','snapshot-decisions'])assert.equal(h.get(id).children.length,0,id);assert.equal(h.get('snapshot-name').textContent,'');
});
test('a schema 1 replacement clears all schema 2 controls and gate evidence',async()=>{
  const h=harness();await h.load(snapshot2('dependency-ready'));assert.match(allText(h.get('snapshot-tasks')),/RECORDED PASS/);
  await h.load(project());assert.equal(h.get('snapshot-harness').children.length,0);assert.doesNotMatch(allText(h.get('snapshot-tasks')),/RECORDED PASS|Gate review:|iterations used/);assert.equal(h.get('snapshot-name').textContent,'Example project');
});
test('schema 2 pending reads cannot restore evidence after newer paste, file import, or close',async()=>{
  for(const action of ['paste','file','close']){
    const h=harness();await h.load(snapshot2('dependency-ready'));let resolve;
    h.get('project-file').files=[{size:100,arrayBuffer:()=>new Promise(done=>{resolve=done;})}];const pending=h.get('project-file').listeners.change();
    if(action==='paste'){h.get('project-json').value=JSON.stringify(project());h.get('open-pasted-project').click();}
    else if(action==='file')await h.load(project());else h.get('reset-project').click();
    resolve(new TextEncoder().encode(JSON.stringify(snapshot2('dependency-ready'))).buffer);await pending;
    assert.equal(h.get('snapshot-harness').children.length,0);assert.doesNotMatch(allText(h.get('snapshot-tasks')),/RECORDED PASS|Gate review:|iterations used/);assert.equal(h.get('snapshot-name').textContent,action==='close'?'':'Example project');assert.equal(h.get('project-json').value,'');
  }
});
test('new unassessed round never displays earlier PASS as its current gate result',async()=>{
  const h=harness(),s=snapshot2('dependency-ready'),t=s.tasks[0];t.status='review';t.reviews[0].decision='revise';s.events.at(-1).type='task.revise';
  s.events.push({revision:++s.revision,type:'task.submit',taskId:t.id,note:'New round'});s.harness.rounds.push({...copy(s.harness.rounds[0]),submitRevision:s.revision});
  await h.load(s);assert.equal(h.get('project-board').hidden,false);const text=allText(h.get('snapshot-tasks'));assert.match(text,/UNASSESSED UNKNOWN/);assert.doesNotMatch(text,/RECORDED PASS|Gate review:/);assert.match(text,/Last iteration: 2 · submitted at revision 8/);
});
test('historical accepted task with a prototype property name stays inert and explicitly ungated',async()=>{
  const h=harness(),s=snapshot2('dependency-ready'),t=s.tasks[0];t.id='constructor';t.reviews[0].reviewer='ceo';t.reviews[0].revision=5;s.tasks=[t];s.decisions=[];
  s.events=[{type:'init',taskId:null,note:'Initial project'},{type:'task.add',taskId:t.id,note:'Task'},{type:'task.start',taskId:t.id,note:'Start'},{type:'task.submit',taskId:t.id,note:'Submitted'},{type:'task.accept',taskId:t.id,note:t.reviews[0].note},{type:'harness.generate',taskId:null,note:'Business harness enabled'}].map((e,i)=>({...e,revision:i+1}));
  s.revision=6;s.harness.enabledRevision=6;s.harness.policies={};s.harness.rounds=[];s.harness.assessments=[];
  await h.load(s);assert.equal(h.get('project-board').hidden,false);assert.match(allText(h.get('snapshot-tasks')),/Historical acceptance before harness activation\. No harness gates were verified/);assert.doesNotMatch(allText(h.get('snapshot-tasks')),/RECORDED PASS/);
});
test('generated diagrams and executive cards name the current company',()=>{
  const html=fs.readFileSync(path.join(root,'studio/index.html'),'utf8'),h=harness();
  assert.match(html,/alt="[^"]*Developers, Designers, Marketing, Social Media, Finance, Small Business, Legal, Sales, and Growth/);assert.match(html,/CEO, CTO and CAIO lead together/);
  for(const id of ['cto','caio'])assert.doesNotMatch(allText(h.get(id+'-skills')),/Catalog grouping|peer executive of the CEO/);
  assert.match(html,/og:image:width" content="1280"/);assert.match(html,/og:image:height" content="640"/);
  assert.ok(html.includes('twitter:image" content="'+identityBase+'cover.jpg"'));
  assert.doesNotMatch(html,/company-team\.png/);
  const diagram=fs.readFileSync(path.join(root,'studio/org-chart.svg'),'utf8');
  for(const skill of [...data.departments.flatMap(d=>d.skills),...data.staff])assert.ok(diagram.includes('>'+skill.id+'</text>'),skill.id);
  for(const name of ['CEO','CTO','CAIO'])assert.ok(diagram.includes('>'+name+'</text>'));
  assert.equal((diagram.match(/>PEER EXECUTIVE<\/text>/g)||[]).length,3);
});

// Pages stages the original diagrams. The two photographs live in the public repository.
const identityBase='https://raw.githubusercontent.com/alebgl77/claude-inc/main/studio/identity/';
function jpegSize(name){
  const file=path.join(root,'studio','identity',name);
  assert.ok(fs.lstatSync(file).isFile(),name);
  const bytes=fs.readFileSync(file);
  assert.equal(bytes.readUInt16BE(0),0xffd8,name);
  for(let offset=2;offset+9<bytes.length;){
    assert.equal(bytes[offset],0xff,name);
    const marker=bytes[offset+1],length=bytes.readUInt16BE(offset+2);
    assert.ok(length>=2 && offset+2+length<=bytes.length,name);
    if(marker===0xc0 || marker===0xc2)return [bytes.readUInt16BE(offset+7),bytes.readUInt16BE(offset+5)];
    if(marker===0xda)break;
    offset+=2+length;
  }
  assert.fail('Expected a baseline or progressive JPEG frame in '+name);
}

test('the opening decision leads to the same data stewardship case with or without a model',()=>{
  const html=fs.readFileSync(path.join(root,'studio/index.html'),'utf8');
  const readme=fs.readFileSync(path.join(root,'README.md'),'utf8');
  assert.ok(readme.includes('](studio/identity/cover.jpg)'));
  assert.ok(html.includes('src="'+identityBase+'paper.jpg"'));
  assert.deepEqual(jpegSize('paper.jpg'),[900,900]);
  const trial=app.skillTrial('ai-data-steward','gemini-cli');
  assert.ok(html.includes('href="'+trial.link.replace('&','&amp;')+'"'));
  assert.ok(readme.includes('https://alebgl77.github.io/claude-inc/'+trial.link));
  const choices=[...html.matchAll(/name="duration" type="radio" value="([^"]+)"/g)].map(m=>m[1]);
  const sample=JSON.parse(trial.sample);
  assert.deepEqual(choices,[String(sample.crm_days),String(sample.billing_days),'confirm']);
  assert.equal(sample.trial_days,null);
  assert.equal(sample.ask_owner,true);
});

test('Pages staging contains every local HTML resource and social images match repository files',()=>{
  const workflow=fs.readFileSync(path.join(root,'.github/workflows/studio-pages.yml'),'utf8');
  const files=workflow.match(/for file in ([^;\n]+); do/);assert.ok(files,'Pages public file allowlist is missing');
  const copies=files[1].trim().split(/\s+/).map(name=>['studio/'+name,name]);
  for(const match of workflow.matchAll(/^\s*cp ([\w./-]+) _site\/([\w.-]+)\s*$/gm))copies.push([match[1],match[2]]);
  const temporary=fs.mkdtempSync(path.join(os.tmpdir(),'company-pages-test-')),base=new URL('https://alebgl77.github.io/claude-inc/');
  try{
    for(const [source,name] of copies){const file=path.join(root,source);assert.equal(fs.lstatSync(file).isFile(),true,source);fs.copyFileSync(file,path.join(temporary,name));}
    for(const name of ['index.html','missions.html']){
      const html=fs.readFileSync(path.join(temporary,name),'utf8'),metadata={};
      for(const [tag] of html.matchAll(/<(?:a|img|script|link|meta)\b[^>]*>/g)){
        const attributes=Object.fromEntries([...tag.matchAll(/([\w:-]+)="([^"]*)"/g)].map(match=>[match[1],match[2]]));
        if(tag.startsWith('<meta'))metadata[attributes.property||attributes.name]=attributes.content;
        const references=[attributes.src,attributes.href];
        if(/^(?:og|twitter):image$/.test(attributes.property||attributes.name||''))references.push(attributes.content);
        for(const reference of references.filter(Boolean)){
          const url=new URL(reference,new URL(name,base));if(url.origin!==base.origin)continue;
          assert.ok(url.pathname.startsWith(base.pathname),name+': '+reference);
          const local=decodeURIComponent(url.pathname.slice(base.pathname.length))||'index.html';
          assert.equal(fs.existsSync(path.join(temporary,local)),true,name+': unpublished '+reference);
        }
      }
      assert.equal(metadata['og:image'],metadata['twitter:image']);
      if(name==='index.html'){
        assert.equal(metadata['og:image'],identityBase+'cover.jpg');
        assert.equal(metadata['og:image:type'],'image/jpeg');
        assert.deepEqual(jpegSize('cover.jpg'),[Number(metadata['og:image:width']),Number(metadata['og:image:height'])]);
        continue;
      }
      assert.equal(metadata['og:image:type'],'image/png');
      const preview=fs.readFileSync(path.join(temporary,new URL(metadata['og:image']).pathname.slice(base.pathname.length)));
      assert.deepEqual([...preview.subarray(0,8)],[137,80,78,71,13,10,26,10]);
      assert.equal(Number(metadata['og:image:width']),preview.readUInt32BE(16));assert.equal(Number(metadata['og:image:height']),preview.readUInt32BE(20));
    }
  }finally{assert.equal(path.dirname(path.resolve(temporary)),path.resolve(os.tmpdir()));assert.ok(path.basename(temporary).startsWith('company-pages-test-'));fs.rmSync(temporary,{recursive:true,force:true});}
});

// A fixed case can be tried without a model, account, network or full plugin.
test('single skill setups pin one manual in each of the three project scopes',()=>{
  const revision='043aa337c60a5430b706b18354c220b654f39d6c';
  assert.deepEqual(app.trialIds,['token-accountant','agent-evaluation','ai-data-steward','cto-advisor']);
  assert.deepEqual(app.trialAgents,['claude-code','codex','gemini-cli']);
  for(const id of app.trialIds){
    const folder=path.join(root,'skills',id);
    assert.deepEqual(fs.readdirSync(folder),['SKILL.md']);
    assert.ok(fs.readFileSync(path.join(folder,'SKILL.md'),'utf8').split(/\r?\n/).includes('name: '+id));
    for(const host of app.trialAgents){
      const trial=app.skillTrial(id,host);
      assert.equal(trial.install,'gh skill install alebgl77/claude-inc '+id+' --pin '+revision+' --agent '+host+' --scope project');
      assert.equal(trial.source,'https://github.com/alebgl77/claude-inc/blob/'+revision+'/skills/'+id+'/SKILL.md');
      assert.equal(trial.path,(host==='claude-code'?'.claude':'.agents')+'/skills/'+id+'/SKILL.md');
      const prefix={'claude-code':'/'+id,codex:'$'+id,'gemini-cli':'Use the '+id+' skill.'};
      assert.ok(trial.prompt.startsWith(prefix[host]+' '));
      assert.ok(trial.template.startsWith(prefix[host]+' '));
      const h=harness({search:trial.link.split('#')[0],hash:'#one-skill'});
      assert.equal(h.get('trial-prompt').value,trial.prompt);
      assert.equal(h.get('trial-template').value,trial.template);
      assert.equal(h.get('trial-install').value,trial.install);
      assert.equal(h.get('trial-source').attributes.href,trial.source);
      assert.equal(h.get('trial-link').attributes.href,trial.link);
    }
  }
  for(const bad of ['__proto__','constructor','../another','a --force',[],null]){
    assert.throws(()=>app.skillTrial(bad,'codex'));
    assert.throws(()=>app.skillTrial('cto-advisor',bad));
    assert.throws(()=>app.checkTrial(bad,'{}'));
  }
  const h=harness({search:'?skill=__proto__&agent=codex%20--force'});
  assert.equal(h.get('trial-install').value,app.skillTrial('token-accountant','claude-code').install);
  const shared=harness({search:'?agent=codex&skill=cto-advisor&utm_source=private'});
  const setup=app.skillTrial('cto-advisor','codex');
  assert.equal(shared.get('trial-link').attributes.href,setup.link);
  assert.equal(shared.get('trial-install').value,setup.install);
});

test('single skill replies enforce all facts, types, field names and limits',()=>{
  const cases={
    'token-accountant':{used_pct:80,alert_70:true,alert_90:false,evidence:'EXACT',spent_usd:8},
    'agent-evaluation':{planned_runs:6,completed_runs:0,may_start:false,improvement_proven:false},
    'ai-data-steward':{crm_days:14,billing_days:7,trial_days:null,handoff_ready:false,ask_owner:true},
    'cto-advisor':{viable_options:0,queue_gap_usd:15,recommend_deploy:false}
  };
  for(const [id,expected] of Object.entries(cases)){
    const {sample,prompt}=app.skillTrial(id,'codex');
    assert.deepEqual(JSON.parse(sample),expected);
    assert.ok(app.checkTrial(id,JSON.stringify(expected,null,2)).ok);
    for(const key of Object.keys(expected)){
      assert.ok(prompt.includes(key));
      const wrong={...expected,[key]:typeof expected[key]==='string' ? 'ESTIMATED' : String(expected[key])};
      const missing={...expected};
      delete missing[key];
      for(const value of [wrong,missing]){
        const reply=app.checkTrial(id,JSON.stringify(value));
        assert.equal(reply.ok,false);
        assert.ok(reply.message.includes(key));
      }
    }
    const duplicate='{"'+Object.keys(expected)[0]+'":false,'+sample.slice(1);
    for(const raw of [null,'','null','[]',duplicate,'{}',sample+' '.repeat(4096),'{"extra":true,'+sample.slice(1),
                      '{"__proto__":{},'+sample.slice(1),'<script>private</script>','text '+sample]){
      const failure=app.checkTrial(id,raw);
      assert.equal(failure.ok,false);
      assert.doesNotMatch(failure.message,/private/);
    }
  }
});

test('single skill switching clears answers and ignores stale clipboard callbacks',async()=>{
  let finish;
  const {get}=harness({clipboard:{writeText:()=>new Promise(resolve=>{finish=resolve;})}});
  get('trial-sample').click();
  get('trial-check').click();
  assert.match(get('trial-result').textContent,/All fields match/);
  get('trial-answer').value='{"spent_usd":9}';
  get('trial-answer').listeners.input();
  assert.equal(get('trial-result').textContent,'');
  get('trial-check').click();
  assert.match(get('trial-result').textContent,/spent_usd/);
  const pending=get('trial-copy-prompt').click();
  get('trial-agent').value='codex';
  get('trial-agent').listeners.change();
  finish();
  await pending;
  for(const id of ['trial-result','trial-copy-status']) assert.equal(get(id).textContent,'');
  assert.equal(get('trial-answer').value,'');
  get('trial-sample').click();
  get('trial-skill').value='cto-advisor';
  get('trial-skill').listeners.change();
  assert.equal(get('trial-answer').value,'');
  assert.equal(get('trial-prompt').value,app.skillTrial('cto-advisor','codex').prompt);
  const manual=harness();
  await manual.get('trial-copy-install').click();
  assert.ok(manual.get('trial-install').selected);
  assert.match(manual.get('trial-install-status').textContent,/manually/);
});

test('single skill terminal example uses the web cases and fails on incorrect answers',()=>{
  const run=(args,input='')=>spawnSync(process.execPath,['examples/one-skill.cjs',...args],{cwd:root,input,encoding:'utf8',timeout:15000});
  const args=['agent-evaluation','gemini-cli'],trial=app.skillTrial(...args);
  const instructions=run(args);
  assert.equal(instructions.status,0,instructions.stderr);
  assert.ok(instructions.stdout.includes(trial.install));
  assert.ok(instructions.stdout.includes(trial.prompt));
  assert.ok(instructions.stdout.includes(trial.template));
  assert.equal(run([...args,'--sample']).stdout.trim(),trial.sample);
  assert.equal(run([...args,'--check'],trial.sample).status,0);
  assert.equal(run([...args,'--check'],trial.sample.replace('false','true')).status,1);
  assert.equal(run([...args,'--check'],' '.repeat(4200)).status,1);
  assert.equal(run(['bad','codex']).status,2);
  assert.match(run(['--self-test']).stdout,/12 samples matched, 12 altered answers rejected/);
});
