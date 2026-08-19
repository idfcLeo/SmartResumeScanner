const $ = s => document.querySelector(s);
const status = message => $('#upload-status').textContent = message;
let toastTimer;
function notify(message) { const toast=$('#toast'); toast.textContent=message; toast.classList.add('show'); clearTimeout(toastTimer); toastTimer=setTimeout(()=>toast.classList.remove('show'), 5000); }
async function request(url, options={}) {
  const response = await fetch(url, options);
  const raw = await response.text();
  let data;
  try { data = raw ? JSON.parse(raw) : {}; }
  catch { throw Error(`Server returned an invalid response (${response.status}). Restart the app and try again.`); }
  if (!response.ok) throw Error(data.error || `Request failed (${response.status}).`);
  return data;
}
function escape(s) { const d=document.createElement('div');d.textContent=s;return d.innerHTML; }
function tags(items, cls='') { return items.slice(0,8).map(x=>`<span class="tag ${cls}">${escape(x)}</span>`).join(''); }
async function refreshCount(){const d=await request('/api/candidates');$('#count').textContent=`${d.candidates.length} candidate${d.candidates.length===1?'':'s'}`;}
$('#upload-form').addEventListener('submit', async e => {e.preventDefault(); const file=$('#file').files[0];if(!file)return status('Choose a PDF or text resume first.');status('Parsing resume...');try{const f=new FormData();f.append('resume',file);const d=await request('/api/upload',{method:'POST',body:f});const message=`✓ ${d.candidate.name}'s resume was uploaded and parsed (${d.candidate.skills.length} skills found).`;status(message);notify(message);e.target.reset();refreshCount()}catch(err){status(err.message)}});
$('#text-form').addEventListener('submit',async e=>{e.preventDefault();status('Parsing resume...');try{const d=await request('/api/candidates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:$('#candidate-name').value,resume_text:$('#resume-text').value})});const message=`✓ ${d.candidate.name}'s resume was added (${d.candidate.skills.length} skills found).`;status(message);notify(message);e.target.reset();refreshCount()}catch(err){status(err.message)}});
$('#match-button').addEventListener('click',async()=>{const job=$('#job-description').value.trim();if(!job)return alert('Paste a job description first.');const button=$('#match-button');button.textContent='Ranking candidates...';try{const data=await request('/api/match',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_description:job})});$('#empty').style.display=data.matches.length?'none':'block';$('#matches').innerHTML=data.matches.map((m,i)=>`<article class="match"><div class="score">${m.score}</div><div><h3>${escape(m.candidate.name)}</h3><p class="meta">${m.candidate.experience_years||0} years experience · ${escape(m.candidate.education)}</p><p class="why">${escape(m.justification)}</p><div class="tags">${tags(m.matched_skills)}${tags(m.missing_skills,'missing')}</div></div><div class="decision">${m.score>=70?'Strong match':m.score>=45?'Potential fit':'Needs review'}</div></article>`).join('');}catch(err){alert(err.message)}finally{button.innerHTML='Rank candidates <span>→</span>'}});
refreshCount();
