/**
 * Resume Screening Agent - Frontend JavaScript
 * Handles API calls, dynamic rendering, filtering, sorting, modals, file uploads, and resume management.
 */

// Global State
let candidatesData = [];
let jdData = null;
let currentView = 'table'; // 'table' | 'cards'
let selectedCandidate = null;

// DOM Elements
const candidatesTableBody = document.getElementById('candidatesTableBody');
const candidatesCardsGrid = document.getElementById('candidatesCardsGrid');
const tableContainer = document.getElementById('tableContainer');
const analyticsContainer = document.getElementById('analyticsContainer');
const panelCardTitle = document.getElementById('panelCardTitle');
const searchInput = document.getElementById('searchInput');
const scoreFilter = document.getElementById('scoreFilter');
const sortSelect = document.getElementById('sortSelect');
const totalCandidatesBadge = document.getElementById('totalCandidatesBadge');
const reScreenBtn = document.getElementById('reScreenBtn');
const editJdBtn = document.getElementById('editJdBtn');

// KPI Elements
const kpiTotal = document.getElementById('kpiTotal');
const kpiAvgScore = document.getElementById('kpiAvgScore');
const kpiStrong = document.getElementById('kpiStrong');
const kpiTopGap = document.getElementById('kpiTopGap');

// Analytics Chart Containers
const skillsFrequencyChart = document.getElementById('skillsFrequencyChart');
const scoreHistogramChart = document.getElementById('scoreHistogramChart');
const experienceDistributionChart = document.getElementById('experienceDistributionChart');

// Add Resumes Elements
const openAddResumeModalBtn = document.getElementById('openAddResumeModalBtn');
const manageResumesBtn = document.getElementById('manageResumesBtn');
const pasteResumeQuickBtn = document.getElementById('pasteResumeQuickBtn');
const addResumeModal = document.getElementById('addResumeModal');
const sidebarDropzone = document.getElementById('sidebarDropzone');
const sidebarFileInput = document.getElementById('sidebarFileInput');
const modalDropzone = document.getElementById('modalDropzone');
const modalFileInput = document.getElementById('modalFileInput');
const pasteCandName = document.getElementById('pasteCandName');
const pasteCandContent = document.getElementById('pasteCandContent');
const submitPasteResumeBtn = document.getElementById('submitPasteResumeBtn');
const resumesFileListContainer = document.getElementById('resumesFileListContainer');
const clearAllResumesBtn = document.getElementById('clearAllResumesBtn');
const restoreSamplesBtn = document.getElementById('restoreSamplesBtn');
const uploadStatusMessage = document.getElementById('uploadStatusMessage');

// Candidate & JD Modals
const candidateModal = document.getElementById('candidateModal');
const candidateModalTitle = document.getElementById('candidateModalTitle');
const candidateModalBody = document.getElementById('candidateModalBody');
const jdModal = document.getElementById('jdModal');
const jdEditorText = document.getElementById('jdEditorText');
const saveJdBtn = document.getElementById('saveJdBtn');

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
    fetchJobDescription();
    fetchResults();
    fetchDatabaseStats();
    fetchAnalytics();
    setupEventListeners();
});

async function fetchDatabaseStats() {
    try {
        const res = await fetch('/api/database/records');
        const data = await res.json();
        const badge = document.getElementById('dbStatusBadge');
        if (badge && data.status === 'success') {
            badge.innerText = `💾 SQLite: ${data.total_resumes} Resumes Stored`;
        }
    } catch (e) {
        // silent fallback
    }
}

function setupEventListeners() {
    // Search & Filter listeners
    if (searchInput) searchInput.addEventListener('input', renderCandidates);
    if (scoreFilter) scoreFilter.addEventListener('change', renderCandidates);
    if (sortSelect) sortSelect.addEventListener('change', renderCandidates);

    // View toggles
    document.querySelectorAll('.view-toggle-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.view-toggle-btn').forEach(b => b.classList.remove('active'));
            const target = e.currentTarget;
            target.classList.add('active');
            currentView = target.dataset.view;
            renderCandidates();
        });
    });

    // Re-screen button
    if (reScreenBtn) {
        reScreenBtn.addEventListener('click', runScreening);
    }

    // JD Edit button & Save
    if (editJdBtn) {
        editJdBtn.addEventListener('click', openJdModal);
    }
    if (saveJdBtn) {
        saveJdBtn.addEventListener('click', saveJobDescription);
    }

    // Open Add Resumes Modal
    if (openAddResumeModalBtn) {
        openAddResumeModalBtn.addEventListener('click', () => openAddResumeModal('tab-upload'));
    }
    if (manageResumesBtn) {
        manageResumesBtn.addEventListener('click', () => openAddResumeModal('tab-manage'));
    }
    if (pasteResumeQuickBtn) {
        pasteResumeQuickBtn.addEventListener('click', () => openAddResumeModal('tab-paste'));
    }

    // Modal Tabs Navigation
    document.querySelectorAll('.tab-btn[data-modal-tab]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const targetTab = e.currentTarget.dataset.modalTab;
            switchModalTab(targetTab);
        });
    });

    // Sidebar Dropzone & Upload
    setupDropzone(sidebarDropzone, sidebarFileInput);
    // Modal Dropzone & Upload
    setupDropzone(modalDropzone, modalFileInput);

    // Paste Resume Submit
    if (submitPasteResumeBtn) {
        submitPasteResumeBtn.addEventListener('click', submitPastedResume);
    }

    // Clear and Restore Sample Buttons
    if (clearAllResumesBtn) {
        clearAllResumesBtn.addEventListener('click', handleClearAllResumes);
    }
    if (restoreSamplesBtn) {
        restoreSamplesBtn.addEventListener('click', handleRestoreSamples);
    }

    // Modal Close Triggers
    document.querySelectorAll('.close-modal-trigger').forEach(btn => {
        btn.addEventListener('click', () => {
            if (candidateModal) candidateModal.classList.remove('open');
            if (jdModal) jdModal.classList.remove('open');
            if (addResumeModal) addResumeModal.classList.remove('open');
        });
    });

    // Close modal on backdrop click
    [candidateModal, jdModal, addResumeModal].forEach(modal => {
        if (modal) {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    modal.classList.remove('open');
                }
            });
        }
    });
}

function setupDropzone(zone, input) {
    if (!zone || !input) return;

    zone.addEventListener('click', () => input.click());
    input.addEventListener('change', () => {
        if (input.files.length > 0) {
            uploadFiles(input.files);
            input.value = '';
        }
    });

    zone.addEventListener('dragover', (e) => {
        e.preventDefault();
        zone.classList.add('dragover');
    });

    zone.addEventListener('dragleave', () => {
        zone.classList.remove('dragover');
    });

    zone.addEventListener('drop', (e) => {
        e.preventDefault();
        zone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            uploadFiles(e.dataTransfer.files);
        }
    });
}

function switchModalTab(tabId) {
    document.querySelectorAll('.tab-btn[data-modal-tab]').forEach(b => {
        b.classList.toggle('active', b.dataset.modalTab === tabId);
    });
    document.querySelectorAll('.modal-tab-content').forEach(content => {
        content.style.display = content.id === tabId ? 'block' : 'none';
    });

    if (tabId === 'tab-manage') {
        fetchResumesList();
    }
}

function openAddResumeModal(tabId = 'tab-upload') {
    if (!addResumeModal) return;
    switchModalTab(tabId);
    addResumeModal.classList.add('open');
}

// Upload Multiple Files
async function uploadFiles(files) {
    if (!files || files.length === 0) return;

    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    showUploadStatus(`Uploading & analyzing ${files.length} file(s)...`, 'info');

    try {
        const res = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            renderCandidates();
            fetchDatabaseStats();
            fetchAnalytics();
            showUploadStatus(`✓ Successfully added ${files.length} resume(s)! Stored in SQLite database.`, 'success');
            setTimeout(() => {
                if (addResumeModal) addResumeModal.classList.remove('open');
            }, 1200);
        } else {
            showUploadStatus('Upload failed: ' + data.message, 'error');
        }
    } catch (err) {
        showUploadStatus('Network error while uploading resumes.', 'error');
    }
}

function showUploadStatus(msg, type) {
    if (!uploadStatusMessage) return;
    uploadStatusMessage.style.display = 'block';
    uploadStatusMessage.innerText = msg;
    if (type === 'success') {
        uploadStatusMessage.style.color = '#059669';
    } else if (type === 'error') {
        uploadStatusMessage.style.color = '#dc2626';
    } else {
        uploadStatusMessage.style.color = '#2563eb';
    }
}

// Paste Resume Form Submission
async function submitPastedResume() {
    const content = pasteCandContent ? pasteCandContent.value.trim() : '';
    const name = pasteCandName ? pasteCandName.value.trim() : '';

    if (!content) {
        alert('Please enter or paste the resume text content.');
        return;
    }

    submitPasteResumeBtn.disabled = true;
    submitPasteResumeBtn.innerHTML = `<span class="spinner"></span> Scoring Candidate...`;

    try {
        const res = await fetch('/api/resume/text', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: name, content: content })
        });
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            renderCandidates();
            fetchDatabaseStats();
            fetchAnalytics();
            pasteCandContent.value = '';
            pasteCandName.value = '';
            if (addResumeModal) addResumeModal.classList.remove('open');
            alert(data.message + " (Saved to Database)");
        } else {
            alert('Failed to add candidate: ' + data.message);
        }
    } catch (err) {
        alert('Network error while adding candidate resume.');
    } finally {
        submitPasteResumeBtn.disabled = false;
        submitPasteResumeBtn.innerHTML = `<span>➕</span> Add & Score Candidate`;
    }
}

// Resumes Management (List, Delete, Clear, Restore)
async function fetchResumesList() {
    if (!resumesFileListContainer) return;
    resumesFileListContainer.innerHTML = `<div style="padding: 1rem; color: var(--text-muted); font-size: 0.85rem;">Loading resume files...</div>`;

    try {
        const res = await fetch('/api/resumes');
        const data = await res.json();
        if (data.status === 'success') {
            const files = data.files || [];
            if (files.length === 0) {
                resumesFileListContainer.innerHTML = `
                    <div style="padding: 1.5rem; text-align: center; color: var(--text-muted); font-size: 0.85rem;">
                        No resume files found. Upload files or paste resume text to begin.
                    </div>
                `;
                return;
            }

            let html = `
                <table style="width: 100%; border-collapse: collapse; font-size: 0.8rem;">
                    <thead>
                        <tr style="background: var(--bg-surface-subtle); border-bottom: 1px solid var(--border-subtle);">
                            <th style="padding: 0.5rem 0.75rem; text-align: left;">Filename</th>
                            <th style="padding: 0.5rem 0.75rem; text-align: center;">Format</th>
                            <th style="padding: 0.5rem 0.75rem; text-align: right;">Size</th>
                            <th style="padding: 0.5rem 0.75rem; text-align: center;">Action</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

            files.forEach(f => {
                html += `
                    <tr style="border-bottom: 1px solid var(--border-subtle);">
                        <td style="padding: 0.5rem 0.75rem; font-weight: 500;">${f.filename}</td>
                        <td style="padding: 0.5rem 0.75rem; text-align: center;">
                            <span class="tag tag-neutral">${f.format}</span>
                        </td>
                        <td style="padding: 0.5rem 0.75rem; text-align: right; color: var(--text-muted);">${f.size_kb} KB</td>
                        <td style="padding: 0.5rem 0.75rem; text-align: center;">
                            <button onclick="deleteResumeFile('${f.filename}')" class="btn btn-secondary btn-sm" style="color: #dc2626; border-color: #fecaca; padding: 0.2rem 0.5rem; font-size: 0.7rem;">
                                Delete
                            </button>
                        </td>
                    </tr>
                `;
            });

            html += `</tbody></table>`;
            resumesFileListContainer.innerHTML = html;
        }
    } catch (err) {
        resumesFileListContainer.innerHTML = `<div style="padding: 1rem; color: #dc2626; font-size: 0.85rem;">Failed to load resume files list.</div>`;
    }
}

async function deleteResumeFile(filename) {
    if (!confirm(`Are you sure you want to delete '${filename}'?`)) return;

    try {
        const res = await fetch(`/api/resume/${encodeURIComponent(filename)}`, {
            method: 'DELETE'
        });
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            renderCandidates();
            fetchDatabaseStats();
            fetchAnalytics();
            fetchResumesList();
        } else {
            alert('Error deleting file: ' + data.message);
        }
    } catch (err) {
        alert('Network error while deleting resume.');
    }
}

async function handleClearAllResumes() {
    if (!confirm('Are you sure you want to delete ALL resumes from folder and database? This will give you a clean slate to add your own candidate resumes.')) {
        return;
    }

    try {
        const res = await fetch('/api/resumes/clear', { method: 'POST' });
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            renderCandidates();
            fetchDatabaseStats();
            fetchAnalytics();
            fetchResumesList();
            alert(data.message);
        }
    } catch (err) {
        alert('Network error clearing resumes.');
    }
}

async function handleRestoreSamples() {
    if (!confirm('Restore the default 12 sample candidate resumes into folder and database?')) return;

    try {
        const res = await fetch('/api/resumes/restore', { method: 'POST' });
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            renderCandidates();
            fetchDatabaseStats();
            fetchAnalytics();
            fetchResumesList();
            alert(data.message);
        }
    } catch (err) {
        alert('Network error restoring sample resumes.');
    }
}

// API Calls
async function fetchJobDescription() {
    try {
        const res = await fetch('/api/jd');
        const data = await res.json();
        if (data.status === 'success') {
            jdData = data.data;
            renderJdSidebar(jdData);
        }
    } catch (err) {
        console.error('Failed to load Job Description:', err);
    }
}

async function fetchResults() {
    try {
        const res = await fetch('/api/results');
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            renderCandidates();
        }
    } catch (err) {
        console.error('Failed to fetch candidate results:', err);
    }
}

async function runScreening() {
    if (!reScreenBtn) return;
    const originalText = reScreenBtn.innerHTML;
    reScreenBtn.disabled = true;
    reScreenBtn.innerHTML = `<span class="spinner"></span> Screening...`;

    try {
        const res = await fetch('/api/screen', { method: 'POST' });
        const data = await res.json();
        if (data.status === 'success') {
            candidatesData = data.candidates;
            if (data.jd) {
                jdData = data.jd;
                renderJdSidebar(jdData);
            }
            renderCandidates();
            fetchDatabaseStats();
            fetchAnalytics();
        } else {
            alert('Screening error: ' + (data.message || 'Unknown error'));
        }
    } catch (err) {
        alert('Network error while running screening agent.');
    } finally {
        reScreenBtn.disabled = false;
        reScreenBtn.innerHTML = originalText;
    }
}

function renderJdSidebar(jd) {
    if (!jd) return;
    document.getElementById('jdMinExp').innerText = `${jd.min_experience_years} years`;
    document.getElementById('jdEdu').innerText = jd.required_education || 'Bachelor\'s';
    
    const skillsContainer = document.getElementById('jdRequiredSkillsList');
    skillsContainer.innerHTML = '';
    (jd.required_skills || []).forEach(skill => {
        const tag = document.createElement('span');
        tag.className = 'tag tag-required';
        tag.innerText = skill;
        skillsContainer.appendChild(tag);
    });
}

function openJdModal() {
    if (!jdData) return;
    jdEditorText.value = jdData.text;
    jdModal.classList.add('open');
}

async function saveJobDescription() {
    const updatedText = jdEditorText.value.trim();
    if (!updatedText) {
        alert('Job Description cannot be empty.');
        return;
    }

    saveJdBtn.disabled = true;
    saveJdBtn.innerText = 'Saving & Re-ranking...';

    try {
        const res = await fetch('/api/jd', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: updatedText })
        });
        const data = await res.json();
        if (data.status === 'success') {
            jdData = data.jd;
            candidatesData = data.candidates;
            renderJdSidebar(jdData);
            renderCandidates();
            jdModal.classList.remove('open');
        } else {
            alert('Failed to save Job Description: ' + data.message);
        }
    } catch (err) {
        alert('Error updating Job Description.');
    } finally {
        saveJdBtn.disabled = false;
        saveJdBtn.innerText = 'Save & Re-rank';
    }
}

// Rendering Candidates
function getFilteredAndSortedCandidates() {
    const query = (searchInput ? searchInput.value : '').toLowerCase().trim();
    const scoreFilterVal = scoreFilter ? scoreFilter.value : 'all';
    const sortBy = sortSelect ? sortSelect.value : 'rank_asc';

    let list = candidatesData.filter(c => {
        const matchName = c.candidate_name.toLowerCase().includes(query);
        const matchSkills = (c.matched_skills || []).some(s => s.toLowerCase().includes(query));
        const matchFile = (c.filename || '').toLowerCase().includes(query);
        const matchesQuery = !query || matchName || matchSkills || matchFile;

        let matchesScore = true;
        if (scoreFilterVal === 'high') matchesScore = c.final_score >= 70;
        else if (scoreFilterVal === 'mod') matchesScore = c.final_score >= 45 && c.final_score < 70;
        else if (scoreFilterVal === 'low') matchesScore = c.final_score < 45;

        return matchesQuery && matchesScore;
    });

    list.sort((a, b) => {
        if (sortBy === 'rank_asc') return a.rank - b.rank;
        if (sortBy === 'score_desc') return b.final_score - a.final_score;
        if (sortBy === 'score_asc') return a.final_score - b.final_score;
        if (sortBy === 'name_asc') return a.candidate_name.localeCompare(b.candidate_name);
        return 0;
    });

    return list;
}

function renderCandidates() {
    const filtered = getFilteredAndSortedCandidates();
    
    if (totalCandidatesBadge) {
        totalCandidatesBadge.innerText = `${filtered.length} of ${candidatesData.length} Candidates`;
    }

    if (currentView === 'table') {
        tableContainer.style.display = 'block';
        candidatesCardsGrid.style.display = 'none';
        if (analyticsContainer) analyticsContainer.style.display = 'none';
        if (panelCardTitle) panelCardTitle.innerHTML = `<span>🏆</span> Candidate Rankings`;
        renderTable(filtered);
    } else if (currentView === 'cards') {
        tableContainer.style.display = 'none';
        candidatesCardsGrid.style.display = 'grid';
        if (analyticsContainer) analyticsContainer.style.display = 'none';
        if (panelCardTitle) panelCardTitle.innerHTML = `<span>🏆</span> Candidate Rankings (Cards)`;
        renderCards(filtered);
    } else if (currentView === 'analytics') {
        tableContainer.style.display = 'none';
        candidatesCardsGrid.style.display = 'none';
        if (analyticsContainer) analyticsContainer.style.display = 'block';
        if (panelCardTitle) panelCardTitle.innerHTML = `<span>📊</span> Talent Pool Analytics & Skill Heatmap`;
        fetchAnalytics();
    }
}

async function fetchAnalytics() {
    try {
        const res = await fetch('/api/analytics');
        const data = await res.json();
        if (data.status === 'success') {
            renderAnalytics(data.data);
        }
    } catch (err) {
        console.error('Error fetching analytics:', err);
    }
}

function renderAnalytics(stats) {
    if (!stats) return;

    // 1. Update KPI Cards
    if (kpiTotal) kpiTotal.innerText = stats.total_candidates;
    if (kpiAvgScore) kpiAvgScore.innerText = `${stats.avg_score}%`;
    if (kpiStrong) {
        const pct = stats.total_candidates > 0 ? Math.round((stats.strong_matches / stats.total_candidates) * 100) : 0;
        kpiStrong.innerText = `${stats.strong_matches} (${pct}%)`;
    }
    if (kpiTopGap) {
        if (stats.missing_skills && stats.missing_skills.length > 0) {
            const topGap = stats.missing_skills[0];
            kpiTopGap.innerText = `${topGap.skill} (${topGap.percentage}% gap)`;
        } else {
            kpiTopGap.innerText = 'None (Full Match)';
        }
    }

    // 2. Render Skill Frequency Distribution & Heatmap
    if (skillsFrequencyChart) {
        skillsFrequencyChart.innerHTML = '';
        if (!stats.top_skills || stats.top_skills.length === 0) {
            skillsFrequencyChart.innerHTML = `<div class="empty-state">No skill data available.</div>`;
        } else {
            stats.top_skills.forEach(item => {
                const isReq = item.is_required;
                const badgeHtml = isReq 
                    ? `<span class="tag tag-required" style="font-size:0.65rem; padding:0.1rem 0.35rem;">Required</span>`
                    : `<span class="tag tag-neutral" style="font-size:0.65rem; padding:0.1rem 0.35rem;">Extra</span>`;
                
                const barItem = document.createElement('div');
                barItem.className = 'skill-freq-item';
                barItem.innerHTML = `
                    <div class="skill-freq-top">
                        <span class="skill-freq-name">${badgeHtml} ${item.skill}</span>
                        <span class="skill-freq-pct">${item.count} cand (${item.percentage}%)</span>
                    </div>
                    <div class="skill-freq-bar-bg">
                        <div class="skill-freq-bar-fill ${isReq ? 'required' : 'bonus'}" style="width: ${item.percentage}%;"></div>
                    </div>
                `;
                skillsFrequencyChart.appendChild(barItem);
            });
        }
    }

    // 3. Render Score Distribution Histogram
    if (scoreHistogramChart) {
        scoreHistogramChart.innerHTML = '';
        const total = stats.total_candidates || 1;
        const colors = {
            '81-100%': 'linear-gradient(90deg, #10b981, #059669)',
            '61-80%': 'linear-gradient(90deg, #3b82f6, #2563eb)',
            '41-60%': 'linear-gradient(90deg, #f59e0b, #d97706)',
            '21-40%': 'linear-gradient(90deg, #fb923c, #ea580c)',
            '0-20%': 'linear-gradient(90deg, #94a3b8, #64748b)'
        };

        const scoreEntries = Object.entries(stats.score_histogram || {}).reverse();
        scoreEntries.forEach(([bracket, count]) => {
            const pct = Math.round((count / total) * 100);
            const distItem = document.createElement('div');
            distItem.className = 'dist-item';
            distItem.innerHTML = `
                <div class="dist-top">
                    <span class="dist-label">${bracket}</span>
                    <span class="dist-count">${count} applicants (${pct}%)</span>
                </div>
                <div class="dist-bar-bg">
                    <div class="dist-bar-fill" style="width: ${pct}%; background: ${colors[bracket] || '#3b82f6'};"></div>
                </div>
            `;
            scoreHistogramChart.appendChild(distItem);
        });
    }

    // 4. Render Experience Distribution
    if (experienceDistributionChart) {
        experienceDistributionChart.innerHTML = '';
        const total = stats.total_candidates || 1;
        const expEntries = Object.entries(stats.experience_buckets || {});
        expEntries.forEach(([bucket, count]) => {
            const pct = Math.round((count / total) * 100);
            const isTarget = bucket === '1 - 2 Years' || bucket === '2 - 4 Years';
            const distItem = document.createElement('div');
            distItem.className = 'dist-item';
            distItem.innerHTML = `
                <div class="dist-top">
                    <span class="dist-label">
                        ${bucket}
                        ${isTarget ? '<span class="tag tag-matched" style="font-size:0.6rem; padding:0.05rem 0.3rem; margin-left:0.3rem;">Target Band</span>' : ''}
                    </span>
                    <span class="dist-count">${count} applicants (${pct}%)</span>
                </div>
                <div class="dist-bar-bg">
                    <div class="dist-bar-fill" style="width: ${pct}%; background: linear-gradient(90deg, #6366f1, #818cf8);"></div>
                </div>
            `;
            experienceDistributionChart.appendChild(distItem);
        });
    }
}

function getScoreBadgeClass(score) {
    if (score >= 70) return 'high';
    if (score >= 45) return 'mod';
    return 'low';
}

function renderTable(list) {
    candidatesTableBody.innerHTML = '';

    if (list.length === 0) {
        candidatesTableBody.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">
                    No candidates found. Click <strong>"➕ Add Resumes"</strong> above to upload or paste candidate resumes!
                </td>
            </tr>
        `;
        return;
    }

    list.forEach(c => {
        const tr = document.createElement('tr');
        const badgeClass = getScoreBadgeClass(c.final_score);
        
        let rankClass = '';
        if (c.rank === 1) rankClass = 'top-1';
        else if (c.rank === 2) rankClass = 'top-2';
        else if (c.rank === 3) rankClass = 'top-3';

        const matchedTags = (c.matched_skills || []).slice(0, 4).map(s => 
            `<span class="tag tag-matched">${s}</span>`
        ).join(' ');

        const extraCount = (c.matched_skills || []).length - 4;
        const extraBadge = extraCount > 0 ? `<span class="tag tag-neutral">+${extraCount}</span>` : '';

        tr.innerHTML = `
            <td><span class="rank-badge ${rankClass}">#${c.rank}</span></td>
            <td>
                <div class="candidate-name-cell">${c.candidate_name}</div>
                <div class="candidate-file-subtext">${c.filename}</div>
            </td>
            <td>
                <span class="score-pill ${badgeClass}">${c.final_score.toFixed(1)}%</span>
            </td>
            <td>
                <div style="font-weight: 600;">${c.sub_scores.skills_score_50pct.toFixed(1)}%</div>
                <div class="subscore-meter">
                    <div class="subscore-bar" style="width: ${c.sub_scores.skills_score_50pct}%;"></div>
                </div>
            </td>
            <td>
                <div style="font-weight: 600;">${c.sub_scores.nlp_similarity_30pct.toFixed(1)}%</div>
                <div class="subscore-meter">
                    <div class="subscore-bar" style="width: ${Math.min(100, c.sub_scores.nlp_similarity_30pct * 3)}%;"></div>
                </div>
            </td>
            <td>${c.extracted_experience}</td>
            <td>
                <div class="tag-list">${matchedTags} ${extraBadge}</div>
            </td>
        `;

        tr.addEventListener('click', () => openCandidateModal(c));
        candidatesTableBody.appendChild(tr);
    });
}

function renderCards(list) {
    candidatesCardsGrid.innerHTML = '';

    if (list.length === 0) {
        candidatesCardsGrid.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1;">
                No candidates found. Click <strong>"➕ Add Resumes"</strong> above to upload or paste candidate resumes!
            </div>
        `;
        return;
    }

    list.forEach(c => {
        const card = document.createElement('div');
        card.className = 'candidate-card';
        const badgeClass = getScoreBadgeClass(c.final_score);

        const matchedTags = (c.matched_skills || []).slice(0, 5).map(s => 
            `<span class="tag tag-matched">${s}</span>`
        ).join(' ');

        card.innerHTML = `
            <div class="card-top">
                <div>
                    <span class="rank-badge">#${c.rank}</span>
                    <span class="card-title" style="margin-left: 0.5rem;">${c.candidate_name}</span>
                    <div class="candidate-file-subtext">${c.filename}</div>
                </div>
                <span class="score-pill ${badgeClass}">${c.final_score.toFixed(1)}%</span>
            </div>
            <div class="card-metrics">
                <div>
                    <div class="metric-label">Skills Match (50%)</div>
                    <div class="metric-value">${c.sub_scores.skills_score_50pct.toFixed(1)}%</div>
                </div>
                <div>
                    <div class="metric-label">NLP Sim (30%)</div>
                    <div class="metric-value">${c.sub_scores.nlp_similarity_30pct.toFixed(1)}%</div>
                </div>
                <div>
                    <div class="metric-label">Experience</div>
                    <div class="metric-value">${c.extracted_experience}</div>
                </div>
                <div>
                    <div class="metric-label">Education</div>
                    <div class="metric-value" style="font-size: 0.7rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                        ${c.extracted_education}
                    </div>
                </div>
            </div>
            <div class="tag-list">
                ${matchedTags}
            </div>
            <div class="card-reasoning">${c.explanation}</div>
        `;

        card.addEventListener('click', () => openCandidateModal(c));
        candidatesCardsGrid.appendChild(card);
    });
}

function openCandidateModal(c) {
    selectedCandidate = c;
    candidateModalTitle.innerText = `${c.candidate_name} (Rank #${c.rank})`;

    const matchedHtml = (c.matched_skills || []).length > 0 
        ? c.matched_skills.map(s => `<span class="tag tag-matched">${s}</span>`).join(' ')
        : '<span class="text-muted" style="font-size: 0.85rem;">None</span>';

    const missingHtml = (c.missing_skills || []).length > 0 
        ? c.missing_skills.map(s => `<span class="tag tag-missing">${s}</span>`).join(' ')
        : '<span class="tag tag-matched">All Required Skills Matched!</span>';

    const allSkillsHtml = (c.extracted_skills || []).map(s => 
        `<span class="tag tag-neutral">${s}</span>`
    ).join(' ');

    candidateModalBody.innerHTML = `
        <div class="score-breakdown-grid">
            <div class="score-breakdown-box">
                <div class="box-title">FINAL SCORE</div>
                <div class="box-value" style="color: var(--accent-primary);">${c.final_score.toFixed(1)}%</div>
            </div>
            <div class="score-breakdown-box">
                <div class="box-title">SKILLS (50%)</div>
                <div class="box-value">${c.sub_scores.skills_score_50pct.toFixed(1)}%</div>
            </div>
            <div class="score-breakdown-box">
                <div class="box-title">NLP SIM (30%)</div>
                <div class="box-value">${c.sub_scores.nlp_similarity_30pct.toFixed(1)}%</div>
            </div>
            <div class="score-breakdown-box">
                <div class="box-title">EXP (15%)</div>
                <div class="box-value">${c.extracted_experience}</div>
            </div>
        </div>

        <div>
            <h4 style="font-size: 0.85rem; font-weight: 700; margin-bottom: 0.35rem; color: var(--text-primary);">
                Recruiter Reasoning & Analysis
            </h4>
            <p style="font-size: 0.875rem; color: var(--text-secondary); line-height: 1.5; background: var(--bg-surface-subtle); padding: 0.75rem 1rem; border-radius: var(--radius-md); border: 1px solid var(--border-subtle);">
                ${c.explanation}
            </p>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
            <div>
                <h4 style="font-size: 0.825rem; font-weight: 700; color: #065f46; margin-bottom: 0.35rem;">
                    ✓ Matched Required Skills (${c.matched_skills.length})
                </h4>
                <div class="tag-list">${matchedHtml}</div>
            </div>
            <div>
                <h4 style="font-size: 0.825rem; font-weight: 700; color: #991b1b; margin-bottom: 0.35rem;">
                    ✕ Missing Required Skills (${c.missing_skills.length})
                </h4>
                <div class="tag-list">${missingHtml}</div>
            </div>
        </div>

        <div>
            <h4 style="font-size: 0.825rem; font-weight: 700; margin-bottom: 0.35rem; color: var(--text-primary);">
                Education & Credentials
            </h4>
            <div style="font-size: 0.85rem; color: var(--text-secondary);">
                ${c.extracted_education} (Score: ${c.sub_scores.education_score_5pct.toFixed(0)}%)
            </div>
        </div>

        <div>
            <h4 style="font-size: 0.825rem; font-weight: 700; margin-bottom: 0.35rem; color: var(--text-primary);">
                All Extracted Skills (${(c.extracted_skills || []).length})
            </h4>
            <div class="tag-list">${allSkillsHtml}</div>
        </div>
    `;

    candidateModal.classList.add('open');
}

// Expose deleteResumeFile globally for inline onclick handlers
window.deleteResumeFile = deleteResumeFile;
