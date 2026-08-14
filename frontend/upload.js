const API_BASE = 'http://127.0.0.1:5000';

let schemaCache = null; // { sections: [...] }

// Pre-load the required-document schema on page load so the full checklist
// can be shown (as PENDING) immediately, before any audit has run.
document.addEventListener('DOMContentLoaded', async () => {
    try {
        const response = await fetch(`${API_BASE}/api/v1/schema`);
        if (response.ok) {
            schemaCache = await response.json();
        }
    } catch (err) {
        console.error('Could not load document schema:', err);
    }
});

document.getElementById('upload-btn').addEventListener('click', async () => {
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];

    if (!file) {
        alert("Please select a Tail Binder ZIP file first.");
        return;
    }

    const progressContainer = document.getElementById('progress-container');
    const progressBar = document.getElementById('progress-bar');
    const statusText = document.getElementById('status-text');
    const resultsContainer = document.getElementById('results-container');

    progressContainer.style.display = 'block';
    resultsContainer.style.display = 'none'; // Hide results if re-uploading
    statusText.style.color = '#555';
    statusText.innerText = "Requesting secure upload token from server...";
    progressBar.style.width = '5%';

    try {
        const response = await fetch(`${API_BASE}/api/v1/upload-url`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: file.name })
        });

        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Failed to get upload URL");

        const uploadUrl = data.upload_url;
        statusText.innerText = "Token received. Uploading directly to MinIO Storage...";

        const xhr = new XMLHttpRequest();
        xhr.open('PUT', uploadUrl, true);

        xhr.upload.onprogress = function(event) {
            if (event.lengthComputable) {
                const percentComplete = (event.loaded / event.total) * 100;
                progressBar.style.width = percentComplete + '%';
                statusText.innerText = `Uploading... ${Math.round(percentComplete)}%`;
            }
        };

        xhr.onload = async function() {
            if (xhr.status === 200) {
                statusText.innerText = "File stored. Waking up AI processors...";

                try {
                    const triggerResponse = await fetch(`${API_BASE}/api/v1/trigger-processing`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ filename: file.name })
                    });

                    if (triggerResponse.ok) {
                        statusText.innerText = "AI is reading and semantically classifying every document. Please wait...";
                        statusText.style.color = "#0033a0";

                        // Show the full checklist as PENDING while we wait.
                        showPendingChecklist(file.name);

                        pollForResults();
                    } else {
                        statusText.innerText = "File uploaded, but failed to queue processing task.";
                        statusText.style.color = "orange";
                    }
                } catch (err) {
                    console.error(err);
                }

            } else {
                statusText.innerText = "Upload failed at storage layer.";
                statusText.style.color = "red";
            }
        };

        xhr.send(file);

    } catch (error) {
        statusText.innerText = "System Error: " + error.message;
        statusText.style.color = "red";
    }
});

function pollForResults() {
    const statusText = document.getElementById('status-text');

    const intervalId = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE}/api/v1/audit-results`);

            if (response.status === 200) {
                const data = await response.json();

                if (data.status === 'error') {
                    clearInterval(intervalId);
                    statusText.innerText = `Audit failed: ${data.error || 'Unknown error'}`;
                    statusText.style.color = "red";
                    return;
                }

                clearInterval(intervalId);
                statusText.innerText = "Audit Complete!";
                statusText.style.color = "green";
                renderResults(data);
            }
            // status 202 -> still processing, keep polling
        } catch (error) {
            console.error("Error polling for results:", error);
        }
    }, 2000);
}

function getScoreClass(score) {
    if (score >= 90) return 'score-good';
    if (score >= 60) return 'score-warn';
    return 'score-bad';
}

function updateGauge(score) {
    const gauge = document.getElementById('score-gauge');
    const scoreValue = document.getElementById('score-value');
    gauge.classList.remove('score-good', 'score-warn', 'score-bad');
    gauge.classList.add(getScoreClass(score));
    scoreValue.innerText = `${score}%`;
}

// Renders the full required-document checklist with every item marked
// PENDING, using the schema fetched on page load. Gives the engineer
// visibility into exactly what's being checked while the AI works.
function showPendingChecklist(filename) {
    if (!schemaCache) return;

    document.getElementById('results-container').style.display = 'block';
    document.getElementById('audit-filename').innerText = filename;
    document.getElementById('audit-summary-text').innerText = 'Processing...';
    updateGauge(0);
    document.getElementById('score-gauge').querySelector('.score-value').innerText = '...';

    const sectionsContainer = document.getElementById('sections-container');
    sectionsContainer.innerHTML = '';

    schemaCache.sections.forEach(section => {
        sectionsContainer.appendChild(
            buildSectionElement(section.section_code, section.section_title,
                section.items.map(item => ({
                    code: item.code,
                    description: item.description,
                    status: 'PENDING',
                    matched_file: null,
                    confidence: null,
                })),
                true // start collapsed while pending
            )
        );
    });
}

function buildSectionElement(sectionCode, sectionTitle, items, collapsed) {
    const details = document.createElement('details');
    details.className = 'section-block';
    if (!collapsed) details.open = true;

    const foundCount = items.filter(i => i.status === 'FOUND').length;
    const summary = document.createElement('summary');
    summary.innerHTML = `${sectionCode} \u2014 ${sectionTitle}
        <span class="section-count">${foundCount} / ${items.length} found</span>`;
    details.appendChild(summary);

    const table = document.createElement('table');
    table.innerHTML = `
        <thead>
            <tr>
                <th>Code</th>
                <th>Required Document</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody></tbody>
    `;
    const tbody = table.querySelector('tbody');

    items.forEach(item => {
        const row = document.createElement('tr');
        const matchDetail = item.matched_file
            ? `<div class="match-detail">Matched: ${item.matched_file} (confidence ${(item.confidence * 100).toFixed(0)}%)</div>`
            : '';
        row.innerHTML = `
            <td class="code-cell">${item.code}</td>
            <td>${item.description}${matchDetail}</td>
            <td><span class="status-pill status-${item.status}">${item.status}</span></td>
        `;
        tbody.appendChild(row);
    });

    details.appendChild(table);
    return details;
}

function renderResults(data) {
    document.getElementById('results-container').style.display = 'block';
    document.getElementById('audit-filename').innerText = data.filename;

    const summary = data.summary || {};
    const score = summary.readiness_score !== undefined ? summary.readiness_score : 0;
    updateGauge(score);

    document.getElementById('audit-summary-text').innerText =
        `${summary.found || 0} of ${summary.total_required || 0} required documents found`;

    const sectionsContainer = document.getElementById('sections-container');
    sectionsContainer.innerHTML = '';

    (data.sections || []).forEach(section => {
        const hasMissing = section.items.some(i => i.status === 'MISSING');
        sectionsContainer.appendChild(
            buildSectionElement(section.section_code, section.section_title, section.items, !hasMissing)
        );
    });
}