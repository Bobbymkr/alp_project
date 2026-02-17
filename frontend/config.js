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
    // WARNING: For production, use environment variables or secure key management!
    // This default key should be changed immediately in production environments.
    // Set this if your API requires authentication
    // Leave empty if not using authentication
    apiKey: 'sk-alp-U91Fidz0dZ1UPYC2AYirXJ2QFUOhPWNlxR9LUBltkkQ',  // CHANGE THIS IN PRODUCTION!

    // Request timeout in milliseconds
    timeout: 300000  // 300 seconds (5 minutes) for LLM processing on CPU
};
