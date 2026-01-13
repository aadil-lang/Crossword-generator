// TikZ Image Generator Web App - Frontend JavaScript

const API_BASE = '';

// State
let currentView = 'generate';
let history = [];

// Zoom state
let currentZoom = 1;
const MIN_ZOOM = 0.5;
const MAX_ZOOM = 5;
const ZOOM_STEP = 0.2;

// DOM Elements
const sidebar = document.getElementById('sidebar');
const toggleSidebar = document.getElementById('toggleSidebar');
const navItems = document.querySelectorAll('.nav-item');
const views = document.querySelectorAll('.view');
const generateForm = document.getElementById('generateForm');
const generateBtn = document.getElementById('generateBtn');
const descriptionInput = document.getElementById('description');
const charCount = document.getElementById('charCount');
const temperatureInput = document.getElementById('temperature');
const temperatureValue = document.getElementById('temperatureValue');
const resultPanel = document.getElementById('resultPanel');
const historyContainer = document.getElementById('historyContainer');
const refreshHistoryBtn = document.getElementById('refreshHistory');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

async function initializeApp() {
    setupEventListeners();
    setupImageZoom();
    await checkHealth();
    await loadHistory();
    updateCharCount();
}

function setupEventListeners() {
    // Navigation
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const view = item.dataset.view;
            switchView(view);
        });
    });

    // Sidebar toggle (mobile)
    toggleSidebar?.addEventListener('click', () => {
        sidebar.classList.toggle('open');
    });

    // Form
    generateForm.addEventListener('submit', handleGenerate);
    descriptionInput.addEventListener('input', updateCharCount);
    temperatureInput.addEventListener('input', (e) => {
        temperatureValue.textContent = e.target.value;
    });
    
    // Provider selection - update model options dynamically
    const providerSelect = document.getElementById('provider');
    const modelSelect = document.getElementById('model');
    if (providerSelect && modelSelect) {
        providerSelect.addEventListener('change', function() {
            const provider = this.value;
            if (provider === 'gemini') {
                modelSelect.innerHTML = `
                    <option value="gemini-3-flash-preview" selected>Gemini 3 Flash Preview</option>
                `;
            } else {
                modelSelect.innerHTML = `
                    <option value="gpt-5.2" selected>GPT-5.2 (Recommended)</option>
                    <option value="gpt-5">GPT-5</option>
                `;
            }
        });
    }

    // Result actions
    document.getElementById('downloadBtn')?.addEventListener('click', downloadImage);
    document.getElementById('copyCodeBtn')?.addEventListener('click', copyTikZCode);
    document.getElementById('toggleCode')?.addEventListener('click', toggleCode);

    // History
    refreshHistoryBtn?.addEventListener('click', loadHistory);
}

function switchView(view) {
    currentView = view;
    
    // Update nav items
    navItems.forEach(item => {
        item.classList.toggle('active', item.dataset.view === view);
    });
    
    // Update views
    views.forEach(v => {
        v.classList.toggle('active', v.id === `view-${view}`);
    });
    
    // Load data for view
    if (view === 'history') {
        loadHistory();
    } else if (view === 'settings') {
        checkHealth();
    }
}

function updateCharCount() {
    const count = descriptionInput.value.length;
    charCount.textContent = count;
}

async function handleGenerate(e) {
    e.preventDefault();
    
    const formData = new FormData(generateForm);
    const provider = formData.get('provider') || 'openai';
    const data = {
        description: formData.get('description'),
        provider: provider,
        temperature: parseFloat(formData.get('temperature')),
    };
    
    // DPI is optional - only include if provided
    const dpiValue = formData.get('dpi');
    if (dpiValue && dpiValue.trim() !== '') {
        data.dpi = parseInt(dpiValue);
    }
    
    // Always include model - use form value or default based on provider
    const modelValue = formData.get('model');
    if (modelValue && modelValue.trim() !== '') {
        data.model = modelValue;
    } else {
        // Default model based on provider
        data.model = provider === 'gemini' ? 'gemini-3-flash-preview' : 'gpt-5.2';
    }
    
    // API keys are handled server-side via environment variables (security)
    
    // Show loading state
    generateBtn.disabled = true;
    const btnText = generateBtn.querySelector('.btn-text');
    const btnLoader = generateBtn.querySelector('.btn-loader');
    btnText.style.display = 'none';
    btnLoader.style.display = 'inline-flex';
    
    try {
        const response = await fetch(`${API_BASE}/api/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || 'Generation failed');
        }
        
        // Show result
        displayResult(result.data);
        showToast('Image generated successfully!', 'success');
        
        // Switch to result panel
        resultPanel.style.display = 'block';
        
        // Reload history
        await loadHistory();
        
    } catch (error) {
        showToast(`Error: ${error.message}`, 'error');
        console.error('Generation error:', error);
    } finally {
        generateBtn.disabled = false;
        btnText.style.display = 'inline';
        btnLoader.style.display = 'none';
    }
}

function displayResult(data) {
    const resultImage = document.getElementById('resultImage');
    
    // Reset zoom when new image loads
    currentZoom = 1;
    
    // Add loading state
    resultImage.style.opacity = '0.5';
    resultImage.onload = function() {
        this.style.opacity = '1';
        this.style.transition = 'opacity 0.3s ease';
        
        // Ensure image fits within viewport
        const zoomWrapper = document.getElementById('imageZoomWrapper');
        const imageContainer = zoomWrapper?.closest('.image-container');
        
        if (zoomWrapper) {
            // Get viewport dimensions
            const maxWidth = Math.min(window.innerWidth - 300, 2000);
            const maxHeight = window.innerHeight - 250;
            
            // Scale image if needed
            const imgWidth = this.naturalWidth;
            const imgHeight = this.naturalHeight;
            
            if (imgWidth > maxWidth || imgHeight > maxHeight) {
                const scaleW = maxWidth / imgWidth;
                const scaleH = maxHeight / imgHeight;
                const scale = Math.min(scaleW, scaleH) * 0.95;
                
                this.style.width = `${imgWidth * scale}px`;
                this.style.height = `${imgHeight * scale}px`;
            } else {
                this.style.width = 'auto';
                this.style.height = 'auto';
            }
            
            // Force scroll to top immediately and multiple times to ensure it works
            const scrollToTop = () => {
                zoomWrapper.scrollTop = 0;
                zoomWrapper.scrollLeft = 0;
                if (imageContainer) {
                    imageContainer.scrollTop = 0;
                    imageContainer.scrollLeft = 0;
                }
            };
            
            // Scroll immediately
            scrollToTop();
            
            // Scroll again after short delays to handle any timing issues
            setTimeout(scrollToTop, 50);
            setTimeout(scrollToTop, 100);
            setTimeout(scrollToTop, 200);
        }
        
        applyZoom();
    };
    
    // Add error handling
    resultImage.onerror = function() {
        this.alt = 'Failed to load image';
        this.style.opacity = '0.3';
        showToast('Failed to load image preview', 'error');
    };
    
    // Set image source
    resultImage.src = `${API_BASE}${data.image_url}`;
    
    // Display full LaTeX document if available, otherwise fall back to TikZ code
    document.getElementById('tikzCode').textContent = data.latex_document || data.tikz_code;
    document.getElementById('resultModel').textContent = data.model;
    document.getElementById('resultDpi').textContent = data.dpi || 'Auto';
    document.getElementById('resultTime').textContent = `${data.generation_time}s`;
    
    // Store current result for download/copy
    window.currentResult = data;
}

function downloadImage() {
    if (!window.currentResult) return;
    
    const link = document.createElement('a');
    link.href = `${API_BASE}${window.currentResult.image_url}`;
    link.download = window.currentResult.filename;
    link.click();
    
    showToast('Image downloaded!', 'success');
}

function copyTikZCode() {
    if (!window.currentResult) return;
    
    // Copy full LaTeX document if available, otherwise fall back to TikZ code
    const codeToCopy = window.currentResult.latex_document || window.currentResult.tikz_code;
    navigator.clipboard.writeText(codeToCopy).then(() => {
        showToast('Code copied to clipboard!', 'success');
    }).catch(err => {
        showToast('Failed to copy code', 'error');
    });
}

function toggleCode() {
    const codeContent = document.getElementById('tikzCode');
    const toggleBtn = document.getElementById('toggleCode');
    
    if (codeContent.style.display === 'none') {
        codeContent.style.display = 'block';
        toggleBtn.textContent = 'Hide';
    } else {
        codeContent.style.display = 'none';
        toggleBtn.textContent = 'Show';
    }
}

async function loadHistory() {
    try {
        const response = await fetch(`${API_BASE}/api/history`);
        const result = await response.json();
        
        if (result.success) {
            history = result.data;
            displayHistory(history);
            document.getElementById('historyCount').textContent = history.length;
        }
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

function displayHistory(items) {
    if (items.length === 0) {
        historyContainer.innerHTML = `
            <div class="empty-state">
                <span class="empty-icon">📭</span>
                <p>No generation history yet</p>
                <p class="empty-hint">Start generating images to see them here</p>
            </div>
        `;
        return;
    }
    
    historyContainer.innerHTML = items.map(item => `
        <div class="history-item" onclick="viewHistoryItem('${item.id}')">
            <img src="${API_BASE}${item.image_url}" alt="${item.description}" loading="lazy">
            <div class="history-item-description">${escapeHtml(item.description)}</div>
            <div class="history-item-meta">
                <span>${formatTime(item.timestamp)}</span>
            </div>
        </div>
    `).join('');
}

function viewHistoryItem(id) {
    const item = history.find(h => h.id === id);
    if (!item) return;
    
    displayResult(item);
    resultPanel.style.display = 'block';
    switchView('generate');
    
    // Scroll to result
    resultPanel.scrollIntoView({ behavior: 'smooth' });
}

async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/api/health`);
        const data = await response.json();
        
        // Update status indicators
        updateStatus('statusPdflatex', data.dependencies.pdflatex);
        updateStatus('statusImagemagick', data.dependencies.imagemagick);
        updateStatus('statusPdftoppm', data.dependencies.pdftoppm);
        
        // Update API keys
        document.getElementById('apiOpenai').textContent = data.api_keys.openai ? 'Set ✓' : 'Not set';
        document.getElementById('apiOpenai').classList.toggle('set', data.api_keys.openai);
        
        // Update status indicator
        const statusDot = document.querySelector('.status-dot');
        const statusText = document.querySelector('.status-indicator span:last-child');
        if (statusDot && statusText) {
            statusDot.classList.add('online');
            statusText.textContent = 'Online';
        }
        
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

function updateStatus(elementId, isAvailable) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = isAvailable ? 'Available ✓' : 'Not available ✗';
        element.className = `status-badge ${isAvailable ? 'ok' : 'warning'}`;
    }
}


function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return date.toLocaleDateString();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Make viewHistoryItem available globally
window.viewHistoryItem = viewHistoryItem;

// Zoom functionality
function setupImageZoom() {
    const image = document.getElementById('resultImage');
    const zoomWrapper = document.getElementById('imageZoomWrapper');
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    const zoomResetBtn = document.getElementById('zoomResetBtn');
    
    if (!image || !zoomWrapper) return;
    
    // Zoom in
    zoomInBtn?.addEventListener('click', () => {
        currentZoom = Math.min(currentZoom + ZOOM_STEP, MAX_ZOOM);
        applyZoom();
    });
    
    // Zoom out
    zoomOutBtn?.addEventListener('click', () => {
        currentZoom = Math.max(currentZoom - ZOOM_STEP, MIN_ZOOM);
        applyZoom();
    });
    
    // Reset zoom
    zoomResetBtn?.addEventListener('click', () => {
        currentZoom = 1;
        applyZoom();
        // Reset scroll position to top-left
        const imageContainer = zoomWrapper.closest('.image-container');
        zoomWrapper.scrollLeft = 0;
        zoomWrapper.scrollTop = 0;
        if (imageContainer) {
            imageContainer.scrollLeft = 0;
            imageContainer.scrollTop = 0;
        }
    });
    
    // Mouse wheel zoom
    zoomWrapper.addEventListener('wheel', (e) => {
        e.preventDefault();
        const delta = e.deltaY > 0 ? -ZOOM_STEP : ZOOM_STEP;
        currentZoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, currentZoom + delta));
        applyZoom();
    });
    
    // Pan with mouse drag
    let isDragging = false;
    let startX = 0;
    let startY = 0;
    let scrollLeft = 0;
    let scrollTop = 0;
    
    zoomWrapper.addEventListener('mousedown', (e) => {
        if (currentZoom > 1) {
            isDragging = true;
            startX = e.pageX - zoomWrapper.offsetLeft;
            startY = e.pageY - zoomWrapper.offsetTop;
            scrollLeft = zoomWrapper.scrollLeft;
            scrollTop = zoomWrapper.scrollTop;
        }
    });
    
    zoomWrapper.addEventListener('mouseleave', () => {
        isDragging = false;
    });
    
    zoomWrapper.addEventListener('mouseup', () => {
        isDragging = false;
    });
    
    zoomWrapper.addEventListener('mousemove', (e) => {
        if (!isDragging || currentZoom <= 1) return;
        e.preventDefault();
        const x = e.pageX - zoomWrapper.offsetLeft;
        const y = e.pageY - zoomWrapper.offsetTop;
        const walkX = (x - startX) * 2;
        const walkY = (y - startY) * 2;
        zoomWrapper.scrollLeft = scrollLeft - walkX;
        zoomWrapper.scrollTop = scrollTop - walkY;
    });
}

function applyZoom() {
    const image = document.getElementById('resultImage');
    if (image) {
        image.style.transform = `scale(${currentZoom})`;
        image.style.transformOrigin = 'top center';  // Add this line
        const zoomWrapper = document.getElementById('imageZoomWrapper');
        if (zoomWrapper) {
            zoomWrapper.style.cursor = currentZoom > 1 ? 'grab' : 'default';
        }
    }
}

