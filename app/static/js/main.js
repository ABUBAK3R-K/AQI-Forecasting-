// Main JavaScript file for Air Quality Forecasting System

// Global variables
let aqiData = null;
let updateInterval = null;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

// Initialize the application
function initializeApp() {
    // Add fade-in animation to cards
    addFadeInAnimation();
    
    // Initialize tooltips if Bootstrap is available
    if (typeof bootstrap !== 'undefined') {
        var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
    
    // Auto-refresh AQI data every 5 minutes
    if (window.location.pathname.includes('dashboard') || window.location.pathname === '/') {
        startAutoRefresh();
    }
}

// Add fade-in animation to elements
function addFadeInAnimation() {
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            card.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
}

// Start auto-refresh for AQI data
function startAutoRefresh() {
    updateInterval = setInterval(() => {
        refreshAQIData();
    }, 5 * 60 * 1000); // 5 minutes
}

// Stop auto-refresh
function stopAutoRefresh() {
    if (updateInterval) {
        clearInterval(updateInterval);
        updateInterval = null;
    }
}

// Refresh AQI data
function refreshAQIData() {
    fetch('/predict')
        .then(response => response.json())
        .then(data => {
            aqiData = data;
            updateAQIDisplays(data);
        })
        .catch(error => {
            console.error('Error refreshing AQI data:', error);
        });
}

// Update AQI displays across the application
function updateAQIDisplays(data) {
    // Update any elements with AQI data
    const aqiElements = document.querySelectorAll('[data-aqi]');
    aqiElements.forEach(element => {
        const aqiType = element.getAttribute('data-aqi');
        const aqiValue = aqiType === '24h' ? data.aqi_24h : data.aqi_48h;
        element.textContent = Math.round(aqiValue);
        element.className = element.className.replace(/text-\w+/, getAQIColorClass(aqiValue));
    });
}

// Get AQI color class based on value
function getAQIColorClass(aqi) {
    if (aqi >= 300) return 'text-danger';
    if (aqi >= 200) return 'text-danger';
    if (aqi >= 150) return 'text-warning';
    if (aqi >= 100) return 'text-warning';
    return 'text-success';
}

// Get AQI label based on value
function getAQILabel(aqi) {
    if (aqi >= 300) return 'Hazardous';
    if (aqi >= 200) return 'Very Unhealthy';
    if (aqi >= 150) return 'Unhealthy';
    if (aqi >= 100) return 'Unhealthy for Sensitive Groups';
    return 'Good';
}

// Format phone number
function formatPhoneNumber(phone) {
    if (!phone) return 'N/A';
    // Basic phone formatting - can be enhanced
    return phone.replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
}

// Show notification
function showNotification(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Insert at the top of the main container
    const mainContainer = document.querySelector('main.container');
    if (mainContainer) {
        mainContainer.insertBefore(alertDiv, mainContainer.firstChild);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}

// Validate email format
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

// Validate phone number format
function validatePhone(phone) {
    const re = /^\+?[\d\s\-\(\)]+$/;
    return re.test(phone) && phone.replace(/\D/g, '').length >= 10;
}

// Format date for display
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Copy text to clipboard
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showNotification('Copied to clipboard!', 'success');
    }).catch(err => {
        console.error('Failed to copy: ', err);
        showNotification('Failed to copy to clipboard', 'danger');
    });
}

// Export data as CSV
function exportToCSV(data, filename) {
    const csvContent = "data:text/csv;charset=utf-8," + data;
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// Debounce function for search inputs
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

// Loading state management
function setLoadingState(element, isLoading) {
    if (isLoading) {
        element.innerHTML = '<div class="spinner-border spinner-border-sm" role="status"><span class="visually-hidden">Loading...</span></div>';
        element.disabled = true;
    } else {
        element.disabled = false;
    }
}

// Error handling
function handleError(error, context = '') {
    console.error(`Error ${context}:`, error);
    showNotification(`An error occurred ${context}. Please try again.`, 'danger');
}

// Success handling
function handleSuccess(message) {
    showNotification(message, 'success');
}

// Check if user is online
function isOnline() {
    return navigator.onLine;
}

// Handle offline/online events
window.addEventListener('online', () => {
    showNotification('Connection restored!', 'success');
});

window.addEventListener('offline', () => {
    showNotification('You are currently offline. Some features may not work.', 'warning');
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopAutoRefresh();
});

// Utility function to get CSRF token
function getCSRFToken() {
    const token = document.querySelector('meta[name=csrf-token]');
    return token ? token.getAttribute('content') : '';
}

// Make functions available globally
window.AQIApp = {
    refreshAQIData,
    showNotification,
    validateEmail,
    validatePhone,
    formatDate,
    copyToClipboard,
    exportToCSV,
    debounce,
    setLoadingState,
    handleError,
    handleSuccess,
    getAQIColorClass,
    getAQILabel
};
