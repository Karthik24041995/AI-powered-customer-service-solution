/**
 * Authentication Module for StreamFlow
 * Handles user registration, login, logout, and session management
 */

class AuthManager {
    constructor() {
        this.apiEndpoint = window.location.origin;
        this.user = null;
        this.accessToken = null;
        this.refreshToken = null;
        
        // Load stored tokens
        this.loadStoredAuth();
        
        // Setup token refresh interval
        this.setupTokenRefresh();
    }
    
    /**
     * Load authentication from localStorage
     */
    loadStoredAuth() {
        try {
            this.accessToken = localStorage.getItem('accessToken');
            this.refreshToken = localStorage.getItem('refreshToken');
            const storedUser = localStorage.getItem('user');
            if (storedUser) {
                this.user = JSON.parse(storedUser);
            }
        } catch (e) {
            console.error('Error loading stored auth:', e);
            this.clearAuth();
        }
    }
    
    /**
     * Save authentication to localStorage
     */
    saveAuth(accessToken, refreshToken, user = null) {
        this.accessToken = accessToken;
        this.refreshToken = refreshToken;
        if (user) this.user = user;
        
        localStorage.setItem('accessToken', accessToken);
        localStorage.setItem('refreshToken', refreshToken);
        if (user) {
            localStorage.setItem('user', JSON.stringify(user));
        }
    }
    
    /**
     * Clear authentication
     */
    clearAuth() {
        this.accessToken = null;
        this.refreshToken = null;
        this.user = null;
        
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        localStorage.removeItem('user');
    }
    
    /**
     * Check if user is authenticated
     */
    isAuthenticated() {
        return !!this.accessToken;
    }
    
    /**
     * Get authorization header
     */
    getAuthHeader() {
        if (this.accessToken) {
            return { 'Authorization': `Bearer ${this.accessToken}` };
        }
        return {};
    }
    
    /**
     * Register a new user
     */
    async register(email, password, fullName = null) {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/register`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    email,
                    password,
                    full_name: fullName
                })
            });
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || 'Registration failed');
            }
            
            // Save tokens
            this.saveAuth(data.access_token, data.refresh_token);
            
            // Fetch user profile
            await this.fetchProfile();
            
            return { success: true, user: this.user };
        } catch (error) {
            console.error('Registration error:', error);
            return { success: false, error: error.message };
        }
    }
    
    /**
     * Login user
     */
    async login(email, password) {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/login`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    email,
                    password,
                    device_name: this.getDeviceName(),
                    device_type: this.getDeviceType()
                })
            });
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || 'Login failed');
            }
            
            // Save tokens
            this.saveAuth(data.access_token, data.refresh_token);
            
            // Fetch user profile
            await this.fetchProfile();
            
            return { success: true, user: this.user };
        } catch (error) {
            console.error('Login error:', error);
            return { success: false, error: error.message };
        }
    }
    
    /**
     * Logout user
     */
    async logout() {
        try {
            if (this.refreshToken) {
                await fetch(`${this.apiEndpoint}/api/auth/logout`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        ...this.getAuthHeader()
                    },
                    body: JSON.stringify({
                        refresh_token: this.refreshToken
                    })
                });
            }
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            this.clearAuth();
        }
        
        return { success: true };
    }
    
    /**
     * Refresh access token
     */
    async refreshAccessToken() {
        if (!this.refreshToken) {
            return false;
        }
        
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/refresh`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    refresh_token: this.refreshToken
                })
            });
            
            if (!response.ok) {
                throw new Error('Token refresh failed');
            }
            
            const data = await response.json();
            this.saveAuth(data.access_token, data.refresh_token, this.user);
            
            return true;
        } catch (error) {
            console.error('Token refresh error:', error);
            this.clearAuth();
            return false;
        }
    }
    
    /**
     * Fetch user profile
     */
    async fetchProfile() {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/me`, {
                headers: {
                    ...this.getAuthHeader()
                }
            });
            
            if (!response.ok) {
                throw new Error('Failed to fetch profile');
            }
            
            this.user = await response.json();
            localStorage.setItem('user', JSON.stringify(this.user));
            
            return this.user;
        } catch (error) {
            console.error('Profile fetch error:', error);
            return null;
        }
    }
    
    /**
     * Update user profile
     */
    async updateProfile(data) {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/me`, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    ...this.getAuthHeader()
                },
                body: JSON.stringify(data)
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Update failed');
            }
            
            this.user = await response.json();
            localStorage.setItem('user', JSON.stringify(this.user));
            
            return { success: true, user: this.user };
        } catch (error) {
            console.error('Profile update error:', error);
            return { success: false, error: error.message };
        }
    }
    
    /**
     * Get subscription details
     */
    async getSubscription() {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/subscription`, {
                headers: {
                    ...this.getAuthHeader()
                }
            });
            
            if (!response.ok) {
                throw new Error('Failed to fetch subscription');
            }
            
            return await response.json();
        } catch (error) {
            console.error('Subscription fetch error:', error);
            return null;
        }
    }
    
    /**
     * Update subscription tier
     */
    async updateSubscription(tier) {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/subscription`, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    ...this.getAuthHeader()
                },
                body: JSON.stringify({ tier })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Update failed');
            }
            
            return { success: true, subscription: await response.json() };
        } catch (error) {
            console.error('Subscription update error:', error);
            return { success: false, error: error.message };
        }
    }
    
    /**
     * Request password reset
     */
    async requestPasswordReset(email) {
        try {
            const response = await fetch(`${this.apiEndpoint}/api/auth/password-reset`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ email })
            });
            
            return { success: true };
        } catch (error) {
            console.error('Password reset request error:', error);
            return { success: false, error: error.message };
        }
    }
    
    /**
     * Setup automatic token refresh
     */
    setupTokenRefresh() {
        // Refresh token every 25 minutes (before 30 min expiry)
        setInterval(async () => {
            if (this.isAuthenticated()) {
                await this.refreshAccessToken();
            }
        }, 25 * 60 * 1000);
    }
    
    /**
     * Get device name
     */
    getDeviceName() {
        const ua = navigator.userAgent;
        if (ua.includes('Chrome')) return 'Chrome Browser';
        if (ua.includes('Firefox')) return 'Firefox Browser';
        if (ua.includes('Safari')) return 'Safari Browser';
        if (ua.includes('Edge')) return 'Edge Browser';
        return 'Web Browser';
    }
    
    /**
     * Get device type
     */
    getDeviceType() {
        const ua = navigator.userAgent;
        if (/Mobile|Android|iPhone|iPad/i.test(ua)) return 'mobile';
        if (/Tablet|iPad/i.test(ua)) return 'tablet';
        return 'web';
    }
}

// Global auth manager instance
const authManager = new AuthManager();


/**
 * Auth Modal Controller
 */
class AuthModal {
    constructor() {
        this.modal = null;
        this.currentView = 'login'; // 'login', 'register', 'forgot-password'
        this.createModal();
    }
    
    createModal() {
        // Create modal HTML
        const modalHTML = `
            <div id="auth-modal" class="auth-modal">
                <div class="auth-modal-overlay"></div>
                <div class="auth-modal-container">
                    <button class="auth-modal-close" aria-label="Close">
                        <i class="fas fa-times"></i>
                    </button>
                    
                    <div class="auth-modal-content">
                        <!-- Login Form -->
                        <div id="login-form" class="auth-form">
                            <div class="auth-header">
                                <div class="auth-logo">
                                    <i class="fas fa-play-circle"></i>
                                    <span>StreamFlow</span>
                                </div>
                                <h2>Welcome Back</h2>
                                <p>Sign in to continue watching</p>
                            </div>
                            
                            <form id="login-form-element">
                                <div class="form-group">
                                    <label for="login-email">Email</label>
                                    <input type="email" id="login-email" placeholder="Enter your email" required>
                                </div>
                                <div class="form-group">
                                    <label for="login-password">Password</label>
                                    <input type="password" id="login-password" placeholder="Enter your password" required>
                                </div>
                                <div class="form-options">
                                    <label class="checkbox-label">
                                        <input type="checkbox" id="remember-me">
                                        <span>Remember me</span>
                                    </label>
                                    <a href="#" id="forgot-password-link">Forgot password?</a>
                                </div>
                                <button type="submit" class="btn btn-primary btn-full">
                                    <span class="btn-text">Sign In</span>
                                    <span class="btn-loader" style="display: none;">
                                        <i class="fas fa-spinner fa-spin"></i>
                                    </span>
                                </button>
                            </form>
                            
                            <div class="auth-divider">
                                <span>or</span>
                            </div>
                            
                            <div class="social-login">
                                <button class="btn btn-social btn-google">
                                    <i class="fab fa-google"></i>
                                    <span>Continue with Google</span>
                                </button>
                            </div>
                            
                            <p class="auth-switch">
                                Don't have an account? <a href="#" id="show-register">Sign up</a>
                            </p>
                        </div>
                        
                        <!-- Register Form -->
                        <div id="register-form" class="auth-form" style="display: none;">
                            <div class="auth-header">
                                <div class="auth-logo">
                                    <i class="fas fa-play-circle"></i>
                                    <span>StreamFlow</span>
                                </div>
                                <h2>Create Account</h2>
                                <p>Start your free trial today</p>
                            </div>
                            
                            <form id="register-form-element">
                                <div class="form-group">
                                    <label for="register-name">Full Name</label>
                                    <input type="text" id="register-name" placeholder="Enter your full name">
                                </div>
                                <div class="form-group">
                                    <label for="register-email">Email</label>
                                    <input type="email" id="register-email" placeholder="Enter your email" required>
                                </div>
                                <div class="form-group">
                                    <label for="register-password">Password</label>
                                    <input type="password" id="register-password" placeholder="Create a password" required minlength="8">
                                    <small class="password-hint">Must be at least 8 characters with uppercase, lowercase, and number</small>
                                </div>
                                <div class="form-group">
                                    <label for="register-confirm">Confirm Password</label>
                                    <input type="password" id="register-confirm" placeholder="Confirm your password" required>
                                </div>
                                <div class="form-options">
                                    <label class="checkbox-label">
                                        <input type="checkbox" id="terms-agree" required>
                                        <span>I agree to the <a href="#">Terms of Service</a> and <a href="#">Privacy Policy</a></span>
                                    </label>
                                </div>
                                <button type="submit" class="btn btn-primary btn-full">
                                    <span class="btn-text">Create Account</span>
                                    <span class="btn-loader" style="display: none;">
                                        <i class="fas fa-spinner fa-spin"></i>
                                    </span>
                                </button>
                            </form>
                            
                            <p class="auth-switch">
                                Already have an account? <a href="#" id="show-login">Sign in</a>
                            </p>
                        </div>
                        
                        <!-- Forgot Password Form -->
                        <div id="forgot-form" class="auth-form" style="display: none;">
                            <div class="auth-header">
                                <div class="auth-logo">
                                    <i class="fas fa-play-circle"></i>
                                    <span>StreamFlow</span>
                                </div>
                                <h2>Reset Password</h2>
                                <p>Enter your email to receive reset instructions</p>
                            </div>
                            
                            <form id="forgot-form-element">
                                <div class="form-group">
                                    <label for="forgot-email">Email</label>
                                    <input type="email" id="forgot-email" placeholder="Enter your email" required>
                                </div>
                                <button type="submit" class="btn btn-primary btn-full">
                                    <span class="btn-text">Send Reset Link</span>
                                    <span class="btn-loader" style="display: none;">
                                        <i class="fas fa-spinner fa-spin"></i>
                                    </span>
                                </button>
                            </form>
                            
                            <p class="auth-switch">
                                Remember your password? <a href="#" id="show-login-from-forgot">Sign in</a>
                            </p>
                        </div>
                        
                        <!-- Error/Success Messages -->
                        <div id="auth-message" class="auth-message" style="display: none;"></div>
                    </div>
                </div>
            </div>
        `;
        
        // Insert modal into DOM
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        this.modal = document.getElementById('auth-modal');
        
        // Setup event listeners
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Close modal
        this.modal.querySelector('.auth-modal-close').addEventListener('click', () => this.close());
        this.modal.querySelector('.auth-modal-overlay').addEventListener('click', () => this.close());
        
        // Switch between forms
        document.getElementById('show-register').addEventListener('click', (e) => {
            e.preventDefault();
            this.showForm('register');
        });
        
        document.getElementById('show-login').addEventListener('click', (e) => {
            e.preventDefault();
            this.showForm('login');
        });
        
        document.getElementById('show-login-from-forgot').addEventListener('click', (e) => {
            e.preventDefault();
            this.showForm('login');
        });
        
        document.getElementById('forgot-password-link').addEventListener('click', (e) => {
            e.preventDefault();
            this.showForm('forgot-password');
        });
        
        // Form submissions
        document.getElementById('login-form-element').addEventListener('submit', (e) => this.handleLogin(e));
        document.getElementById('register-form-element').addEventListener('submit', (e) => this.handleRegister(e));
        document.getElementById('forgot-form-element').addEventListener('submit', (e) => this.handleForgotPassword(e));
        
        // Close on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.modal.classList.contains('active')) {
                this.close();
            }
        });
    }
    
    showForm(form) {
        this.currentView = form;
        
        // Hide all forms
        document.getElementById('login-form').style.display = 'none';
        document.getElementById('register-form').style.display = 'none';
        document.getElementById('forgot-form').style.display = 'none';
        
        // Show selected form
        if (form === 'login') {
            document.getElementById('login-form').style.display = 'block';
        } else if (form === 'register') {
            document.getElementById('register-form').style.display = 'block';
        } else if (form === 'forgot-password') {
            document.getElementById('forgot-form').style.display = 'block';
        }
        
        // Clear message
        this.hideMessage();
    }
    
    open(form = 'login') {
        this.showForm(form);
        this.modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
    
    close() {
        this.modal.classList.remove('active');
        document.body.style.overflow = '';
        this.hideMessage();
    }
    
    showMessage(message, type = 'error') {
        const messageEl = document.getElementById('auth-message');
        messageEl.textContent = message;
        messageEl.className = `auth-message ${type}`;
        messageEl.style.display = 'block';
    }
    
    hideMessage() {
        document.getElementById('auth-message').style.display = 'none';
    }
    
    setLoading(formId, loading) {
        const form = document.getElementById(formId);
        const btn = form.querySelector('button[type="submit"]');
        const btnText = btn.querySelector('.btn-text');
        const btnLoader = btn.querySelector('.btn-loader');
        
        if (loading) {
            btn.disabled = true;
            btnText.style.display = 'none';
            btnLoader.style.display = 'inline-block';
        } else {
            btn.disabled = false;
            btnText.style.display = 'inline';
            btnLoader.style.display = 'none';
        }
    }
    
    async handleLogin(e) {
        e.preventDefault();
        this.hideMessage();
        
        const email = document.getElementById('login-email').value;
        const password = document.getElementById('login-password').value;
        
        this.setLoading('login-form-element', true);
        
        const result = await authManager.login(email, password);
        
        this.setLoading('login-form-element', false);
        
        if (result.success) {
            this.showMessage('Login successful!', 'success');
            setTimeout(() => {
                this.close();
                window.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: result.user } }));
            }, 1000);
        } else {
            this.showMessage(result.error);
        }
    }
    
    async handleRegister(e) {
        e.preventDefault();
        this.hideMessage();
        
        const name = document.getElementById('register-name').value;
        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        const confirm = document.getElementById('register-confirm').value;
        
        if (password !== confirm) {
            this.showMessage('Passwords do not match');
            return;
        }
        
        this.setLoading('register-form-element', true);
        
        const result = await authManager.register(email, password, name);
        
        this.setLoading('register-form-element', false);
        
        if (result.success) {
            this.showMessage('Account created successfully!', 'success');
            setTimeout(() => {
                this.close();
                window.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: result.user } }));
            }, 1000);
        } else {
            this.showMessage(result.error);
        }
    }
    
    async handleForgotPassword(e) {
        e.preventDefault();
        this.hideMessage();
        
        const email = document.getElementById('forgot-email').value;
        
        this.setLoading('forgot-form-element', true);
        
        const result = await authManager.requestPasswordReset(email);
        
        this.setLoading('forgot-form-element', false);
        
        this.showMessage('If an account exists with this email, a reset link has been sent.', 'success');
    }
}

// Create global auth modal instance
const authModal = new AuthModal();
