// State management
let currentFile = null;
let batchFiles = [];
let extractedData = {};
let astData = null;
let batchResults = [];

// DOM Elements - Tabs
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');

// DOM Elements - Single Upload
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const uploadAstBtn = document.getElementById('uploadAstBtn');
const preview = document.getElementById('preview');

// DOM Elements - Batch Upload
const batchUploadArea = document.getElementById('batchUploadArea');
const batchFileInput = document.getElementById('batchFileInput');
const batchExtractBtn = document.getElementById('batchExtractBtn');
const batchPreview = document.getElementById('batchPreview');
const batchInfo = document.getElementById('batchInfo');
const fileCount = document.getElementById('fileCount');
const batchResultsSection = document.getElementById('batchResultsSection');

// DOM Elements - General OCR
const generalUploadArea = document.getElementById('generalUploadArea');
const generalFileInput = document.getElementById('generalFileInput');
const uploadBtn = document.getElementById('uploadBtn');
const generalPreview = document.getElementById('generalPreview');
const formSection = document.getElementById('formSection');
const rawTextSection = document.getElementById('rawTextSection');
const rawText = document.getElementById('rawText');

// DOM Elements - AST Results
const astSection = document.getElementById('astSection');
const loading = document.getElementById('loading');

// Tab Navigation
tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        const tabId = btn.dataset.tab;

        tabBtns.forEach(b => b.classList.remove('active'));
        tabContents.forEach(c => c.classList.remove('active'));

        btn.classList.add('active');
        document.getElementById(`${tabId}-tab`).classList.add('active');

        // Hide AST section when switching tabs
        astSection.style.display = 'none';
    });
});

// Single File Upload Handlers
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files.length > 0 && files[0].type.startsWith('image/')) {
        handleSingleFile(files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleSingleFile(e.target.files[0]);
    }
});

function handleSingleFile(file) {
    currentFile = file;
    uploadAstBtn.disabled = false;

    const reader = new FileReader();
    reader.onload = (e) => {
        preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
    };
    reader.readAsDataURL(file);
}

// Batch File Upload Handlers
batchUploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    batchUploadArea.classList.add('dragover');
});

batchUploadArea.addEventListener('dragleave', () => {
    batchUploadArea.classList.remove('dragover');
});

batchUploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    batchUploadArea.classList.remove('dragover');

    const files = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'));
    if (files.length > 0) {
        handleBatchFiles(files);
    }
});

batchFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleBatchFiles(Array.from(e.target.files));
    }
});

function handleBatchFiles(files) {
    batchFiles = files;
    batchExtractBtn.disabled = false;
    batchInfo.style.display = 'block';
    fileCount.textContent = files.length;

    batchPreview.innerHTML = files.slice(0, 5).map((file, idx) => {
        return `<div class="batch-file-item">${file.name}</div>`;
    }).join('');

    if (files.length > 5) {
        batchPreview.innerHTML += `<div class="batch-file-item">... 외 ${files.length - 5}개</div>`;
    }
}

// General OCR Upload Handlers
generalUploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    generalUploadArea.classList.add('dragover');
});

generalUploadArea.addEventListener('dragleave', () => {
    generalUploadArea.classList.remove('dragover');
});

generalUploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    generalUploadArea.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files.length > 0 && files[0].type.startsWith('image/')) {
        handleGeneralFile(files[0]);
    }
});

generalFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleGeneralFile(e.target.files[0]);
    }
});

function handleGeneralFile(file) {
    currentFile = file;
    uploadBtn.disabled = false;

    const reader = new FileReader();
    reader.onload = (e) => {
        generalPreview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
    };
    reader.readAsDataURL(file);
}

// AST Extraction - Single File
uploadAstBtn.addEventListener('click', async () => {
    if (!currentFile) return;

    loading.style.display = 'flex';

    const formData = new FormData();
    formData.append('file', currentFile);

    try {
        const response = await fetch('/extract_ast', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.status === 'success') {
            astData = result.data;
            displayAstResults(result.data, result.format);

            if (result.extraction_logs) {
                displayExtractionLogs(result.extraction_logs);
            }
        } else {
            alert('오류: ' + result.message);
            if (result.extraction_logs) {
                displayExtractionLogs(result.extraction_logs);
            }
        }
    } catch (error) {
        alert('AST 추출 오류: ' + error.message);
    } finally {
        loading.style.display = 'none';
    }
});

// AST Extraction - Batch
batchExtractBtn.addEventListener('click', async () => {
    if (batchFiles.length === 0) return;

    loading.style.display = 'flex';

    const formData = new FormData();
    batchFiles.forEach(file => {
        formData.append('files', file);
    });

    try {
        const response = await fetch('/extract_ast_batch', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.status === 'completed') {
            batchResults = result.results;
            displayBatchResults(result);
        } else {
            alert('배치 처리 오류');
        }
    } catch (error) {
        alert('배치 처리 오류: ' + error.message);
    } finally {
        loading.style.display = 'none';
    }
});

function displayBatchResults(result) {
    batchResultsSection.style.display = 'block';
    document.getElementById('successCount').textContent = result.successful;
    document.getElementById('failCount').textContent = result.failed;

    const listEl = document.getElementById('batchResultsList');
    listEl.innerHTML = '';

    result.results.forEach((item, idx) => {
        const card = document.createElement('div');
        card.className = 'batch-result-card';

        const data = item.data;
        const organism = typeof data === 'object' ? data.organism : 'N/A';
        const resultsCount = typeof data === 'object' ? data.results.length : 0;

        card.innerHTML = `
            <div class="batch-result-header">
                <strong>${item.filename}</strong>
                <span class="badge badge-success">성공</span>
            </div>
            <div class="batch-result-body">
                <p>균종: ${organism || 'N/A'}</p>
                <p>항생제 결과: ${resultsCount}개</p>
                <button class="btn btn-sm" onclick="showBatchDetail(${idx})">상세 보기</button>
            </div>
        `;
        listEl.appendChild(card);
    });

    result.errors.forEach(error => {
        const card = document.createElement('div');
        card.className = 'batch-result-card error';
        card.innerHTML = `
            <div class="batch-result-header">
                <strong>${error.filename}</strong>
                <span class="badge badge-error">실패</span>
            </div>
            <div class="batch-result-body">
                <p>오류: ${error.error}</p>
            </div>
        `;
        listEl.appendChild(card);
    });
}

function showBatchDetail(idx) {
    if (batchResults[idx]) {
        astData = batchResults[idx].data;
        displayAstResults(batchResults[idx].data, 'json');
    }
}

// Download all batch results
document.getElementById('downloadAllBtn').addEventListener('click', () => {
    if (batchResults.length === 0) return;

    const allData = batchResults.map(r => ({
        filename: r.filename,
        ...r.data
    }));

    const blob = new Blob([JSON.stringify(allData, null, 2)], { type: 'application/json' });
    downloadBlob(blob, 'ast_batch_results.json');
});

document.getElementById('downloadAllCsvBtn').addEventListener('click', () => {
    if (batchResults.length === 0) return;

    let csvContent = 'filename,organism,antibiotic,interpretation\n';

    batchResults.forEach(r => {
        if (r.data && r.data.results) {
            r.data.results.forEach(ab => {
                const filename = r.filename.replace(/,/g, '');
                const organism = (r.data.organism || '').replace(/,/g, '');
                const antibiotic = ab.antibiotic.includes('/') ? `"${ab.antibiotic}"` : ab.antibiotic;
                csvContent += `${filename},${organism},${antibiotic},${ab.interpretation || ''}\n`;
            });
        }
    });

    const blob = new Blob([csvContent], { type: 'text/csv' });
    downloadBlob(blob, 'ast_batch_results.csv');
});

function displayAstResults(data, format) {
    astSection.style.display = 'block';
    const organismEl = document.getElementById('astOrganism');
    const tableBody = document.getElementById('astTableBody');
    const statsEl = document.getElementById('astStats');

    let results = [];
    let organism = '';

    if (format === 'csv' || typeof data === 'string') {
        // Parse CSV
        const lines = data.split('\n').slice(1);
        organism = lines[0]?.split(',')[0] || 'N/A';

        lines.forEach(line => {
            const parts = line.split(',');
            if (parts.length >= 3) {
                results.push({
                    antibiotic: parts[1]?.replace(/"/g, '') || '',
                    interpretation: parts[2] || ''
                });
            }
        });
    } else {
        organism = data.organism || 'N/A';
        results = data.results || [];
    }

    organismEl.textContent = organism || '균종을 찾을 수 없습니다';
    organismEl.className = organism ? 'ast-value' : 'ast-value warning';

    tableBody.innerHTML = '';

    let sCount = 0, iCount = 0, rCount = 0, emptyCount = 0;

    results.forEach((result, idx) => {
        const row = document.createElement('tr');
        const interp = result.interpretation || '';

        let interpClass = '';
        if (interp === 'S') {
            interpClass = 'interp-s';
            sCount++;
        } else if (interp === 'I') {
            interpClass = 'interp-i';
            iCount++;
        } else if (interp === 'R') {
            interpClass = 'interp-r';
            rCount++;
        } else {
            emptyCount++;
        }

        row.innerHTML = `
            <td>${idx + 1}</td>
            <td>${result.antibiotic || 'N/A'}</td>
            <td class="${interpClass}">${interp || '-'}</td>
        `;
        tableBody.appendChild(row);
    });

    // Display statistics
    statsEl.innerHTML = `
        <div class="stats-row">
            <span class="stat-item stat-s">감수성 (S): ${sCount}</span>
            <span class="stat-item stat-i">중간 (I): ${iCount}</span>
            <span class="stat-item stat-r">내성 (R): ${rCount}</span>
            ${emptyCount > 0 ? `<span class="stat-item stat-empty">미확인: ${emptyCount}</span>` : ''}
        </div>
        <p class="stat-total">총 ${results.length}개 항생제 결과</p>
    `;
}

function displayExtractionLogs(logs) {
    const logsContent = document.getElementById('logsContent');

    if (!logs || logs.length === 0) {
        logsContent.innerHTML = '<p>로그 없음</p>';
        return;
    }

    logsContent.innerHTML = logs.map(log => {
        const statusClass = log.status === 'success' ? 'log-success' :
                           log.status === 'failed' ? 'log-error' : 'log-warning';
        return `
            <div class="log-item ${statusClass}">
                <strong>[${log.field}]</strong> ${log.message}
                ${log.raw_text ? `<pre>${log.raw_text}</pre>` : ''}
            </div>
        `;
    }).join('');
}

// Toggle logs visibility
document.getElementById('toggleLogs').addEventListener('click', () => {
    const logsSection = document.getElementById('extractionLogs');
    logsSection.style.display = logsSection.style.display === 'none' ? 'block' : 'none';
});

// General OCR Upload
uploadBtn.addEventListener('click', async () => {
    if (!currentFile) return;

    loading.style.display = 'flex';

    const formData = new FormData();
    formData.append('file', currentFile);

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.status === 'success') {
            extractedData = result;
            populateForm(result.extracted_fields);
            rawText.value = result.full_text;

            formSection.style.display = 'block';
            rawTextSection.style.display = 'block';
        } else {
            alert('오류: ' + result.message);
        }
    } catch (error) {
        alert('업로드 오류: ' + error.message);
    } finally {
        loading.style.display = 'none';
    }
});

function populateForm(fields) {
    for (const [key, value] of Object.entries(fields)) {
        const element = document.getElementById(key);
        if (element) {
            element.value = value;
        }
    }
}

// Download AST Results
document.getElementById('downloadAst').addEventListener('click', () => {
    if (!astData) return;

    const format = document.getElementById('astFormat').value;
    let content, filename, type;

    if (format === 'csv') {
        if (typeof astData === 'string') {
            content = astData;
        } else {
            // Convert to CSV
            let csv = 'organism,antibiotic,interpretation\n';
            const organism = astData.organism || '';
            astData.results.forEach(r => {
                const antibiotic = r.antibiotic.includes('/') ? `"${r.antibiotic}"` : r.antibiotic;
                csv += `${organism},${antibiotic},${r.interpretation || ''}\n`;
            });
            content = csv;
        }
        filename = 'ast_results.csv';
        type = 'text/csv';
    } else {
        if (typeof astData === 'string') {
            alert('CSV 데이터는 JSON으로 다운로드할 수 없습니다.');
            return;
        }
        content = JSON.stringify(astData, null, 2);
        filename = 'ast_results.json';
        type = 'application/json';
    }

    const blob = new Blob([content], { type });
    downloadBlob(blob, filename);
});

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
}

// Download JSON (General OCR)
document.getElementById('downloadJson').addEventListener('click', () => {
    const formData = {};
    const inputs = document.querySelectorAll('#extractedForm input');

    inputs.forEach(input => {
        if (input.value.trim()) {
            formData[input.id] = input.value.trim();
        }
    });

    const blob = new Blob([JSON.stringify(formData, null, 2)], { type: 'application/json' });
    downloadBlob(blob, 'extracted_data.json');
});

// Reset
document.getElementById('resetBtn').addEventListener('click', () => {
    // Reset single file
    currentFile = null;
    preview.innerHTML = '';
    uploadAstBtn.disabled = true;
    fileInput.value = '';

    // Reset batch
    batchFiles = [];
    batchPreview.innerHTML = '';
    batchExtractBtn.disabled = true;
    batchFileInput.value = '';
    batchInfo.style.display = 'none';
    batchResultsSection.style.display = 'none';
    batchResults = [];

    // Reset general
    generalPreview.innerHTML = '';
    uploadBtn.disabled = true;
    generalFileInput.value = '';
    formSection.style.display = 'none';
    rawTextSection.style.display = 'none';

    // Reset AST section
    astSection.style.display = 'none';
    astData = null;
    extractedData = {};

    // Reset form
    document.getElementById('extractedForm').reset();
});
