// ERP LLM System Frontend JavaScript

const API_BASE = '/api/v1';
let authToken = localStorage.getItem('authToken');
let currentUser = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    setupEventListeners();
});

function checkAuth() {
    if (authToken) {
        verifyToken();
    } else {
        showAuthSection();
    }
}

async function verifyToken() {
    try {
        const response = await fetch(`${API_BASE}/auth/me`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            currentUser = await response.json();
            showMainSection();
        } else {
            localStorage.removeItem('authToken');
            showAuthSection();
        }
    } catch (error) {
        console.error('Token verification failed:', error);
        localStorage.removeItem('authToken');
        showAuthSection();
    }
}

function setupEventListeners() {
    // Auth
    document.getElementById('loginForm').addEventListener('submit', handleLogin);
    document.getElementById('registerForm').addEventListener('submit', handleRegister);
    document.getElementById('showRegister').addEventListener('click', (e) => {
        e.preventDefault();
        document.getElementById('registerCard').style.display = 'block';
        document.querySelector('.auth-card:first-of-type').style.display = 'none';
    });
    document.getElementById('showLogin').addEventListener('click', (e) => {
        e.preventDefault();
        document.getElementById('registerCard').style.display = 'none';
        document.querySelector('.auth-card:first-of-type').style.display = 'block';
    });
    document.getElementById('logoutBtn').addEventListener('click', handleLogout);

    // Query
    document.getElementById('submitQuery').addEventListener('click', handleQuery);
    document.getElementById('queryInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            handleQuery();
        }
    });

    // Example queries
    document.querySelectorAll('.example-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.getElementById('queryInput').value = e.target.dataset.query;
        });
    });
}

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);

    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            authToken = data.access_token;
            localStorage.setItem('authToken', authToken);
            await verifyToken();
        } else {
            const error = await response.json();
            alert('Login failed: ' + error.detail);
        }
    } catch (error) {
        console.error('Login error:', error);
        alert('Login failed. Please try again.');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const userData = {
        username: document.getElementById('regUsername').value,
        email: document.getElementById('regEmail').value,
        password: document.getElementById('regPassword').value,
        full_name: document.getElementById('regFullName').value || null
    };

    try {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(userData)
        });

        if (response.ok) {
            alert('Registration successful! Please login.');
            document.getElementById('showLogin').click();
        } else {
            const error = await response.json();
            alert('Registration failed: ' + error.detail);
        }
    } catch (error) {
        console.error('Registration error:', error);
        alert('Registration failed. Please try again.');
    }
}

function handleLogout() {
    authToken = null;
    localStorage.removeItem('authToken');
    currentUser = null;
    showAuthSection();
}

function showAuthSection() {
    document.getElementById('authSection').style.display = 'block';
    document.getElementById('mainSection').style.display = 'none';
}

function showMainSection() {
    document.getElementById('authSection').style.display = 'none';
    document.getElementById('mainSection').style.display = 'block';
    if (currentUser) {
        document.getElementById('userInfo').textContent = 
            `Welcome, ${currentUser.full_name || currentUser.username}! (${currentUser.role})`;
    }
    loadQueryHistory();
}

async function handleQuery() {
    const query = document.getElementById('queryInput').value.trim();
    const format = document.getElementById('formatSelect').value;

    if (!query) {
        alert('Please enter a query');
        return;
    }

    const submitBtn = document.getElementById('submitQuery');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Processing...';

    try {
        const response = await fetch(`${API_BASE}/queries`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ query, format })
        });

        if (response.ok) {
            const data = await response.json();
            displayResponse(data);
            loadQueryHistory();
        } else {
            const error = await response.json();
            alert('Query failed: ' + error.detail);
        }
    } catch (error) {
        console.error('Query error:', error);
        alert('Query failed. Please try again.');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Query';
    }
}

function displayResponse(data) {
    const responseSection = document.getElementById('responseSection');
    const responseContent = document.getElementById('responseContent');
    const executionTime = document.getElementById('executionTime');
    const dataSources = document.getElementById('dataSources');

    responseSection.style.display = 'block';
    executionTime.textContent = `Execution time: ${data.execution_time_ms}ms`;
    dataSources.textContent = data.sources.length > 0 
        ? `Sources: ${data.sources.join(', ')}` 
        : '';

    // Format response based on format type
    const format = document.getElementById('formatSelect').value;
    if (format === 'json' && data.data) {
        responseContent.innerHTML = `<pre>${JSON.stringify(data.data, null, 2)}</pre>`;
    } else {
        responseContent.innerHTML = `<div class="answer">${escapeHtml(data.answer)}</div>`;
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function loadQueryHistory() {
    try {
        const response = await fetch(`${API_BASE}/queries/history?limit=10`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const data = await response.json();
            if (data.queries && data.queries.length > 0) {
                const historySection = document.getElementById('queryHistory');
                const historyList = document.getElementById('historyList');
                
                historySection.style.display = 'block';
                historyList.innerHTML = data.queries.map(q => `
                    <div class="history-item">
                        <div class="history-query">${escapeHtml(q.query_text)}</div>
                        <div class="history-meta">
                            ${q.success ? '✓' : '✗'} 
                            ${q.execution_time_ms}ms - 
                            ${new Date(q.created_at).toLocaleString()}
                        </div>
                    </div>
                `).join('');
            }
        }
    } catch (error) {
        console.error('Error loading query history:', error);
    }
}
