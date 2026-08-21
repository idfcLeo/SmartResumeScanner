const $ = s => document.querySelector(s);
const status = message => $('#upload-status').textContent = message;
let toastTimer;
let currentMatches = [];

function notify(message) { 
  const toast = $('#toast'); 
  toast.textContent = message; 
  toast.classList.add('show'); 
  clearTimeout(toastTimer); 
  toastTimer = setTimeout(() => toast.classList.remove('show'), 5000); 
}

async function request(url, options = {}) {
  const response = await fetch(url, options);
  const raw = await response.text();
  let data;
  try { data = raw ? JSON.parse(raw) : {}; }
  catch { throw Error(`Server returned an invalid response (${response.status}). Restart the app and try again.`); }
  if (!response.ok) throw Error(data.error || `Request failed (${response.status}).`);
  return data;
}

function escape(s) { 
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML; 
}

function tags(items, cls = '') { 
  return items.slice(0, 10).map(x => `<span class="tag ${cls}">${escape(x)}</span>`).join(''); 
}

async function refreshCount() {
  try {
    const d = await request('/api/candidates');
    const countEl = $('#count');
    if (countEl) {
      countEl.textContent = `${d.candidates.length} candidate${d.candidates.length === 1 ? '' : 's'}`;
    }
  } catch (err) {
    console.error('Failed to refresh candidate count:', err);
  }
}

async function checkAiStatus() {
  const badge = $('#ai-status-badge');
  if (!badge) return;
  try {
    const data = await request('/api/status');
    if (data.ai_enabled) {
      badge.textContent = `⚡ ${data.ai_model || 'Gemini 3.6 Flash'} Active`;
      badge.classList.add('active');
    } else {
      badge.textContent = `⚙️ Local Engine`;
      badge.classList.remove('active');
    }
  } catch {
    badge.textContent = `⚙️ Local Engine`;
  }
}

function openResumeModal(index) {
  const m = currentMatches[index];
  if (!m || !m.candidate) return;
  
  const candidate = m.candidate;
  $('#resume-title').textContent = candidate.name || 'Unnamed Candidate';
  
  // Render Candidate Meta Badges
  const decisionClass = (m.decision || '').toLowerCase().replace(/\s+/g, '-');
  const aiTag = m.ai_powered ? `<span class="meta-pill ai-pill">⚡ Powered by ${escape(m.model_name || 'Gemini 3.6 Flash')}</span>` : '';
  
  $('#modal-meta').innerHTML = `
    <span class="decision-pill ${decisionClass}">${escape(m.decision || 'Needs Review')}</span>
    <span class="meta-pill score-pill">Score: <strong>${m.score}/100</strong></span>
    ${aiTag}
    <span class="meta-pill">📁 ${escape(candidate.source_filename || 'Direct Text')}</span>
    ${candidate.email ? `<span class="meta-pill">✉ ${escape(candidate.email)}</span>` : ''}
    ${candidate.phone ? `<span class="meta-pill">📞 ${escape(candidate.phone)}</span>` : ''}
    <span class="meta-pill">💼 ${candidate.experience_years || 0} yrs exp</span>
    <span class="meta-pill">🎓 ${escape(candidate.education || 'Not detected')}</span>
  `;
  
  // Render Summary & Breakdown
  const strengthsHtml = m.strengths && m.strengths.length 
    ? `<div class="modal-list-section">
        <strong>Key Strengths:</strong>
        <ul class="strengths-ul">${m.strengths.map(s => `<li>✓ ${escape(s)}</li>`).join('')}</ul>
       </div>` : '';
       
  const gapsHtml = m.gaps && m.gaps.length 
    ? `<div class="modal-list-section">
        <strong>Identified Gaps / Review Items:</strong>
        <ul class="gaps-ul">${m.gaps.map(g => `<li>⚠ ${escape(g)}</li>`).join('')}</ul>
       </div>` : '';

  $('#modal-summary').innerHTML = `
    <div class="summary-card">
      <div class="modal-recommendation">
        <span class="rec-icon">💡</span>
        <span>${escape(m.recommendation || m.justification)}</span>
      </div>
      <p class="summary-text"><strong>Executive Evaluation Summary:</strong> ${escape(m.justification)}</p>
      <div class="subscores-row">
        <div class="subscore-box"><span class="lbl">Skill Match</span><span class="val">${m.skill_score}/70</span></div>
        <div class="subscore-box"><span class="lbl">Experience</span><span class="val">${m.experience_score}/20</span></div>
        <div class="subscore-box"><span class="lbl">Education</span><span class="val">${m.education_score}/10</span></div>
      </div>
      <div class="modal-grid-details">
        ${strengthsHtml}
        ${gapsHtml}
      </div>
    </div>
  `;
  
  $('#resume-content').textContent = candidate.resume_text || 'No resume text available.';
  
  const modal = $('#resume-modal');
  modal.removeAttribute('hidden');
  document.body.style.overflow = 'hidden';
}

function closeResumeModal() {
  const modal = $('#resume-modal');
  modal.setAttribute('hidden', 'true');
  document.body.style.overflow = '';
}

// Modal Event Listeners
$('#close-modal').addEventListener('click', closeResumeModal);
$('#resume-modal').addEventListener('click', e => {
  if (e.target === $('#resume-modal')) closeResumeModal();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !$('#resume-modal').hasAttribute('hidden')) {
    closeResumeModal();
  }
});

$('#upload-form').addEventListener('submit', async e => {
  e.preventDefault(); 
  const file = $('#file').files[0];
  if (!file) return status('Choose a PDF or text resume first.');
  status('Parsing resume...');
  try {
    const f = new FormData();
    f.append('resume', file);
    const d = await request('/api/upload', { method: 'POST', body: f });
    const message = `✓ ${d.candidate.name}'s resume was uploaded and parsed (${d.candidate.skills.length} skills found).`;
    status(message);
    notify(message);
    e.target.reset();
    refreshCount();
  } catch(err) {
    status(err.message);
  }
});

$('#text-form').addEventListener('submit', async e => {
  e.preventDefault();
  status('Parsing resume...');
  try {
    const d = await request('/api/candidates', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: $('#candidate-name').value, resume_text: $('#resume-text').value })
    });
    const message = `✓ ${d.candidate.name}'s resume was added (${d.candidate.skills.length} skills found).`;
    status(message);
    notify(message);
    e.target.reset();
    refreshCount();
  } catch(err) {
    status(err.message);
  }
});

$('#match-button').addEventListener('click', async () => {
  const job = $('#job-description').value.trim();
  if (!job) return alert('Paste a job description first.');
  const button = $('#match-button');
  button.textContent = 'Ranking candidates with Gemini AI...';
  try {
    const data = await request('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ job_description: job })
    });
    
    currentMatches = data.matches || [];
    $('#empty').style.display = currentMatches.length ? 'none' : 'block';
    
    $('#matches').innerHTML = currentMatches.map((m, i) => {
      const decisionText = m.decision || (m.score >= 70 ? 'Strong match' : m.score >= 45 ? 'Potential fit' : 'Needs review');
      const decisionClass = decisionText.toLowerCase().replace(/\s+/g, '-');
      const scoreClass = m.score >= 70 ? 'score-high' : m.score >= 45 ? 'score-mid' : 'score-low';
      const aiBadge = m.ai_powered ? `<span class="ai-badge-sm">⚡ Gemini AI</span>` : '';
      
      const strengthsTags = m.strengths ? m.strengths.slice(0, 2).map(s => `<span class="tag-strength">✓ ${escape(s)}</span>`).join('') : '';
      const gapsTags = m.gaps ? m.gaps.slice(0, 2).map(g => `<span class="tag-gap">⚠ ${escape(g)}</span>`).join('') : '';

      return `
        <article class="match-card">
          <div class="score-circle ${scoreClass}">${m.score}</div>
          <div class="match-info">
            <div class="candidate-header">
              <h3>${escape(m.candidate.name)}</h3>
              ${aiBadge}
              <span class="file-tag">${escape(m.candidate.source_filename || 'Pasted Text')}</span>
            </div>
            <p class="meta">${m.candidate.experience_years || 0} years experience · ${escape(m.candidate.education || 'Education not specified')}</p>
            <p class="justification-text">${escape(m.justification)}</p>
            
            <div class="subscore-pills">
              <span>Skills: <strong>${m.skill_score}/70</strong></span>
              <span>Exp: <strong>${m.experience_score}/20</strong></span>
              <span>Edu: <strong>${m.education_score}/10</strong></span>
            </div>

            <div class="highlights-row">
              ${strengthsTags}
              ${gapsTags}
            </div>

            <div class="tags-container">
              ${tags(m.matched_skills)}
              ${tags(m.missing_skills, 'missing')}
            </div>
          </div>
          <div class="action-column">
            <button class="decision-btn ${decisionClass}" onclick="openResumeModal(${i})" title="Click to view candidate resume and detailed feedback">
              <span>${escape(decisionText.toUpperCase())}</span>
              <span class="btn-subtext">Click to view resume 📄</span>
            </button>
          </div>
        </article>
      `;
    }).join('');
    
  } catch(err) {
    alert(err.message);
  } finally {
    button.innerHTML = 'Rank candidates <span>→</span>';
  }
});

const clearBtn = $('#clear-db-btn');
if (clearBtn) {
  clearBtn.addEventListener('click', async () => {
    try {
      const d = await request('/api/candidates');
      if (!d.candidates || d.candidates.length === 0) {
        return notify('Database is already empty.');
      }
      if (!confirm(`Are you sure you want to delete all ${d.candidates.length} candidate(s) from the database? This action cannot be undone.`)) {
        return;
      }
      await request('/api/candidates/clear', { method: 'POST' });
      currentMatches = [];
      $('#matches').innerHTML = '';
      $('#empty').style.display = 'block';
      refreshCount();
      notify('✓ All candidate records deleted from database.');
    } catch (err) {
      alert(err.message);
    }
  });
}

refreshCount();
checkAiStatus();


