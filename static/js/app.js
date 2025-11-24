// ISE Frontend Application
const API_BASE = 'http://localhost:8000';

// DOM Elements
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const messages = document.getElementById('messages');
const welcomeMessage = document.getElementById('welcomeMessage');
const fileInput = document.getElementById('fileInput');
const uploadStatus = document.getElementById('uploadStatus');
const clearChatBtn = document.getElementById('clearChat');
const searchModeSelect = document.getElementById('searchMode');
const llmModelSelect = document.getElementById('llmModel');

// State
let isLoading = false;
let pendingFiles = []; // Store files to send with next query

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('ISE Frontend initialized');
    console.log('Send button:', sendButton);
    console.log('Message input:', messageInput);
    setupEventListeners();
    autoResizeTextarea();
});

function setupEventListeners() {
    if (sendButton) {
        sendButton.addEventListener('click', handleSend);
    } else {
        console.error('Send button not found!');
    }

    if (messageInput) {
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
            }
        });
    }

    // Quick actions
    document.querySelectorAll('.quick-action-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            messageInput.value = btn.dataset.query;
            handleSend();
        });
    });

    // File upload
    if (fileInput) {
        fileInput.addEventListener('change', handleFileUpload);
    }

    // Clear chat
    if (clearChatBtn) {
        clearChatBtn.addEventListener('click', () => {
            messages.innerHTML = '';
            welcomeMessage.style.display = 'block';
        });
    }
}

function autoResizeTextarea() {
    messageInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 200) + 'px';
    });
}

async function handleSend() {
    console.log('handleSend called');
    const query = messageInput.value.trim();
    console.log('Query:', query);
    if (!query || isLoading) {
        console.log('No query or loading:', {query, isLoading});
        return;
    }

    // Hide welcome message
    welcomeMessage.style.display = 'none';

    // Add user message with file attachments if any
    const fileNames = pendingFiles.map(f => f.name).join(', ');
    const userMessage = fileNames ? `${query}\n📎 ${fileNames}` : query;
    addMessage('user', userMessage);

    // Clear input
    messageInput.value = '';
    messageInput.style.height = 'auto';

    // Set loading state
    isLoading = true;
    sendButton.disabled = true;

    // Add loading message
    const loadingId = addLoadingMessage();

    try {
        // If files are attached, upload them first and use file+query endpoint
        if (pendingFiles.length > 0) {
            const llmModel = llmModelSelect ? llmModelSelect.value : 'cerebras';
            const formData = new FormData();
            formData.append('query', query);
            formData.append('llm_model', llmModel);

            // Add all pending files
            for (const file of pendingFiles) {
                formData.append('files', file);
            }

            const response = await fetch(`${API_BASE}/query-with-files`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Query with files failed');
            const data = await response.json();

            // Remove loading message
            removeLoadingMessage(loadingId);

            // Display response
            addFileQueryResponse(data);

            // Clear pending files
            pendingFiles = [];
            updateFileStatus();
        } else {
            // Normal search without files - use agentic RAG system
            const llmModel = llmModelSelect ? llmModelSelect.value : 'cerebras';
            const response = await fetch(`${API_BASE}/agentic-search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query,
                    llm_model: llmModel
                })
            });

            if (!response.ok) throw new Error('Search failed');
            const data = await response.json();

            // Remove loading message
            removeLoadingMessage(loadingId);

            // Add assistant response
            addSearchResults(data);
        }

    } catch (error) {
        removeLoadingMessage(loadingId);
        addMessage('assistant', `Error: ${error.message}`);
    } finally {
        isLoading = false;
        sendButton.disabled = false;
    }
}

function addMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message mb-6`;

    // Perplexica-style user message: large text, no bubble
    if (role === 'user') {
        messageDiv.innerHTML = `
            <div class="w-full pt-8">
                <h2 class="text-white font-medium text-3xl break-words">${escapeHtml(content)}</h2>
            </div>
        `;
    } else {
        // Assistant message with bubble
        messageDiv.innerHTML = `
            <div class="bg-dark-200 rounded-lg px-4 py-3 max-w-3xl">
                <div class="flex items-start space-x-3">
                    <div class="flex-shrink-0">
                        <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20"><path d="M2 5a2 2 0 012-2h7a2 2 0 012 2v4a2 2 0 01-2 2H9l-3 3v-3H4a2 2 0 01-2-2V5z"/><path d="M15 7v2a4 4 0 01-4 4H9.828l-1.766 1.767c.28.149.599.233.938.233h2l3 3v-3h2a2 2 0 002-2V9a2 2 0 00-2-2h-1z"/></svg>
                    </div>
                    <div class="flex-1 whitespace-pre-wrap">${escapeHtml(content)}</div>
                </div>
            </div>
        `;
    }

    messages.appendChild(messageDiv);
    scrollToBottom();
    return messageDiv;
}

function addSearchResults(data) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message mb-6';
    const messageId = `msg-${Date.now()}`;
    messageDiv.id = messageId;

    // Determine agent badges from agentic response
    const agentColors = {
        'PlanningAgent': 'bg-purple-600',
        'SearchAgent': 'bg-blue-600',
        'FinancialDataAgent': 'bg-green-600',
        'NavigationAgent': 'bg-orange-600',
        'DataProcessingAgent': 'bg-yellow-600',
        'SynthesisAgent': 'bg-indigo-600'
    };

    // Get agents executed from agent_execution_summary
    let agentBadgesHTML = '';
    if (data.agent_execution_summary && data.agent_execution_summary.agents_executed) {
        const agentBadges = data.agent_execution_summary.agents_executed.map(agentName => {
            const color = agentColors[agentName] || 'bg-gray-600';
            return `<span class="text-xs px-2 py-1 ${color} rounded">${agentName}</span>`;
        }).join(' ');
        agentBadgesHTML = agentBadges;
    }

    // Format the LLM answer (Analysis section - shows BEFORE sources)
    const answerHTML = data.answer ? `
        <div class="mb-4 pb-4 border-b border-dark-300">
            <div class="text-xs font-semibold text-gray-400 uppercase mb-2">📊 Analysis</div>
            <div class="markdown-content">${renderMarkdown(data.answer)}</div>
        </div>
    ` : '';

    // Helper function to truncate text for sidebar
    const truncateText = (text, maxLength) => {
        if (!text) return '';
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength).trim() + '...';
    };

    // Format sources (from agentic response - data.sources instead of data.results)
    let sourcesHTML = '';
    if (data.sources && data.sources.length > 0) {
        const sourceItems = data.sources.map((source, idx) => {
            // Generic source rendering for agentic responses
            let content = '';

            if (source.title && source.url) {
                // Web search result - truncate for sidebar
                const shortTitle = truncateText(source.title, 60);
                const shortSnippet = truncateText(source.snippet || '', 80);
                content = `
                    <div class="bg-dark-300 rounded-lg p-2 mb-2">
                        <div class="font-medium text-gray-200 text-xs mb-1" title="${escapeHtml(source.title)}">[${idx + 1}] ${escapeHtml(shortTitle)}</div>
                        <div class="text-xs text-gray-400 mb-1 leading-tight" title="${escapeHtml(source.snippet || '')}">${escapeHtml(shortSnippet)}</div>
                        <a href="${escapeHtml(source.url)}" target="_blank" class="text-xs text-orange-500 hover:text-orange-400 break-all line-clamp-1">${escapeHtml(source.url)}</a>
                    </div>
                `;
            } else if (source.source_file) {
                // RAG document - truncate for sidebar
                const shortFileName = truncateText(source.source_file, 50);
                const shortText = truncateText(source.text || '', 80);
                content = `
                    <div class="bg-dark-300 rounded-lg p-2 mb-2 text-sm">
                        <div class="flex items-start justify-between mb-1">
                            <div class="font-medium text-gray-200 text-xs" title="${escapeHtml(source.source_file)}">[${idx + 1}] ${escapeHtml(shortFileName)}</div>
                        </div>
                        <div class="text-xs text-gray-400 leading-tight" title="${escapeHtml(source.text || '')}">${escapeHtml(shortText)}</div>
                    </div>
                `;
            } else {
                // Generic source
                content = `
                    <div class="bg-dark-300 rounded-lg p-2 mb-2">
                        <div class="text-xs text-gray-300">[${idx + 1}] ${escapeHtml(JSON.stringify(source).substring(0, 100))}</div>
                    </div>
                `;
            }

            return content;
        }).join('');

        sourcesHTML = `
            <div>
                <div class="text-xs font-semibold text-gray-400 uppercase mb-2">Sources</div>
                ${sourceItems}
            </div>
        `;
    }

    // Two-column layout: main content (75%) + sidebar (25%) - Perplexica style
    messageDiv.innerHTML = `
        <div class="flex flex-col space-y-6 lg:space-y-0 lg:flex-row lg:justify-between lg:space-x-6">
            <!-- Main content area (75% on large screens) -->
            <div class="bg-dark-200 rounded-lg px-4 py-3 w-full lg:w-9/12">
                <div class="flex items-start space-x-3">
                    <div class="flex-shrink-0">
                        <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20"><path d="M2 5a2 2 0 012-2h7a2 2 0 012 2v4a2 2 0 01-2 2H9l-3 3v-3H4a2 2 0 01-2-2V5z"/><path d="M15 7v2a4 4 0 01-4 4H9.828l-1.766 1.767c.28.149.599.233.938.233h2l3 3v-3h2a2 2 0 002-2V9a2 2 0 00-2-2h-1z"/></svg>
                    </div>
                    <div class="flex-1">
                        <div class="flex items-center space-x-2 mb-3 flex-wrap gap-1">
                            ${agentBadgesHTML}
                            <span class="text-xs text-gray-400">
                                ${data.search_time ? `${(data.search_time * 1000).toFixed(0)}ms` : ''}
                            </span>
                        </div>
                        ${answerHTML}
                    </div>
                </div>
            </div>

            <!-- Sidebar for images and sources (25% on large screens, sticky position) -->
            <div class="lg:sticky lg:top-20 flex flex-col w-full lg:w-3/12 z-30 h-full">
                <div id="image-search-container-${messageId}" class="w-full">
                    <!-- Images will load here automatically -->
                </div>
                <!-- Sources section in sidebar -->
                <div id="sources-section-${messageId}" class="mt-4">
                    ${sourcesHTML}
                </div>
            </div>
        </div>
    `;

    messages.appendChild(messageDiv);
    scrollToBottom();

    // Automatically load images (no button click needed)
    if (data.query) {
        loadImages(messageId, data.query);
    }
}

// Load images from API (parallel, non-blocking)
async function loadImages(messageId, query) {
    const container = document.getElementById(`image-search-container-${messageId}`);
    if (!container) return;

    // Show loading skeleton (4 images in 2x2 grid)
    container.innerHTML = `
        <div class="grid grid-cols-2 gap-2">
            ${[...Array(4)].map(() => `
                <div class="bg-dark-300 h-32 w-full rounded-lg animate-pulse aspect-video"></div>
            `).join('')}
        </div>
    `;

    try {
        // Parallel fetch (doesn't block anything)
        const response = await fetch(`${API_BASE}/api/images`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });

        if (!response.ok) throw new Error('Image search failed');
        const data = await response.json();

        // Display images (store all images for "More images..." functionality)
        displayImages(container, data.images || [], messageId);
    } catch (error) {
        console.error('Image search error:', error);
        container.innerHTML = `<div class="text-sm text-red-400">Failed to load images</div>`;
    }
}

// Display image grid
function displayImages(container, images, messageId) {
    if (!images || images.length === 0) {
        container.innerHTML = `<div class="text-sm text-gray-400">No images found</div>`;
        return;
    }

    // Store all images for potential expansion
    container.dataset.allImages = JSON.stringify(images);
    container.dataset.expanded = 'false';

    // Show first 4 images initially (2x2 grid)
    const imagesToShow = images.slice(0, 4);
    const imagesHTML = imagesToShow.map((image, i) => `
        <a href="${escapeHtml(image.url)}" target="_blank" class="block">
            <img
                src="${escapeHtml(image.img_src)}"
                alt="${escapeHtml(image.title)}"
                class="h-full w-full aspect-video object-cover rounded-lg transition duration-200 active:scale-95 hover:scale-[1.02] cursor-pointer"
                onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'100\\' height=\\'100\\'%3E%3Crect fill=\\'%2321262d\\' width=\\'100\\' height=\\'100\\'/%3E%3Ctext fill=\\'%238b92a0\\' font-family=\\'Arial\\' font-size=\\'14\\' x=\\'50%25\\' y=\\'50%25\\' text-anchor=\\'middle\\' dy=\\'.3em\\'%3EImage%3C/text%3E%3C/svg%3E'"
            />
        </a>
    `).join('');

    // Add "More images..." button if there are more than 4 images
    const moreButton = images.length > 4 ? `
        <button id="more-images-btn-${messageId}" class="mt-3 w-full px-3 py-2 text-sm text-orange-500 hover:text-orange-400 border border-orange-500 hover:border-orange-400 rounded-lg transition-colors">
            More images...
        </button>
    ` : '';

    container.innerHTML = `
        <div id="image-grid-${messageId}" class="grid grid-cols-2 gap-2">
            ${imagesHTML}
        </div>
        ${moreButton}
    `;

    // Add click handler for "More images..." button
    if (images.length > 4) {
        const moreBtn = document.getElementById(`more-images-btn-${messageId}`);
        if (moreBtn) {
            moreBtn.addEventListener('click', () => expandImages(container, messageId));
        }
    }
}

// Expand to show all images and hide sources
function expandImages(container, messageId) {
    const allImages = JSON.parse(container.dataset.allImages || '[]');
    const imageGrid = document.getElementById(`image-grid-${messageId}`);
    const sourcesSection = document.getElementById(`sources-section-${messageId}`);

    if (!imageGrid || allImages.length === 0) return;

    // Hide sources section
    if (sourcesSection) {
        sourcesSection.style.display = 'none';
    }

    // Show all images in dynamic grid (fills sidebar)
    const imagesHTML = allImages.map((image, i) => `
        <a href="${escapeHtml(image.url)}" target="_blank" class="block">
            <img
                src="${escapeHtml(image.img_src)}"
                alt="${escapeHtml(image.title)}"
                class="h-full w-full aspect-video object-cover rounded-lg transition duration-200 active:scale-95 hover:scale-[1.02] cursor-pointer"
                onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'100\\' height=\\'100\\'%3E%3Crect fill=\\'%2321262d\\' width=\\'100\\' height=\\'100\\'/%3E%3Ctext fill=\\'%238b92a0\\' font-family=\\'Arial\\' font-size=\\'14\\' x=\\'50%25\\' y=\\'50%25\\' text-anchor=\\'middle\\' dy=\\'.3em\\'%3EImage%3C/text%3E%3C/svg%3E'"
            />
        </a>
    `).join('');

    // Update container with all images and "Show sources" button
    container.innerHTML = `
        <div id="image-grid-${messageId}" class="grid grid-cols-2 gap-2">
            ${imagesHTML}
        </div>
        <button id="show-sources-btn-${messageId}" class="mt-3 w-full px-3 py-2 text-sm text-orange-500 hover:text-orange-400 border border-orange-500 hover:border-orange-400 rounded-lg transition-colors">
            Show sources
        </button>
    `;

    container.dataset.expanded = 'true';

    // Add click handler for "Show sources" button
    const showSourcesBtn = document.getElementById(`show-sources-btn-${messageId}`);
    if (showSourcesBtn) {
        showSourcesBtn.addEventListener('click', () => restoreOriginalLayout(container, messageId));
    }
}

// Restore original layout with 4 images and sources
function restoreOriginalLayout(container, messageId) {
    const allImages = JSON.parse(container.dataset.allImages || '[]');
    const sourcesSection = document.getElementById(`sources-section-${messageId}`);

    // Show first 4 images again (2x2 grid)
    const imagesToShow = allImages.slice(0, 4);
    const imagesHTML = imagesToShow.map((image, i) => `
        <a href="${escapeHtml(image.url)}" target="_blank" class="block">
            <img
                src="${escapeHtml(image.img_src)}"
                alt="${escapeHtml(image.title)}"
                class="h-full w-full aspect-video object-cover rounded-lg transition duration-200 active:scale-95 hover:scale-[1.02] cursor-pointer"
                onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'100\\' height=\\'100\\'%3E%3Crect fill=\\'%2321262d\\' width=\\'100\\' height=\\'100\\'/%3E%3Ctext fill=\\'%238b92a0\\' font-family=\\'Arial\\' font-size=\\'14\\' x=\\'50%25\\' y=\\'50%25\\' text-anchor=\\'middle\\' dy=\\'.3em\\'%3EImage%3C/text%3E%3C/svg%3E'"
            />
        </a>
    `).join('');

    // Add "More images..." button if there are more than 4 images
    const moreButton = allImages.length > 4 ? `
        <button id="more-images-btn-${messageId}" class="mt-3 w-full px-3 py-2 text-sm text-orange-500 hover:text-orange-400 border border-orange-500 hover:border-orange-400 rounded-lg transition-colors">
            More images...
        </button>
    ` : '';

    container.innerHTML = `
        <div id="image-grid-${messageId}" class="grid grid-cols-2 gap-2">
            ${imagesHTML}
        </div>
        ${moreButton}
    `;

    // Show sources section again
    if (sourcesSection) {
        sourcesSection.style.display = 'block';
    }

    container.dataset.expanded = 'false';

    // Add click handler for "More images..." button
    if (allImages.length > 4) {
        const moreBtn = document.getElementById(`more-images-btn-${messageId}`);
        if (moreBtn) {
            moreBtn.addEventListener('click', () => expandImages(container, messageId));
        }
    }
}

function addLoadingMessage() {
    const loadingDiv = document.createElement('div');
    const loadingId = `loading-${Date.now()}`;
    loadingDiv.id = loadingId;
    loadingDiv.className = 'message mb-6';
    loadingDiv.innerHTML = `
        <div class="bg-dark-200 rounded-lg px-4 py-3 max-w-3xl">
            <div class="flex items-start space-x-3">
                <div class="flex-shrink-0">
                    <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20"><path d="M2 5a2 2 0 012-2h7a2 2 0 012 2v4a2 2 0 01-2 2H9l-3 3v-3H4a2 2 0 01-2-2V5z"/></svg>
                </div>
                <div class="flex space-x-1">
                    <div class="w-2 h-2 bg-gray-500 rounded-full loading-dot"></div>
                    <div class="w-2 h-2 bg-gray-500 rounded-full loading-dot"></div>
                    <div class="w-2 h-2 bg-gray-500 rounded-full loading-dot"></div>
                </div>
            </div>
        </div>
    `;
    messages.appendChild(loadingDiv);
    scrollToBottom();
    return loadingId;
}

function removeLoadingMessage(loadingId) {
    const loadingDiv = document.getElementById(loadingId);
    if (loadingDiv) loadingDiv.remove();
}

async function handleFileUpload() {
    const files = fileInput.files;
    if (!files.length) return;

    // Add files to pending list
    for (const file of files) {
        pendingFiles.push(file);
    }

    // Update status display
    updateFileStatus();

    // Clear file input
    fileInput.value = '';
}

function updateFileStatus() {
    if (pendingFiles.length > 0) {
        const fileNames = pendingFiles.map(f => f.name).join(', ');
        uploadStatus.innerHTML = `📎 ${pendingFiles.length} file(s) ready: <span class="text-blue-400">${escapeHtml(fileNames)}</span> <button onclick="clearPendingFiles()" class="ml-2 text-red-400 hover:text-red-300">✕</button>`;
    } else {
        uploadStatus.textContent = '';
    }
}

window.clearPendingFiles = function() {
    pendingFiles = [];
    updateFileStatus();
}

function addFileQueryResponse(data) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message mb-6';

    const filesHTML = data.files_processed ? `
        <div class="text-xs text-gray-500 mb-2">
            📎 Analyzed ${data.files_processed.length} file(s): ${data.files_processed.map(f => escapeHtml(f)).join(', ')}
        </div>
    ` : '';

    // Display search type badge with timing
    const searchTypeHTML = data.search_type === 'image_search' ? `
        <div class="mb-3 flex items-center space-x-2 flex-wrap gap-1">
            <span class="text-xs px-2 py-1 bg-purple-600 rounded">GOOGLE IMAGE SEARCH</span>
            ${data.search_time ? `<span class="text-xs text-gray-400">${(data.search_time * 1000).toFixed(0)}ms</span>` : ''}
        </div>
    ` : '';

    // Display generated search query (only for text search)
    const searchQueryHTML = data.search_query ? `
        <div class="mb-3 pb-3 border-b border-dark-300">
            <div class="text-xs font-semibold text-gray-400 uppercase mb-1">Generated Search Query</div>
            <div class="text-sm text-blue-300 italic">"${escapeHtml(data.search_query)}"</div>
        </div>
    ` : '';

    // Display web/image search results
    let searchResultsHTML = '';
    if (data.search_results && data.search_results.length > 0) {
        const isImageSearch = data.search_type === 'image_search';

        const resultItems = data.search_results.map((result, idx) => {
            // Handle image search results (Google Lens: visual_match, related_content, knowledge_graph)
            if (result.type === 'visual_match' || result.type === 'related_content' || result.type === 'knowledge_graph') {
                const typeBadge = `<span class="text-xs px-2 py-1 bg-purple-600 rounded mr-2">${escapeHtml(result.type.replace('_', ' ').toUpperCase())}</span>`;
                const thumbnailHTML = result.image_url ? `<img src="${escapeHtml(result.image_url)}" class="w-16 h-16 object-cover rounded mr-3" onerror="this.style.display='none'">` : '';
                const priceHTML = result.price ? `<div class="text-xs text-green-400 mt-1">💰 ${escapeHtml(result.price)}</div>` : '';

                return `
                    <div class="bg-dark-300 rounded-lg p-3 mb-2 flex">
                        ${thumbnailHTML}
                        <div class="flex-1">
                            <div class="font-medium text-gray-200 mb-1">
                                ${typeBadge}
                                [${idx + 1}] ${escapeHtml(result.title || 'Google Lens Result')}
                            </div>
                            <div class="text-xs text-gray-400 mb-1">${escapeHtml(result.snippet || '')}</div>
                            ${result.url ? `<a href="${escapeHtml(result.url)}" target="_blank" class="text-xs text-blue-400 hover:text-blue-300 break-all">${escapeHtml(result.url)}</a>` : ''}
                            ${priceHTML}
                        </div>
                    </div>
                `;
            } else {
                // Regular web search results
                return `
                    <div class="bg-dark-300 rounded-lg p-3 mb-2">
                        <div class="font-medium text-gray-200 mb-1">[${idx + 1}] ${escapeHtml(result.title || 'Web Result')}</div>
                        <div class="text-xs text-gray-400 mb-1">${escapeHtml(result.snippet || '')}</div>
                        ${result.url ? `<a href="${escapeHtml(result.url)}" target="_blank" class="text-xs text-blue-400 hover:text-blue-300 break-all">${escapeHtml(result.url)}</a>` : ''}
                    </div>
                `;
            }
        }).join('');

        const resultsTitle = isImageSearch ? 'Google Image Search Results' : 'Web Search Results';
        searchResultsHTML = `
            <div class="mb-3 pb-3 border-b border-dark-300">
                <div class="text-xs font-semibold text-gray-400 uppercase mb-2">${resultsTitle}</div>
                ${resultItems}
            </div>
        `;
    }

    const answerHTML = data.answer ? `
        <div class="mb-4 pb-4 border-b border-dark-300">
            <div class="text-xs font-semibold text-gray-400 uppercase mb-2">📊 Analysis</div>
            <div class="markdown-content">${renderMarkdown(data.answer)}</div>
        </div>
    ` : '';

    messageDiv.innerHTML = `
        <div class="bg-dark-200 rounded-lg px-4 py-3 max-w-3xl">
            <div class="flex items-start space-x-3">
                <div class="flex-shrink-0">
                    <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20"><path d="M2 5a2 2 0 012-2h7a2 2 0 012 2v4a2 2 0 01-2 2H9l-3 3v-3H4a2 2 0 01-2-2V5z"/><path d="M15 7v2a4 4 0 01-4 4H9.828l-1.766 1.767c.28.149.599.233.938.233h2l3 3v-3h2a2 2 0 002-2V9a2 2 0 00-2-2h-1z"/></svg>
                </div>
                <div class="flex-1">
                    ${searchTypeHTML || `<div class="mb-3 flex items-center space-x-2 flex-wrap gap-1">
                        <span class="text-xs px-2 py-1 bg-blue-600 rounded">FILE ANALYSIS + WEB SEARCH</span>
                        ${data.search_time ? `<span class="text-xs text-gray-400">${(data.search_time * 1000).toFixed(0)}ms</span>` : ''}
                    </div>`}
                    ${filesHTML}
                    ${searchQueryHTML}
                    ${answerHTML}
                    ${searchResultsHTML}
                </div>
            </div>
        </div>
    `;

    messages.appendChild(messageDiv);
    scrollToBottom();
}

// Search mode is now stored in the select element and accessed when sending queries

function scrollToBottom() {
    const container = document.getElementById('messagesContainer');
    container.scrollTop = container.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Render Markdown to HTML using marked.js and DOMPurify
 * @param {string} markdown - Markdown text to render
 * @returns {string} - Sanitized HTML
 */
function renderMarkdown(markdown) {
    if (!markdown) return '';

    // Configure marked.js options
    marked.setOptions({
        gfm: true,  // GitHub Flavored Markdown
        breaks: true,  // Convert \n to <br>
        tables: true,  // Support tables
        sanitize: false,  // We'll use DOMPurify for sanitization
        smartLists: true,
        smartypants: true
    });

    // Convert Markdown to HTML
    const rawHtml = marked.parse(markdown);

    // Sanitize HTML with DOMPurify
    const cleanHtml = DOMPurify.sanitize(rawHtml, {
        ALLOWED_TAGS: [
            'p', 'br', 'strong', 'em', 'u', 's', 'del',
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'ul', 'ol', 'li',
            'a', 'code', 'pre',
            'blockquote', 'hr',
            'table', 'thead', 'tbody', 'tr', 'th', 'td',
            'img', 'div', 'span'
        ],
        ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'class', 'id', 'target', 'rel']
    });

    return cleanHtml;
}
