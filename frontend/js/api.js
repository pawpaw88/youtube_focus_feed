/**
 * API client for YouTube Focus Feed
 */

class APIClient {
  constructor() {
    this.baseUrl = '';  // Same origin
  }
  
  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}/api${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      ...options
    };
    
    if (config.body && typeof config.body === 'object') {
      config.body = JSON.stringify(config.body);
    }
    
    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ error: 'Request failed' }));
        throw new Error(errorData.error || errorData.detail || `HTTP ${response.status}`);
      }
      
      // Handle empty responses
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('application/json')) {
        return await response.json();
      } else {
        return null;
      }
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }
  
  // Video endpoints
  async getVideos(params = {}) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        searchParams.append(key, value);
      }
    });
    
    const query = searchParams.toString();
    return this.request(`/videos${query ? '?' + query : ''}`);
  }
  
  async getVideo(videoId) {
    return this.request(`/videos/${videoId}`);
  }
  
  async markVideoWatched(videoId) {
    return this.request(`/videos/${videoId}/watch`, { method: 'POST' });
  }
  
  async markVideoUnwatched(videoId) {
    return this.request(`/videos/${videoId}/unwatch`, { method: 'POST' });
  }
  
  async updateVideoTags(videoId, tags) {
    return this.request(`/videos/${videoId}/tags`, {
      method: 'POST',
      body: { tags }
    });
  }
  
  async bulkMarkWatched(videoIds) {
    return this.request('/videos/bulk-watch', {
      method: 'POST',
      body: videoIds
    });
  }
  
  // Channel endpoints
  async getChannels() {
    return this.request('/channels');
  }
  
  async getChannel(channelId) {
    return this.request(`/channels/${channelId}`);
  }
  
  async updateChannelTags(channelId, tags) {
    return this.request(`/channels/${channelId}/tags`, {
      method: 'POST',
      body: { tags }
    });
  }
  
  async getChannelVideos(channelId, page = 1, perPage = 30) {
    return this.request(`/channels/${channelId}/videos?page=${page}&per_page=${perPage}`);
  }
  
  // Tag endpoints
  async getTags() {
    return this.request('/tags');
  }
  
  async createTag(name, keywords, color = '#6B7280') {
    return this.request('/tags', {
      method: 'POST',
      body: { name, keywords, color }
    });
  }
  
  async updateTag(tagId, name, keywords, color) {
    return this.request(`/tags/${tagId}`, {
      method: 'PUT',
      body: { name, keywords, color }
    });
  }
  
  async deleteTag(tagId) {
    return this.request(`/tags/${tagId}`, { method: 'DELETE' });
  }
  
  async retagAllVideos() {
    return this.request('/tags/retag-all', { method: 'POST' });
  }
  
  async suggestTags(text) {
    return this.request('/tags/suggest', {
      method: 'POST',
      body: { text }
    });
  }
  
  // System endpoints
  async getStatus() {
    return this.request('/status');
  }
  
  async getSettings() {
    return this.request('/settings');
  }
  
  async updateSettings(settings) {
    return this.request('/settings', {
      method: 'PUT',
      body: settings
    });
  }
  
  async refresh() {
    return this.request('/refresh', { method: 'POST' });
  }
  
  async syncSubscriptions() {
    return this.request('/sync-subscriptions', { method: 'POST' });
  }
  
  async markVisit() {
    return this.request('/mark-visit', { method: 'POST' });
  }
  
  // Setup endpoints
  async getSetupStatus() {
    return this.request('/setup-status');
  }
  
  async saveCredentials(clientId, clientSecret) {
    return this.request('/setup/credentials', {
      method: 'POST',
      body: { client_id: clientId, client_secret: clientSecret }
    });
  }
  
  async getAuthUrl() {
    return this.request('/setup/auth-url');
  }
  
  async oauthCallback(code) {
    return this.request('/setup/oauth-callback', {
      method: 'POST',
      body: { code }
    });
  }
  
  async completeSetup() {
    return this.request('/setup/complete', { method: 'POST' });
  }
}

// Create global API client instance
const API = new APIClient();
window.API = API;