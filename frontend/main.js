/**
 * StreamFlow Website Main JavaScript
 */

document.addEventListener('DOMContentLoaded', () => {
    // Initialize Authentication UI
    initAuthUI();
    
    // FAQ Accordion
    initFaqAccordion();
    
    // Smooth Scrolling for Navigation
    initSmoothScroll();
    
    // Navbar Scroll Effect
    initNavbarScroll();
    
    // Mobile Menu Toggle
    initMobileMenu();
    
    // Form Handling
    initContactForm();
    
    // Animation on Scroll
    initScrollAnimations();
});

/**
 * Initialize Authentication UI
 */
function initAuthUI() {
    const signInBtn = document.querySelector('.nav-buttons .btn-outline');
    const signUpBtn = document.querySelector('.nav-buttons .btn-primary');
    const navButtons = document.querySelector('.nav-buttons');
    
    // Hook up sign in button
    if (signInBtn) {
        signInBtn.addEventListener('click', (e) => {
            e.preventDefault();
            authModal.open('login');
        });
    }
    
    // Hook up sign up button
    if (signUpBtn) {
        signUpBtn.addEventListener('click', (e) => {
            e.preventDefault();
            authModal.open('register');
        });
    }
    
    // Listen for auth state changes
    window.addEventListener('auth-changed', (e) => {
        updateUIForAuthState(e.detail.user);
    });
    
    // Check initial auth state
    if (authManager.isAuthenticated()) {
        authManager.fetchProfile().then(user => {
            if (user) {
                updateUIForAuthState(user);
            }
        });
    }
    
    /**
     * Update UI based on auth state
     */
    function updateUIForAuthState(user) {
        if (!user) return;
        
        // Replace nav buttons with user menu
        navButtons.innerHTML = `
            <div class="user-menu">
                <button class="user-avatar-btn" id="user-avatar-btn">
                    ${user.full_name ? user.full_name.charAt(0).toUpperCase() : user.email.charAt(0).toUpperCase()}
                </button>
                <div class="user-dropdown" id="user-dropdown">
                    <div class="user-dropdown-header">
                        <span class="user-name">${user.full_name || 'User'}</span>
                        <span class="user-email">${user.email}</span>
                    </div>
                    <a href="#" class="user-dropdown-item" id="profile-link">
                        <i class="fas fa-user"></i>
                        <span>My Profile</span>
                    </a>
                    <a href="#" class="user-dropdown-item" id="subscription-link">
                        <i class="fas fa-crown"></i>
                        <span>Subscription</span>
                    </a>
                    <a href="#" class="user-dropdown-item" id="settings-link">
                        <i class="fas fa-cog"></i>
                        <span>Settings</span>
                    </a>
                    <div class="user-dropdown-divider"></div>
                    <button class="user-dropdown-item" id="logout-btn">
                        <i class="fas fa-sign-out-alt"></i>
                        <span>Log Out</span>
                    </button>
                </div>
            </div>
        `;
        
        // Setup user menu interactions
        setupUserMenu();
    }
    
    /**
     * Setup user menu dropdown
     */
    function setupUserMenu() {
        const avatarBtn = document.getElementById('user-avatar-btn');
        const dropdown = document.getElementById('user-dropdown');
        const logoutBtn = document.getElementById('logout-btn');
        
        if (avatarBtn && dropdown) {
            // Toggle dropdown
            avatarBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                dropdown.classList.toggle('active');
            });
            
            // Close dropdown when clicking outside
            document.addEventListener('click', (e) => {
                if (!dropdown.contains(e.target) && e.target !== avatarBtn) {
                    dropdown.classList.remove('active');
                }
            });
        }
        
        if (logoutBtn) {
            logoutBtn.addEventListener('click', async (e) => {
                e.preventDefault();
                await authManager.logout();
                // Reload page to reset UI
                window.location.reload();
            });
        }
        
        // Profile link
        const profileLink = document.getElementById('profile-link');
        if (profileLink) {
            profileLink.addEventListener('click', (e) => {
                e.preventDefault();
                // TODO: Navigate to profile page or show profile modal
                alert('Profile page coming soon!');
            });
        }
        
        // Subscription link
        const subscriptionLink = document.getElementById('subscription-link');
        if (subscriptionLink) {
            subscriptionLink.addEventListener('click', (e) => {
                e.preventDefault();
                // TODO: Navigate to subscription page or show subscription modal
                alert('Subscription management coming soon!');
            });
        }
        
        // Settings link
        const settingsLink = document.getElementById('settings-link');
        if (settingsLink) {
            settingsLink.addEventListener('click', (e) => {
                e.preventDefault();
                // TODO: Navigate to settings page or show settings modal
                alert('Settings coming soon!');
            });
        }
    }
}


/**
 * FAQ Accordion Functionality
 */
function initFaqAccordion() {
    const faqItems = document.querySelectorAll('.faq-item');
    
    faqItems.forEach(item => {
        const question = item.querySelector('.faq-question');
        
        question.addEventListener('click', () => {
            // Close other open items
            faqItems.forEach(otherItem => {
                if (otherItem !== item && otherItem.classList.contains('active')) {
                    otherItem.classList.remove('active');
                }
            });
            
            // Toggle current item
            item.classList.toggle('active');
        });
    });
}

/**
 * Smooth Scrolling for Anchor Links
 */
function initSmoothScroll() {
    const navLinks = document.querySelectorAll('a[href^="#"]');
    
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const targetId = link.getAttribute('href');
            const targetElement = document.querySelector(targetId);
            
            if (targetElement) {
                const navHeight = document.querySelector('.navbar').offsetHeight;
                const targetPosition = targetElement.offsetTop - navHeight - 20;
                
                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
                
                // Close mobile menu if open
                const navLinks = document.querySelector('.nav-links');
                if (navLinks.classList.contains('active')) {
                    navLinks.classList.remove('active');
                }
            }
        });
    });
}

/**
 * Navbar Background on Scroll
 */
function initNavbarScroll() {
    const navbar = document.querySelector('.navbar');
    
    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            navbar.style.background = 'rgba(15, 15, 26, 0.98)';
            navbar.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.3)';
        } else {
            navbar.style.background = 'rgba(15, 15, 26, 0.9)';
            navbar.style.boxShadow = 'none';
        }
    });
}

/**
 * Mobile Menu Toggle
 */
function initMobileMenu() {
    const menuBtn = document.querySelector('.mobile-menu-btn');
    const navLinks = document.querySelector('.nav-links');
    const navButtons = document.querySelector('.nav-buttons');
    
    if (menuBtn) {
        menuBtn.addEventListener('click', () => {
            // Create mobile menu if it doesn't exist
            let mobileMenu = document.querySelector('.mobile-menu');
            
            if (!mobileMenu) {
                mobileMenu = document.createElement('div');
                mobileMenu.className = 'mobile-menu';
                mobileMenu.innerHTML = `
                    <div class="mobile-menu-content">
                        ${navLinks.innerHTML}
                        <div class="mobile-menu-buttons">
                            ${navButtons.innerHTML}
                        </div>
                    </div>
                `;
                document.body.appendChild(mobileMenu);
                
                // Add styles dynamically
                const style = document.createElement('style');
                style.textContent = `
                    .mobile-menu {
                        position: fixed;
                        top: 70px;
                        left: 0;
                        right: 0;
                        bottom: 0;
                        background: var(--bg-dark);
                        z-index: 999;
                        padding: 24px;
                        display: none;
                    }
                    .mobile-menu.active {
                        display: block;
                    }
                    .mobile-menu-content {
                        display: flex;
                        flex-direction: column;
                        gap: 16px;
                    }
                    .mobile-menu a {
                        display: block;
                        padding: 16px;
                        color: var(--text-primary);
                        font-size: 18px;
                        border-bottom: 1px solid var(--border-color);
                    }
                    .mobile-menu-buttons {
                        display: flex;
                        flex-direction: column;
                        gap: 12px;
                        margin-top: 16px;
                    }
                    .mobile-menu-buttons .btn {
                        width: 100%;
                        justify-content: center;
                    }
                `;
                document.head.appendChild(style);
            }
            
            mobileMenu.classList.toggle('active');
            menuBtn.innerHTML = mobileMenu.classList.contains('active') 
                ? '<i class="fas fa-times"></i>' 
                : '<i class="fas fa-bars"></i>';
        });
    }
}

/**
 * Contact Form Handling
 */
function initContactForm() {
    const contactForm = document.querySelector('.contact-form');
    
    if (contactForm) {
        contactForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const submitBtn = contactForm.querySelector('button[type="submit"]');
            const originalText = submitBtn.textContent;
            
            // Show loading state
            submitBtn.textContent = 'Sending...';
            submitBtn.disabled = true;
            
            // Simulate form submission (replace with actual API call)
            await new Promise(resolve => setTimeout(resolve, 1500));
            
            // Show success message
            submitBtn.textContent = 'Message Sent!';
            submitBtn.style.background = 'var(--success-color)';
            
            // Reset form
            contactForm.reset();
            
            // Reset button after delay
            setTimeout(() => {
                submitBtn.textContent = originalText;
                submitBtn.style.background = '';
                submitBtn.disabled = false;
            }, 3000);
        });
    }
}

/**
 * Scroll Animations using Intersection Observer
 */
function initScrollAnimations() {
    const animatedElements = document.querySelectorAll(
        '.feature-card, .pricing-card, .faq-item, .contact-item'
    );
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    });
    
    animatedElements.forEach(element => {
        element.style.opacity = '0';
        element.style.transform = 'translateY(30px)';
        element.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(element);
    });
}

/**
 * Utility: Debounce function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}
