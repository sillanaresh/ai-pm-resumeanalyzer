// AI PM Resume Analyzer - V2 with PDF Preview & Persistent Storage

let currentFileId = null;
let currentJobId = null;
let pdfDoc = null;
let currentPage = 1;
let scale = 1.5;
let pollInterval = null;

// Initialize on page load
window.addEventListener('DOMContentLoaded', () => {
    loadSavedApiKey();
    loadProviders();
    setupPdfWorker();
});

// Setup PDF.js worker
function setupPdfWorker() {
    pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
}

// Load saved API key from localStorage
function loadSavedApiKey() {
    const savedProvider = localStorage.getItem('ai_pm_provider');
    const savedKey = localStorage.getItem('ai_pm_api_key');

    if (savedProvider && savedKey) {
        document.getElementById('apiProvider').value = savedProvider;
        document.getElementById('selectedProvider').textContent = getProviderName(savedProvider);
        document.getElementById('apiStatusIndicator').classList.add('active');
        document.getElementById('apiStatusText').textContent = `${getProviderName(savedProvider)} Connected`;
    }
}

function getProviderName(provider) {
    const names = {
        'openai': 'OpenAI',
        'anthropic': 'Anthropic',
        'google': 'Google'
    };
    return names[provider] || provider;
}

// Toggle API edit mode
function toggleApiEdit() {
    const display = document.getElementById('apiDisplay');
    const edit = document.getElementById('apiEdit');

    if (edit.classList.contains('hidden')) {
        display.classList.add('hidden');
        edit.classList.remove('hidden');
    } else {
        display.classList.remove('hidden');
        edit.classList.add('hidden');
    }
}

// Save API key to localStorage and backend
async function saveApiKey() {
    const provider = document.getElementById('apiProvider').value;
    const apiKey = document.getElementById('apiKeyInput').value;

    if (!provider || !apiKey) {
        alert('Please select a provider and enter an API key');
        return;
    }

    // Save to localStorage
    localStorage.setItem('ai_pm_provider', provider);
    localStorage.setItem('ai_pm_api_key', apiKey);

    // Save to backend
    const settings = {
        default_provider: provider
    };
    settings[`${provider}_api_key`] = apiKey;

    try {
        await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings)
        });

        // Update UI
        document.getElementById('selectedProvider').textContent = getProviderName(provider);
        document.getElementById('apiStatusIndicator').classList.add('active');
        document.getElementById('apiStatusText').textContent = `${getProviderName(provider)} Connected`;

        toggleApiEdit();
        updateUIState();

    } catch (error) {
        console.error('Failed to save API key:', error);
        alert('Failed to save API key');
    }
}

// Handle file upload
async function handleFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    // Validate file
    if (file.size > 10 * 1024 * 1024) {
        alert('File size must be less than 10MB');
        return;
    }

    // Upload file
    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        currentFileId = data.file_id;

        // Update file info
        document.getElementById('fileName').textContent = file.name;
        document.getElementById('fileSize').textContent = formatFileSize(file.size);
        document.getElementById('fileSection').classList.remove('hidden');
        document.getElementById('modelSection').classList.remove('hidden');
        document.getElementById('analyzeButton').classList.remove('hidden');

        // Show preview if PDF
        if (file.type === 'application/pdf') {
            await showPdfPreview(file);
        } else {
            // For images, show image preview
            showImagePreview(file);
        }

        updateUIState();

    } catch (error) {
        console.error('Upload failed:', error);
        alert('Upload failed. Please try again.');
    }
}

// Show PDF preview
async function showPdfPreview(file) {
    const arrayBuffer = await file.arrayBuffer();
    pdfDoc = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;

    document.getElementById('emptyState').classList.add('hidden');
    document.getElementById('pdfCanvas').style.display = 'block';
    document.getElementById('previewControls').classList.add('active');

    renderPage(1);
}

// Render PDF page
async function renderPage(pageNum) {
    const page = await pdfDoc.getPage(pageNum);
    const canvas = document.getElementById('pdfCanvas');
    const context = canvas.getContext('2d');

    const viewport = page.getViewport({ scale });
    canvas.width = viewport.width;
    canvas.height = viewport.height;

    await page.render({
        canvasContext: context,
        viewport: viewport
    }).promise;

    currentPage = pageNum;
    document.getElementById('pageInfo').textContent = `${pageNum} / ${pdfDoc.numPages}`;
}

// Show image preview
function showImagePreview(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        const canvas = document.getElementById('pdfCanvas');
        const ctx = canvas.getContext('2d');
        const img = new Image();

        img.onload = () => {
            canvas.width = img.width;
            canvas.height = img.height;
            ctx.drawImage(img, 0, 0);

            document.getElementById('emptyState').classList.add('hidden');
            canvas.style.display = 'block';
        };

        img.src = e.target.result;
    };
    reader.readAsDataURL(file);
}

// PDF navigation
function previousPage() {
    if (pdfDoc && currentPage > 1) {
        renderPage(currentPage - 1);
    }
}

function nextPage() {
    if (pdfDoc && currentPage < pdfDoc.numPages) {
        renderPage(currentPage + 1);
    }
}

function zoomIn() {
    scale *= 1.2;
    if (pdfDoc) renderPage(currentPage);
}

function zoomOut() {
    scale /= 1.2;
    if (pdfDoc) renderPage(currentPage);
}

// Format file size
function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

// Load available providers
async function loadProviders() {
    try {
        const response = await fetch('/api/providers');
        const data = await response.json();
        window.providerData = data.providers;
        loadModels();
    } catch (error) {
        console.error('Failed to load providers:', error);
    }
}

// Load models for selected provider
function loadModels() {
    const provider = localStorage.getItem('ai_pm_provider') || 'openai';
    const modelSelect = document.getElementById('modelSelect');

    if (!window.providerData) return;

    const models = window.providerData[provider].models;
    modelSelect.innerHTML = '<option value="">Default (Recommended)</option>';

    models.forEach(model => {
        const option = document.createElement('option');
        option.value = model;
        option.textContent = model;
        modelSelect.appendChild(option);
    });
}

// Update UI state
function updateUIState() {
    const hasApiKey = localStorage.getItem('ai_pm_api_key');
    const hasFile = currentFileId !== null;

    const analyzeBtn = document.getElementById('analyzeButton');
    analyzeBtn.disabled = !(hasApiKey && hasFile);

    if (hasApiKey && hasFile) {
        analyzeBtn.textContent = 'Analyze Resume';
    } else if (!hasApiKey) {
        analyzeBtn.textContent = 'Configure API Key First';
    } else {
        analyzeBtn.textContent = 'Upload Resume First';
    }
}

function updateApiDisplay() {
    loadModels();
}

// Start analysis
async function startAnalysis() {
    if (!currentFileId) {
        alert('Please upload a resume first');
        return;
    }

    const provider = localStorage.getItem('ai_pm_provider');
    const model = document.getElementById('modelSelect').value;

    if (!provider) {
        alert('Please configure an API key first');
        toggleApiEdit();
        return;
    }

    try {
        // Hide controls, show progress
        document.getElementById('analyzeButton').classList.add('hidden');
        document.getElementById('progressSection').classList.remove('hidden');

        const params = new URLSearchParams({
            file_id: currentFileId,
            provider: provider
        });

        if (model) params.append('model', model);

        const response = await fetch(`/api/analyze?${params}`, {
            method: 'POST'
        });

        const data = await response.json();
        currentJobId = data.job_id;

        // Start polling
        pollStatus();

    } catch (error) {
        console.error('Analysis failed:', error);
        alert('Failed to start analysis');

        document.getElementById('analyzeButton').classList.remove('hidden');
        document.getElementById('progressSection').classList.add('hidden');
    }
}

// Poll analysis status
async function pollStatus() {
    if (!currentJobId) return;

    try {
        const response = await fetch(`/api/status/${currentJobId}`);
        const data = await response.json();

        // Update progress
        document.getElementById('progressPercent').textContent = `${data.progress}%`;
        document.getElementById('progressBarFill').style.width = `${data.progress}%`;
        document.getElementById('progressMessage').textContent = data.message;

        if (data.status === 'completed') {
            // Stop polling
            if (pollInterval) clearInterval(pollInterval);

            // Navigate to results
            setTimeout(() => {
                sessionStorage.setItem('analysisResult', JSON.stringify(data.result.analysis));
                sessionStorage.setItem('reports', JSON.stringify(data.result.reports));
                sessionStorage.setItem('jobId', currentJobId);
                window.location.href = '/static/results.html';
            }, 500);

        } else if (data.status === 'failed') {
            if (pollInterval) clearInterval(pollInterval);
            alert(`Analysis failed: ${data.error || 'Unknown error'}`);

            document.getElementById('analyzeButton').classList.remove('hidden');
            document.getElementById('progressSection').classList.add('hidden');

        } else {
            // Continue polling
            if (!pollInterval) {
                pollInterval = setInterval(pollStatus, 1000);
            }
        }

    } catch (error) {
        console.error('Status polling error:', error);
    }
}
