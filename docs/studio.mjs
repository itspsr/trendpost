import {stories,draft} from './model.mjs';
const el = id => document.getElementById(id);
let selected = 0;
const canvas = el('card'), ctx = canvas.getContext('2d');
function refreshIntent(){
  el('intent').href = 'https://x.com/intent/post?' + new URLSearchParams({text:el('post').value});
}
function refresh(){
  const story = stories[selected];
  document.querySelectorAll('.story').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===selected)));
  el('post').value = draft(story,el('voice').value);
  el('source').href = story.url;
  el('status').textContent = 'Attach the downloaded card and paste its description in X.';
  refreshIntent();
  const grad = ctx.createLinearGradient(0,0,1200,675);
  grad.addColorStop(0,'#103b36');grad.addColorStop(1,'#111e2b');
  ctx.fillStyle=grad;ctx.fillRect(0,0,1200,675);ctx.strokeStyle='#285450';ctx.lineWidth=2;
  for(let r=100;r<1300;r+=70){ctx.beginPath();ctx.arc(1230,740,r,0,Math.PI*2);ctx.stroke();}
  ctx.fillStyle='#83efcb';ctx.font='bold 30px monospace';ctx.fillText('TrendPost  /  '+story.topic,64,102);
  ctx.fillStyle='white';ctx.font='bold 76px system-ui';let line='',y=300;
  for(const word of story.title.split(' ')){const next=(line+' '+word).trim();if(line && ctx.measureText(next).width>1050){ctx.fillText(line,64,y);line=word;y+=90;}else line=next;}ctx.fillText(line,64,y);
  ctx.font='30px system-ui';ctx.fillStyle='#bce2d9';ctx.fillText(story.source,64,599);
  el('alt').value='Dark green TrendPost card with curved lines. Headline: “'+story.title+'”. Source: '+story.source+'.';
  canvas.setAttribute('aria-label',el('alt').value);
}
stories.forEach((story,i)=>{const b=document.createElement('button');b.className='story';
  const tag=document.createElement('small'),title=document.createElement('strong');tag.textContent=story.topic+' / '+story.source;title.textContent=story.title;b.append(tag,title);b.onclick=()=>{selected=i;refresh()};el('stories').append(b);});
el('voice').onchange=refresh;el('post').oninput=refreshIntent;
for(const [button,field] of [['copy','post'],['copyalt','alt']])el(button).onclick=async()=>{try{await navigator.clipboard.writeText(el(field).value);el('status').textContent='Copied to clipboard.';}catch{el(field).focus();el(field).select();el('status').textContent='Text selected. Use your device’s copy command.';}};
el('download').onclick=()=>{const a=document.createElement('a');a.download='trendpost-'+stories[selected].topic.toLowerCase()+'.png';a.href=canvas.toDataURL('image/png');a.click();};
refresh();
