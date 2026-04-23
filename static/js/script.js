document.addEventListener('DOMContentLoaded', function() {
    const ssoBtn = document.getElementById('sso-btn');
    const bioBtn = document.getElementById('bio-btn');

    if (ssoBtn) {
        ssoBtn.addEventListener('click', function(e) {
            e.preventDefault();
            // Redirect to SSO login view (optional)
            window.location.href = '/sso-login/';
        });
    }

    if (bioBtn) {
        bioBtn.addEventListener('click', function(e) {
            e.preventDefault();
            alert('Biometric authentication demo.');
        });
    }
});