(function(){
const $$=(s,r=document)=>[...r.querySelectorAll(s)];
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};

function cardInfo(card){
 const link=card.querySelector('a[href]');
 const ps=$$('p',card).filter(p=>!p.classList.contains('source-excerpt')&&!p.classList.contains('source-relevance-warning'));
 const url=link?link.href:'';
 let host='';try{host=new URL(url).hostname.replace(/^www\./,'')}catch{}
 const kind=/arxiv\.org/.test(host)?'arXiv':/3gpp\.org/.test(host)?'3GPP':/ieee/.test(host)?'IEEE':/acm\.org/.test(host)?'ACM':/springer|nature\.com|wiley|elsevier|sciencedirect/.test(host)?'Journals':(host?'Other':'No link');
 const yearEl=$$('small',card).find(s=>/^(19|20)\d{2}$/.test(s.textContent.trim()));
 return {card,num:(card.querySelector('.source-number')||{}).textContent||'',
  title:(card.querySelector('h4')||{}).textContent||'',authors:ps[0]?ps[0].textContent:'',
  year:yearEl?yearEl.textContent.trim():'',excerpt:(card.querySelector('.source-excerpt')||{}).textContent||'',url,kind};
}

function enhanceSources(panel){
 if(panel.dataset.enhanced)return;
 const grid=panel.querySelector('.source-grid');if(!grid)return;
 const cards=$$('.source-card',grid);if(cards.length<2){panel.dataset.enhanced='1';return}
 panel.dataset.enhanced='1';
 const infos=cards.map(cardInfo);infos.forEach((i,n)=>{i.order=n;i.card._info=i});
 const state={kinds:new Set(),sort:'relevance',group:'none',q:''};
 const bar=el('div',null,'source-toolbar');
 const search=el('input');search.type='search';search.placeholder='Filter sources';search.setAttribute('aria-label','Filter sources');
 const sort=el('select');sort.setAttribute('aria-label','Sort sources');
 [['relevance','Sort: relevance'],['newest','Sort: newest'],['title','Sort: title A-Z']].forEach(([v,t])=>{const o=el('option',t);o.value=v;sort.append(o)});
 const group=el('select');group.setAttribute('aria-label','Group sources');
 [['none','No grouping'],['kind','Group: publisher'],['year','Group: year']].forEach(([v,t])=>{const o=el('option',t);o.value=v;group.append(o)});
 const chips=el('div',null,'source-chips');
 const counts={};infos.forEach(i=>counts[i.kind]=(counts[i.kind]||0)+1);
 const status=el('small',null,'source-count');
 Object.keys(counts).forEach(k=>{const b=el('button',k+' '+counts[k],'source-chip');b.type='button';b.setAttribute('aria-pressed','false');
  b.onclick=()=>{state.kinds.has(k)?state.kinds.delete(k):state.kinds.add(k);b.setAttribute('aria-pressed',String(state.kinds.has(k)));render()};chips.append(b)});
 bar.append(search,sort,group);
 const anchor=panel.querySelector('.source-grid');anchor.before(bar,chips,status);
 function render(){
  const q=state.q.toLowerCase();
  let list=infos.filter(i=>(!state.kinds.size||state.kinds.has(i.kind))&&(!q||(i.title+' '+i.authors+' '+i.excerpt).toLowerCase().includes(q)));
  const cmp={relevance:(a,b)=>a.order-b.order,newest:(a,b)=>(+b.year||0)-(+a.year||0)||a.order-b.order,title:(a,b)=>a.title.localeCompare(b.title)}[state.sort];
  list.sort(cmp);
  grid.replaceChildren();
  infos.forEach(i=>i.card.hidden=true);
  let last=null;
  for(const i of list){
   if(state.group!=='none'){const g=state.group==='kind'?i.kind:(i.year||'Year unknown');if(g!==last){grid.append(el('h5',g,'source-group-head'));last=g}}
   i.card.hidden=false;grid.append(i.card);
  }
  if(!list.length)grid.append(el('p','No sources match this filter.','source-empty'));
  status.textContent='Showing '+list.length+' of '+infos.length;
 }
 search.oninput=()=>{state.q=search.value;render()};
 sort.onchange=()=>{state.sort=sort.value;render()};
 group.onchange=()=>{state.group=group.value;render()};
 render();
}

function addAskButtons(panel){
 $$('.source-card',panel).forEach(card=>{
  if(card.querySelector('.ask-paper'))return;
  const title=(card.querySelector('h4')||{}).textContent;if(!title)return;
  const b=el('button','Ask about this paper','ask-paper');b.type='button';
  b.onclick=()=>{const q=$('#question');q.value='Summarise the key contributions, method and results of "'+title.replace(/"/g,"'")+'" and how it relates to my last question.';q.focus();q.dispatchEvent(new Event('input',{bubbles:true}));q.scrollIntoView({block:'center'})};
  card.append(b);
 });
}

// Hover preview on citation chips
let pop=null,popTimer=null;
function hidePop(){clearTimeout(popTimer);if(pop){pop.remove();pop=null}}
function showPop(chip){
 const panel=chip.closest('.lane-panel');if(!panel)return;
 const n=(chip.textContent.match(/\d+/)||[])[0];
 const card=$$('.source-card',panel).find(c=>((c.querySelector('.source-number')||{}).textContent||'')==='['+n+']');
 if(!card)return;
 const i=card._info||cardInfo(card);
 hidePop();pop=el('div',null,'cite-pop');pop.setAttribute('role','tooltip');
 pop.append(el('b','['+n+'] '+i.title));
 const meta=[i.authors,i.year,i.kind].filter(Boolean).join(' · ');if(meta)pop.append(el('small',meta));
 if(i.excerpt)pop.append(el('p',i.excerpt.length>240?i.excerpt.slice(0,239)+'…':i.excerpt));
 pop.append(el('small','Click the number to jump to the source','cite-pop-hint'));
 document.body.append(pop);
 const r=chip.getBoundingClientRect(),w=pop.offsetWidth,h=pop.offsetHeight;
 let left=Math.min(Math.max(8,r.left+r.width/2-w/2),innerWidth-w-8);
 let top=r.top-h-8;if(top<8)top=r.bottom+8;
 pop.style.left=left+'px';pop.style.top=top+'px';
}
document.addEventListener('mouseover',e=>{const c=e.target.closest&&e.target.closest('.citation-chip');if(!c)return;clearTimeout(popTimer);popTimer=setTimeout(()=>showPop(c),150)});
document.addEventListener('mouseout',e=>{const c=e.target.closest&&e.target.closest('.citation-chip');if(c)hidePop()});
document.addEventListener('focusin',e=>{const c=e.target.closest&&e.target.closest('.citation-chip');if(c)showPop(c)});
document.addEventListener('focusout',hidePop);
document.addEventListener('keydown',e=>{if(e.key==='Escape')hidePop()});
addEventListener('scroll',hidePop,true);

// BibTeX
function bibKey(i,used){
 const first=(i.authors.split(/,| and /)[0]||'ref').replace(/[^A-Za-z]/g,'').toLowerCase()||'ref';
 let k=first+(i.year||'')+((i.title.split(/\s+/).find(w=>w.length>3)||'').replace(/[^A-Za-z]/g,'').toLowerCase());
 let base=k||'ref'+i.num,n=0,out=base;while(used.has(out)){n++;out=base+String.fromCharCode(96+n)}used.add(out);return out;
}
const esc=s=>String(s||'').replace(/[{}\\]/g,'').replace(/&/g,'\\&').replace(/%/g,'\\%').replace(/#/g,'\\#').replace(/_/g,'\\_');
function bibtex(infos){
 const used=new Set();
 return infos.map(i=>{
  const ax=(i.url.match(/arxiv\.org\/(?:abs|pdf)\/([\w.\-\/]+?)(?:\.pdf)?$/)||[])[1];
  const authors=i.authors.split(/,\s*(?![^()]*\))/).map(s=>s.trim()).filter(Boolean).join(' and ');
  const f=[['title','{'+esc(i.title)+'}']];
  if(authors)f.push(['author','{'+esc(authors)+'}']);
  if(i.year)f.push(['year','{'+i.year+'}']);
  if(ax){f.push(['eprint','{'+ax+'}']);f.push(['archivePrefix','{arXiv}'])}
  if(i.url)f.push(['url','{'+i.url+'}']);
  f.push(['note','{Retrieved via WirelessChat; verify against the original}']);
  return '@misc{'+bibKey(i,used)+',\n'+f.map(([k,v])=>'  '+k+' = '+v).join(',\n')+'\n}';
 }).join('\n\n')+'\n';
}
function download(name,text,type){const u=URL.createObjectURL(new Blob([text],{type}));const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),2000)}
window.__wcBibtex=bibtex;

function questionFor(answer){
 let p=answer.previousElementSibling;
 while(p&&!p.classList.contains('user'))p=p.previousElementSibling;
 return p?p.textContent.trim():'';
}

function enhanceActions(answer){
 const actions=answer.querySelector('.answer-actions');if(!actions||actions.dataset.enhanced)return;
 actions.dataset.enhanced='1';
 const visibleInfos=()=>{const panel=$$('.lane-panel',answer).find(p=>!p.hidden&&p.querySelector('.source-card'))||answer.querySelector('.lane-panel');
  if(!panel)return [];return $$('.source-card',panel).map(c=>c._info||cardInfo(c))};
 const bib=el('button','Export BibTeX');bib.type='button';
 bib.onclick=()=>{const infos=visibleInfos();if(!infos.length){bib.textContent='No sources to export';setTimeout(()=>bib.textContent='Export BibTeX',1600);return}download('wirelesschat-sources.bib',bibtex(infos),'application/x-bibtex');bib.textContent='✓ '+infos.length+' entries';setTimeout(()=>bib.textContent='Export BibTeX',1800)};
 const pdf=el('button','Export PDF');pdf.type='button';
 pdf.onclick=()=>{const b=$('#pdf-chat');if(b&&!b.disabled)b.click();else{pdf.textContent='Save the chat first';setTimeout(()=>pdf.textContent='Export PDF',1800)}};
 const regen=el('span',null,'regen-group');regen.append(el('small','Regenerate'));
 [['quick','Quick'],['deep','Deep']].forEach(([depth,label])=>{
  const b=el('button',label,'regen-btn');b.type='button';b.title='Run this question again with a '+label.toLowerCase()+' answer style';
  b.onclick=()=>{
   const q=questionFor(answer);if(!q){return}
   if(typeof asking!=='undefined'&&asking){b.textContent='Busy…';setTimeout(()=>b.textContent=label,1500);return}
   const o=queueOptions();o.attachment=null;o.regenerate_depth=depth;o.similarDone=true;
   ask(q,true,true,o);
  };regen.append(b)});
 actions.append(bib,pdf,regen);
}

function scan(){
 $$('#thread .research-answer').forEach(a=>{
  $$('.lane-panel',a).forEach(p=>{const sp=p.querySelector('.source-panel');if(sp){enhanceSources(sp);addAskButtons(sp)}});
  enhanceActions(a);
 });
}
let t=null;
new MutationObserver(()=>{clearTimeout(t);t=setTimeout(scan,60)}).observe(document.getElementById('thread'),{childList:true,subtree:true});
scan();
})();

// Chats (sessions) and conversations (topics) have independent lives.
(function(){
const $=s=>document.querySelector(s);
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
window.wcView='chats';

// current conversation pill + New conversation button above the composer
const surface=document.querySelector('.composer-surface');
const bar=el('div',null,'topic-bar');
const pill=el('span',null,'topic-pill');
const nb=el('button','New conversation','topic-new');nb.type='button';
nb.title='Start a new topic. The next question will not use earlier answers as context.';
bar.append(pill,nb);
if(surface)surface.before(bar);
window.wcPill=function(){
 if(wcNewTopic||!wcTopic){pill.textContent=wcNewTopic?'New conversation: ask your first question':'Conversation: starts with your next question';return}
 pill.textContent='Conversation: '+(wcTopicTitle||'current topic');
};
nb.onclick=()=>{
 if(typeof asking!=='undefined'&&asking)return;
 wcTopic=null;wcNewTopic=true;wcTopicTitle='';
 const thread=$('#thread');
 if(thread&&thread.querySelector('.message')){const d=document.createElement('div');d.className='topic-divider';d.append(el('span','New conversation'));thread.append(d);d.scrollIntoView({block:'end'})}
 window.wcPill();$('#question').focus();
};
window.wcPill();

// Sidebar tabs
const tabC=$('#tab-chats'),tabT=$('#tab-topics');
function setView(v){
 window.wcView=v;
 tabC.setAttribute('aria-selected',String(v==='chats'));tabT.setAttribute('aria-selected',String(v==='topics'));
 $('#history-search').placeholder=v==='chats'?'Search chats':'Search conversations';
 archive();
}
if(tabC&&tabT){tabC.onclick=()=>setView('chats');tabT.onclick=()=>setView('topics')}

function ago(ts){const s=Math.max(0,Date.now()/1000-ts);if(s<3600)return Math.max(1,Math.round(s/60))+' min ago';if(s<86400)return Math.round(s/3600)+' h ago';return Math.round(s/86400)+' d ago'}

async function resume(row){
 if(typeof asking!=='undefined'&&asking)return;
 const turns=await api('topic-turns?topic='+encodeURIComponent(row.id));
 document.body.classList.remove('history-open');
 const thread=$('#thread');thread.replaceChildren();
 thread.append(topicDivider(row.title));
 for(const t of turns){message(t.question,'user');renderResult(t.result,null)}
 wcTopic=row.id;wcNewTopic=false;wcTopicTitle=row.title;
 $('#mode').textContent=chat?'Saved chat · resumed conversation':'Resumed conversation';
 window.wcPill();
}

window.wcTopicsList=async function(){
 const box=$('#archive');
 const status=el('p','Loading conversations...','archive-status');box.replaceChildren(status);
 let rows;try{rows=await api('topics')}catch(e){status.textContent='Could not load conversations. '+e.message;return}
 const q=$('#history-search').value.toLowerCase();
 rows=rows.filter(r=>(r.title+' '+r.summary).toLowerCase().includes(q));
 box.replaceChildren();
 if(!rows.length){box.append(el('p',q?'No conversations match this search.':'No conversations yet. Each topic you research becomes one.','archive-status'));return}
 for(const r of rows){
  const wrap=el('div',null,'archive-row topic-row');
  if(wcTopic===r.id)wrap.classList.add('active');
  const b=el('button',r.title,'chat-title');b.type='button';b.onclick=()=>resume(r);
  const ren=el('button','','topic-rename');ren.type='button';ren.setAttribute('aria-label','Rename conversation');ren.append(icon('rename'));
  ren.onclick=()=>{b.hidden=true;const inp=document.createElement('input');inp.className='rename-input';inp.value=r.title;inp.maxLength=140;wrap.prepend(inp);inp.focus();inp.select();let done=false;
   const fin=async save=>{if(done)return;done=true;const t=inp.value.trim();if(save&&t&&t!==r.title){try{await api('rename-topic',{topic:r.id,title:t});if(wcTopic===r.id){wcTopicTitle=t;window.wcPill()}}catch(e){}}window.wcTopicsList()};
   inp.onkeydown=e=>{if(e.key==='Enter')fin(true);if(e.key==='Escape')fin(false)};inp.onblur=()=>fin(true)};
  wrap.append(el('span',''),b,ren);
  const sub=el('small',r.turns+' question'+(r.turns===1?'':'s')+' · '+r.chats+' chat'+(r.chats===1?'':'s')+' · '+ago(r.updated)+(r.summary?' · '+r.summary:''),'chat-sub');
  wrap.append(sub);box.append(wrap);
 }
};
})();
