/**
 * Careers Page JavaScript
 */

// Department filtering
document.addEventListener('DOMContentLoaded', () => {
    // Initialize filter buttons
    const filterButtons = document.querySelectorAll('.filter-btn');
    const jobCards = document.querySelectorAll('.job-card');
    const noJobsMessage = document.getElementById('noJobsMessage');

    filterButtons.forEach(button => {
        button.addEventListener('click', () => {
            const department = button.dataset.department;
            
            // Update active button
            filterButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');
            
            // Filter jobs
            let visibleCount = 0;
            jobCards.forEach(card => {
                if (department === 'all' || card.dataset.department === department) {
                    card.style.display = 'block';
                    visibleCount++;
                } else {
                    card.style.display = 'none';
                }
            });

            // Show/hide no jobs message
            if (visibleCount === 0) {
                noJobsMessage.style.display = 'block';
            } else {
                noJobsMessage.style.display = 'none';
            }
        });
    });

    // Application form handling
    const applicationForm = document.getElementById('applicationForm');
    if (applicationForm) {
        applicationForm.addEventListener('submit', handleApplicationSubmit);
    }

    // Initialize auth
    initAuth();
});

/**
 * Open application modal for a specific job
 */
function applyForJob(jobTitle) {
    const modal = document.getElementById('applicationModal');
    const modalJobTitle = document.getElementById('modalJobTitle');
    
    modalJobTitle.textContent = jobTitle;
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

/**
 * Close application modal
 */
function closeApplicationModal() {
    const modal = document.getElementById('applicationModal');
    modal.classList.remove('active');
    document.body.style.overflow = 'auto';
    
    // Reset form
    const form = document.getElementById('applicationForm');
    if (form) {
        form.reset();
    }
}

/**
 * Handle application form submission
 */
async function handleApplicationSubmit(event) {
    event.preventDefault();
    
    const form = event.target;
    const submitButton = form.querySelector('button[type="submit"]');
    const originalText = submitButton.textContent;
    
    try {
        submitButton.disabled = true;
        submitButton.textContent = 'Submitting...';
        
        // Get form data
        const formData = new FormData(form);
        const jobTitle = document.getElementById('modalJobTitle').textContent;
        
        // In a real application, you would send this to your backend
        // For now, we'll simulate a successful submission
        await new Promise(resolve => setTimeout(resolve, 1500));
        
        // Show success message
        alert(`Thank you for applying for the ${jobTitle} position! We'll review your application and get back to you soon.`);
        
        // Close modal
        closeApplicationModal();
        
    } catch (error) {
        console.error('Error submitting application:', error);
        alert('There was an error submitting your application. Please try again.');
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = originalText;
    }
}

/**
 * Initialize authentication for nav buttons
 */
function initAuth() {
    const navSignInBtn = document.getElementById('navSignInBtn');
    const navStartTrialBtn = document.getElementById('navStartTrialBtn');
    
    if (navSignInBtn) {
        navSignInBtn.addEventListener('click', () => {
            if (typeof authManager !== 'undefined') {
                authManager.showLogin();
            } else {
                window.location.href = '/?action=signin';
            }
        });
    }
    
    if (navStartTrialBtn) {
        navStartTrialBtn.addEventListener('click', () => {
            if (typeof authManager !== 'undefined') {
                authManager.showRegister();
            } else {
                window.location.href = '/?action=signup';
            }
        });
    }
}

// Close modal when clicking outside
document.addEventListener('click', (event) => {
    const modal = document.getElementById('applicationModal');
    if (event.target === modal) {
        closeApplicationModal();
    }
});

// Close modal with Escape key
document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
        closeApplicationModal();
    }
});
