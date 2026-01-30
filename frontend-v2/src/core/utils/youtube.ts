/**
 * ALP Core - YouTube URL Parser Utility
 * Parses and validates various YouTube URL formats
 */

/**
 * Result of parsing a YouTube URL
 */
export interface YouTubeParseResult {
  videoId: string;
  startTime: number | undefined;
  isValid: boolean;
}

/**
 * YouTube URL patterns for different formats
 */
const YOUTUBE_PATTERNS = [
  // Standard watch URLs: youtube.com/watch?v=VIDEO_ID
  /youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})/,
  // Short URLs: youtu.be/VIDEO_ID
  /youtu\.be\/([a-zA-Z0-9_-]{11})/,
  // Shorts URLs: youtube.com/shorts/VIDEO_ID
  /youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})/,
  // Embed URLs: youtube.com/embed/VIDEO_ID
  /youtube\.com\/embed\/([a-zA-Z0-9_-]{11})/,
  // V URLs: youtube.com/v/VIDEO_ID
  /youtube\.com\/v\/([a-zA-Z0-9_-]{11})/,
  // Live URLs: youtube.com/live/VIDEO_ID
  /youtube\.com\/live\/([a-zA-Z0-9_-]{11})/,
  // Shorts URLs with additional paths: youtube.com/shorts/VIDEO_ID?...
  /youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})\?/
];

/**
 * Time parameter patterns
 */
const TIME_PATTERNS = [
  /[?&]t=(\d+h)?(\d+m)?(\d+s?)?/,
  /[?&]start=(\d+)/
];

/**
 * Parse a YouTube URL and extract the video ID
 * @param url - The YouTube URL to parse
 * @returns The video ID or null if invalid
 */
export function parseYouTubeUrl(url: string): string | null {
  if (!url || typeof url !== 'string') {
    return null;
  }

  const trimmedUrl = url.trim();
  
  for (const pattern of YOUTUBE_PATTERNS) {
    const match = trimmedUrl.match(pattern);
    if (match && match[1]) {
      return match[1];
    }
  }

  return null;
}

/**
 * Validate if a URL is a valid YouTube URL
 * @param url - The URL to validate
 * @returns True if valid YouTube URL
 */
export function isValidYouTubeUrl(url: string): boolean {
  return parseYouTubeUrl(url) !== null;
}

/**
 * Get YouTube thumbnail URL for a video ID
 * Supports multiple quality levels
 * @param videoId - The YouTube video ID
 * @param quality - Thumbnail quality (default, medium, high, max)
 * @returns Thumbnail URL or empty string if invalid
 */
export function getYouTubeThumbnail(
  videoId: string, 
  quality: 'default' | 'medium' | 'high' | 'max' = 'high'
): string {
  if (!videoId || !/^[a-zA-Z0-9_-]{11}$/.test(videoId)) {
    return '';
  }

  const qualityMap = {
    default: `https://img.youtube.com/vi/${videoId}/default.jpg`,      // 120x90
    medium: `https://img.youtube.com/vi/${videoId}/mqdefault.jpg`,     // 320x180
    high: `https://img.youtube.com/vi/${videoId}/hqdefault.jpg`,       // 480x360
    max: `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`     // 1280x720
  };

  return qualityMap[quality];
}

/**
 * Get YouTube video page URL from video ID
 * @param videoId - The YouTube video ID
 * @returns Full YouTube watch URL
 */
export function getYouTubeVideoUrl(videoId: string): string {
  if (!videoId || !/^[a-zA-Z0-9_-]{11}$/.test(videoId)) {
    return '';
  }
  return `https://youtube.com/watch?v=${videoId}`;
}

/**
 * Extract start time from YouTube URL
 * @param url - The YouTube URL
 * @returns Start time in seconds or undefined
 */
export function extractStartTime(url: string): number | undefined {
  if (!url) return undefined;

  for (const pattern of TIME_PATTERNS) {
    const match = url.match(pattern);
    if (match) {
      // Handle t=1h2m3s format
      if (match[0].includes('t=')) {
        let seconds = 0;
        const timeStr = match[0].replace(/[?&]t=/, '');
        
        const hours = timeStr.match(/(\d+)h/);
        const minutes = timeStr.match(/(\d+)m/);
        const secs = timeStr.match(/(\d+)s?/);

        if (hours && hours[1]) seconds += parseInt(hours[1]) * 3600;
        if (minutes && minutes[1]) seconds += parseInt(minutes[1]) * 60;
        if (secs && secs[1]) seconds += parseInt(secs[1]);

        return seconds;
      }
      
      // Handle start=123 format
      if (match[1]) {
        return parseInt(match[1]);
      }
    }
  }

  return undefined;
}

/**
 * Parse complete YouTube URL information
 * @param url - The YouTube URL to parse
 * @returns Parsed result with video ID, start time, and validity
 */
export function parseYouTubeUrlComplete(url: string): YouTubeParseResult {
  const videoId = parseYouTubeUrl(url);
  
  if (!videoId) {
    return { videoId: '', startTime: undefined, isValid: false };
  }

  const startTime = extractStartTime(url);

  return {
    videoId,
    startTime,
    isValid: true
  };
}

/**
 * YouTube video ID validation regex
 * YouTube IDs are exactly 11 characters: A-Z, a-z, 0-9, -, _
 */
export const YOUTUBE_ID_REGEX = /^[a-zA-Z0-9_-]{11}$/;

/**
 * Validate a YouTube video ID format
 * @param videoId - The video ID to validate
 * @returns True if valid format
 */
export function isValidVideoId(videoId: string): boolean {
  return YOUTUBE_ID_REGEX.test(videoId);
}
