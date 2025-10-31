// AI PM Resume Analyzer - Frontend JavaScript

let currentFileId = null;
let currentJobId = null;
let pollInterval = null;
let catchyLineInterval = null;
let currentFileName = null;

// Load providers and models on page load
window.addEventListener('DOMContentLoaded', () => {
    loadProviders();
    checkAPISettings();

    // Default is now "Use Own Key" - show provider/model selection
    const providerGroup = document.getElementById('providerGroup');
    const modelGroup = document.getElementById('modelGroup');
    if (providerGroup) providerGroup.style.display = 'block';
    if (modelGroup) modelGroup.style.display = 'block';
});

// Drag and drop handlers
const uploadArea = document.getElementById('uploadArea');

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
    if (files.length > 0) {
        handleFile(files[0]);
    }
});

// File selection handler
function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        handleFile(file);
    }
}

// Handle file upload
async function handleFile(file) {
    // Validate file size (10MB max)
    if (file.size > 10 * 1024 * 1024) {
        alert('File size must be less than 10MB');
        return;
    }

    // Validate file type
    const allowedTypes = ['application/pdf', 'application/msword',
                         'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                         'image/png', 'image/jpeg', 'image/jpg'];

    if (!allowedTypes.includes(file.type) && !file.name.match(/\.(pdf|doc|docx|png|jpg|jpeg)$/i)) {
        alert('Please upload a PDF, DOC, DOCX, or image file');
        return;
    }

    // Update UI
    const uploadText = document.querySelector('.upload-text');
    const uploadHint = document.querySelector('.upload-hint');
    uploadText.textContent = `✅ ${file.name}`;
    uploadHint.textContent = `${(file.size / 1024 / 1024).toFixed(2)} MB`;

    // Show filename display
    currentFileName = file.name;
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileNameDisplay').style.display = 'block';

    // Upload file
    const formData = new FormData();
    formData.append('file', file);

    try {
        const analyzeBtn = document.getElementById('analyzeBtn');
        analyzeBtn.disabled = true;
        analyzeBtn.innerHTML = '<span class="spinner"></span> Uploading...';

        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Upload failed');
        }

        const data = await response.json();
        currentFileId = data.file_id;

        // Enable analyze button
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = '🚀 Analyze Resume';
        analyzeBtn.style.background = 'linear-gradient(135deg, #10B981 0%, #059669 100%)';

    } catch (error) {
        console.error('Upload error:', error);
        alert('Upload failed. Please try again.');

        const analyzeBtn = document.getElementById('analyzeBtn');
        analyzeBtn.disabled = true;
        analyzeBtn.textContent = 'Upload a resume to begin';
    }
}

// Toggle tier option (free vs own key)
function toggleTierOption(option) {
    const freeTierOption = document.getElementById('freeTierOption');
    const ownKeyOption = document.getElementById('ownKeyOption');
    const providerGroup = document.getElementById('providerGroup');
    const modelGroup = document.getElementById('modelGroup');

    if (option === 'free') {
        // Select free tier
        freeTierOption.classList.add('tier-option-selected');
        freeTierOption.style.border = '2px solid #10B981';
        freeTierOption.style.background = 'rgba(16, 185, 129, 0.05)';
        freeTierOption.querySelector('input').checked = true;

        ownKeyOption.classList.remove('tier-option-selected');
        ownKeyOption.style.border = '2px solid #d2d2d7';
        ownKeyOption.style.background = 'transparent';
        ownKeyOption.querySelector('input').checked = false;

        // Hide provider and model selection
        providerGroup.style.display = 'none';
        modelGroup.style.display = 'none';
    } else {
        // Select own key
        ownKeyOption.classList.add('tier-option-selected');
        ownKeyOption.style.border = '2px solid #0071e3';
        ownKeyOption.style.background = 'rgba(0, 113, 227, 0.05)';
        ownKeyOption.querySelector('input').checked = true;

        freeTierOption.classList.remove('tier-option-selected');
        freeTierOption.style.border = '2px solid #d2d2d7';
        freeTierOption.style.background = 'transparent';
        freeTierOption.querySelector('input').checked = false;

        // Show provider and model selection
        providerGroup.style.display = 'block';
        modelGroup.style.display = 'block';
    }
}

// Start analysis
async function startAnalysis() {
    if (!currentFileId) {
        alert('Please upload a resume first');
        return;
    }

    const useFree = document.querySelector('input[name="tierOption"]:checked').value === 'free';

    // Check if user has configured API key when using own key
    if (!useFree) {
        try {
            // Add timestamp to prevent caching
            const settingsResp = await fetch(`/api/settings?t=${Date.now()}`);
            const settings = await settingsResp.json();
            const hasAnyKey = settings.openai_configured || settings.anthropic_configured || settings.google_configured;

            if (!hasAnyKey) {
                alert('⚠️ Please configure your API key first!\n\nClick the ⚙️ settings icon at the top-right corner to add your API key.');
                return;
            }
        } catch (error) {
            console.error('Failed to check API settings:', error);
        }
    }

    const provider = useFree ? 'openrouter' : document.getElementById('providerSelect').value;
    const model = useFree ? '' : document.getElementById('modelSelect').value;

    try {
        // Hide upload section, show progress
        document.getElementById('uploadSection').style.display = 'none';
        document.getElementById('progressSection').classList.add('active');

        // Start analysis
        const params = new URLSearchParams({
            file_id: currentFileId,
            provider: provider,
            use_free_tier: useFree
        });

        if (model) {
            params.append('model', model);
        }

        const response = await fetch(`/api/analyze?${params}`, {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error('Analysis failed to start');
        }

        const data = await response.json();
        currentJobId = data.job_id;

        // Start polling for status
        pollStatus();

    } catch (error) {
        console.error('Analysis error:', error);
        alert('Failed to start analysis. Please check your API settings.');

        // Reset UI
        document.getElementById('uploadSection').style.display = 'block';
        document.getElementById('progressSection').classList.remove('active');
    }
}

// Poll analysis status
async function pollStatus() {
    if (!currentJobId) return;

    try {
        const response = await fetch(`/api/status/${currentJobId}`);
        const data = await response.json();

        // Update progress message
        const progressMessage = document.getElementById('progressMessage');

        if (progressMessage && data.message) {
            progressMessage.textContent = data.message;
        }

        if (data.status === 'completed') {
            // Stop polling
            if (pollInterval) {
                clearInterval(pollInterval);
            }

            // Show results
            setTimeout(() => {
                showResults(data.result);
            }, 1000);

        } else if (data.status === 'failed') {
            // Stop polling
            if (pollInterval) {
                clearInterval(pollInterval);
            }

            // Show error
            alert(`Analysis failed: ${data.error || 'Unknown error'}`);

            // Reset UI
            document.getElementById('uploadSection').style.display = 'block';
            document.getElementById('progressSection').classList.remove('active');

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

// Show analysis results
function showResults(result) {
    const analysis = result.analysis;
    const reports = result.reports;

    // Redirect to results page with data
    sessionStorage.setItem('analysisResult', JSON.stringify(analysis));
    sessionStorage.setItem('reports', JSON.stringify(reports));
    sessionStorage.setItem('jobId', currentJobId);

    window.location.href = '/static/results.html';
}

// Load available providers
async function loadProviders() {
    try {
        const response = await fetch('/api/providers');
        const data = await response.json();

        // Store for later use
        window.providerData = data.providers;

        // Load models for default provider
        loadModels();

    } catch (error) {
        console.error('Failed to load providers:', error);
    }
}

// Load models for selected provider
function loadModels() {
    const provider = document.getElementById('providerSelect').value;
    const modelSelect = document.getElementById('modelSelect');

    if (!window.providerData) return;

    const models = window.providerData[provider].models;
    const defaultModel = window.providerData[provider].default;

    modelSelect.innerHTML = '<option value="">Default (Recommended)</option>';

    models.forEach(model => {
        const option = document.createElement('option');
        option.value = model;
        option.textContent = model + (model === defaultModel ? ' (Default)' : '');
        modelSelect.appendChild(option);
    });
}

// Settings modal functions
function openSettings() {
    document.getElementById('settingsModal').classList.add('active');
    loadCurrentSettings();
}

function closeSettings() {
    document.getElementById('settingsModal').classList.remove('active');
}

async function loadCurrentSettings() {
    try {
        const response = await fetch('/api/settings');
        const data = await response.json();

        // Show which keys are configured (don't show actual keys)
        if (data.openai_configured) {
            document.getElementById('openaiKey').placeholder = '••••••••••••••••';
        }
        if (data.anthropic_configured) {
            document.getElementById('anthropicKey').placeholder = '••••••••••••••••';
        }
        if (data.google_configured) {
            document.getElementById('googleKey').placeholder = '••••••••••••••••';
        }

        document.getElementById('defaultProvider').value = data.default_provider;

    } catch (error) {
        console.error('Failed to load settings:', error);
    }
}

async function saveSettings() {
    const openaiKey = document.getElementById('openaiKey').value;
    const anthropicKey = document.getElementById('anthropicKey').value;
    const googleKey = document.getElementById('googleKey').value;
    const defaultProvider = document.getElementById('defaultProvider').value;

    const settings = {
        default_provider: defaultProvider
    };

    if (openaiKey && !openaiKey.includes('•')) {
        settings.openai_api_key = openaiKey;
    }
    if (anthropicKey && !anthropicKey.includes('•')) {
        settings.anthropic_api_key = anthropicKey;
    }
    if (googleKey && !googleKey.includes('•')) {
        settings.google_api_key = googleKey;
    }

    try {
        const response = await fetch('/api/settings', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(settings)
        });

        const data = await response.json();

        // Show success message
        const alertDiv = document.getElementById('settingsAlert');
        alertDiv.innerHTML = '<div class="alert alert-success">✅ Settings saved successfully!</div>';

        setTimeout(() => {
            alertDiv.innerHTML = '';
            closeSettings();
        }, 2000);

    } catch (error) {
        console.error('Failed to save settings:', error);

        const alertDiv = document.getElementById('settingsAlert');
        alertDiv.innerHTML = '<div class="alert alert-error">❌ Failed to save settings</div>';
    }
}

async function checkAPISettings() {
    // Completely disabled - no checks, no alerts, no popups
    // Users can freely use the free tier or configure their own keys via settings button
}
