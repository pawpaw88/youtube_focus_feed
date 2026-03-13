/**
 * First-run setup wizard
 */

class SetupWizard {
  constructor() {
    this.currentStep = 1;
    this.setupScreen = DOM.get('#setup-screen');
    this.initializeEvents();
  }
  
  initializeEvents() {
    // Save credentials
    DOM.on(DOM.get('#save-credentials-btn'), 'click', () => this.saveCredentials());
    
    // Connect YouTube
    DOM.on(DOM.get('#connect-youtube-btn'), 'click', () => this.connectYouTube());
    
    // Complete setup
    DOM.on(DOM.get('#complete-setup-btn'), 'click', () => this.completeSetup());
    
    // Handle OAuth callback if present in URL
    this.handleOAuthCallback();
  }
  
  async checkSetupStatus() {
    try {
      const status = await API.getSetupStatus();
      
      if (status.setup_completed) {
        this.hideSetupScreen();
        return false;
      }
      
      this.showSetupScreen();
      
      if (!status.credentials_configured) {
        this.showStep(1);
      } else if (!status.subscriptions_synced) {
        this.showStep(2);
      } else {
        this.showStep(4);
      }
      
      return true;
    } catch (error) {
      console.error('Failed to check setup status:', error);
      this.showSetupScreen();
      this.showStep(1);
      return true;
    }
  }
  
  showSetupScreen() {
    DOM.show(this.setupScreen);
    DOM.hide(DOM.get('#video-grid-container'));
    DOM.hide(DOM.get('#filter-bar'));
  }
  
  hideSetupScreen() {
    DOM.hide(this.setupScreen);
    DOM.show(DOM.get('#video-grid-container'));
    DOM.show(DOM.get('#filter-bar'));
  }
  
  showStep(stepNumber) {
    // Hide all steps
    for (let i = 1; i <= 4; i++) {
      DOM.hide(DOM.get(`#setup-step-${i}`));
    }
    
    // Show current step
    DOM.show(DOM.get(`#setup-step-${stepNumber}`));
    this.currentStep = stepNumber;
  }
  
  async saveCredentials() {
    const clientId = DOM.get('#client-id').value.trim();
    const clientSecret = DOM.get('#client-secret').value.trim();
    
    if (!clientId || !clientSecret) {
      alert('Please enter both Client ID and Client Secret');
      return;
    }
    
    try {
      DOM.setLoading(DOM.get('#save-credentials-btn'));
      
      await API.saveCredentials(clientId, clientSecret);
      this.showStep(2);
    } catch (error) {
      console.error('Failed to save credentials:', error);
      alert('Failed to save credentials: ' + (error.message || 'Unknown error'));
    } finally {
      DOM.setLoading(DOM.get('#save-credentials-btn'), false);
    }
  }
  
  async connectYouTube() {
    try {
      DOM.setLoading(DOM.get('#connect-youtube-btn'));
      
      const response = await API.getAuthUrl();
      
      // Open auth URL in new window
      const authWindow = window.open(
        response.auth_url,
        'youtube_auth',
        'width=600,height=700,scrollbars=yes,resizable=yes'
      );
      
      // Show step 3 (waiting for auth)
      this.showStep(3);
      
      // Poll for auth completion
      this.pollAuthCompletion(authWindow);
    } catch (error) {
      console.error('Failed to start OAuth:', error);
      alert('Failed to start YouTube authorization: ' + error.message);
      DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
    }
  }
  
  pollAuthCompletion(authWindow) {
    // Listen for messages from the OAuth popup
    const messageListener = (event) => {
      // Verify origin is from our own app
      if (event.origin !== window.location.origin) {
        return;
      }
      
      if (event.data.type === 'auth_success') {
        // OAuth successful
        try { authWindow.close(); } catch (e) { /* ignore */ }
        window.removeEventListener('message', messageListener);
        this.handleAuthSuccess();
        return;
      } else if (event.data.type === 'auth_error') {
        // OAuth failed
        try { authWindow.close(); } catch (e) { /* ignore */ }
        window.removeEventListener('message', messageListener);
        this.handleAuthError(event.data.error || 'Unknown error');
        return;
      }
    };
    
    window.addEventListener('message', messageListener);
    
    // Since we can't reliably check window.closed due to CORS policy,
    // we'll poll the setup status periodically and assume completion after timeout
    let pollCount = 0;
    const maxPolls = 300; // 5 minutes (300 * 1000ms)
    
    const pollInterval = setInterval(async () => {
      pollCount++;
      
      try {
        const status = await API.getSetupStatus();
        if (status.credentials_configured) {
          // OAuth successful - proceed with subscription sync
          console.log('OAuth detected as successful, proceeding with sync');
          clearInterval(pollInterval);
          window.removeEventListener('message', messageListener);
          try { authWindow.close(); } catch (e) { /* ignore */ }
          this.handleAuthSuccess();
          return;
        }
      } catch (error) {
        console.error('Error checking auth status:', error);
      }
      
      // Timeout after max polls
      if (pollCount >= maxPolls) {
        console.log('OAuth polling timeout, reverting to step 2');
        clearInterval(pollInterval);
        window.removeEventListener('message', messageListener);
        try { authWindow.close(); } catch (e) { /* ignore */ }
        this.showStep(2);
        DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
      }
    }, 1000);
  }
  
  async handleAuthSuccess() {
    try {
      DOM.get('#sync-status').textContent = 'Syncing subscriptions...';
      
      const syncResult = await API.syncSubscriptions();
      
      DOM.get('#sync-status').textContent = 'Fetching latest videos...';
      
      // Trigger initial refresh
      await API.refresh();
      
      // Show completion
      const message = `Setup complete! Found ${syncResult.updated_count} subscriptions.`;
      DOM.get('#setup-complete-message').textContent = message;
      
      this.showStep(4);
    } catch (error) {
      console.error('Post-OAuth setup failed:', error);
      alert('Setup failed after authorization: ' + (error.message || 'Unknown error'));
      this.showStep(2);
      DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
    }
  }
  
  handleAuthError(errorMessage) {
    console.error('OAuth failed:', errorMessage);
    alert('YouTube authorization failed: ' + errorMessage);
    this.showStep(2);
    DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
  }
  
  async handleAuthCode(code) {
    try {
      DOM.get('#sync-status').textContent = 'Completing authorization...';
      
      await API.oauthCallback(code);
      
      DOM.get('#sync-status').textContent = 'Syncing subscriptions...';
      
      const syncResult = await API.syncSubscriptions();
      
      DOM.get('#sync-status').textContent = 'Fetching latest videos...';
      
      // Trigger initial refresh
      await API.refresh();
      
      // Show completion
      const message = `Setup complete! Found ${syncResult.updated_count} subscriptions.`;
      DOM.get('#setup-complete-message').textContent = message;
      
      this.showStep(4);
    } catch (error) {
      console.error('OAuth completion failed:', error);
      alert('Authorization failed: ' + (error.message || 'Unknown error'));
      this.showStep(2);
      DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
    }
  }
  
  async checkAuthStatus() {
    try {
      const status = await API.getSetupStatus();
      if (status.credentials_configured && status.subscriptions_synced) {
        const message = 'Authorization completed successfully!';
        DOM.get('#setup-complete-message').textContent = message;
        this.showStep(4);
      } else {
        this.showStep(2);
        DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
      }
    } catch (error) {
      this.showStep(2);
      DOM.setLoading(DOM.get('#connect-youtube-btn'), false);
    }
  }
  
  handleOAuthCallback() {
    const urlParams = new URLSearchParams(window.location.search);
    const code = urlParams.get('code');
    
    if (code) {
      // Clean up URL
      window.history.replaceState({}, document.title, window.location.pathname);
      
      // Handle the auth code
      this.handleAuthCode(code);
    }
  }
  
  async completeSetup() {
    try {
      DOM.setLoading(DOM.get('#complete-setup-btn'));
      
      await API.completeSetup();
      this.hideSetupScreen();
      
      // Initialize main app
      if (window.App) {
        window.App.initialize();
      }
    } catch (error) {
      console.error('Failed to complete setup:', error);
      alert('Failed to complete setup: ' + error.message);
      DOM.setLoading(DOM.get('#complete-setup-btn'), false);
    }
  }
}

// Export setup wizard
window.SetupWizard = SetupWizard;