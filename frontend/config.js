/**
 * ALP Frontend Configuration
 *
 * This file contains configuration for the ALP web interface.
 * Update these values to match your API server.
 */

// API Server Configuration
const CONFIG = {
    // API Server URL
    // Change this to match your backend server
    apiUrl: 'http://localhost:8000',

    // API Key (optional)
    // Set this if your API requires authentication
    // Leave empty if not using authentication
    apiKey: 'sk-alp-prod-secure-default',

    // Request timeout in milliseconds
    timeout: 180000  // 180 seconds (3 minutes) for LLM processing
};
